import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import Groq from 'groq-sdk';
import { jsonrepair } from 'jsonrepair';

const sleep = (ms: number) => new Promise(r => setTimeout(r, ms));

@Injectable()
export class AiService {
  private readonly logger = new Logger(AiService.name);
  private groq: Groq;
  private modalEndpoint: string;

  constructor(private configService: ConfigService) {
    this.groq = new Groq({
      apiKey: this.configService.get<string>('GROQ_API_KEY'),
    });
    this.modalEndpoint = this.configService.get<string>('HF_API_URL') ?? '';
  }

  private parseRetryAfterMs(error: any): number | null {
    const msg: string = error?.message ?? '';
    const match = msg.match(/Please try again in (\d+(?:\.\d+)?)(ms|s)/);
    if (match) {
      const value = parseFloat(match[1]);
      const unit  = match[2];
      const seconds = unit === 'ms' ? value / 1000 : value;
      return Math.ceil((seconds + 1.0) * 1000); // add 1s buffer, return ms
    }
    return null;
  }

  async chat(systemPrompt: string, userPrompt: string, jsonMode = false): Promise<any> {
    const maxAttempts = 6;
    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      try {
        const response = await this.groq.chat.completions.create({
          model: 'llama-3.1-8b-instant',
          messages: [
            { role: 'system', content: systemPrompt },
            { role: 'user', content: userPrompt },
          ],
          ...(jsonMode && { response_format: { type: 'json_object' } }),
        });

        const content = response.choices[0].message.content ?? '{}';
        if (!jsonMode) return content;

        try {
          return JSON.parse(content);
        } catch {
          try {
            this.logger.warn('JSON parse failed, attempting repair...');
            return JSON.parse(jsonrepair(content));
          } catch {
            this.logger.error(`JSON repair failed. Raw: ${content.slice(0, 200)}`);
            throw new Error('JSON repair failed');
          }
        }
      } catch (error) {
        if (attempt === maxAttempts - 1) {
          this.logger.error(`Groq failed after ${maxAttempts} attempts: ${error.message}`);
          throw new HttpException('AI request failed.', HttpStatus.INTERNAL_SERVER_ERROR);
        }
        // Use Groq's suggested retry-after if present; fall back to exponential backoff
        const retryAfterMs = this.parseRetryAfterMs(error);
        const delay = retryAfterMs ?? Math.min(1000 * 2 ** attempt, 30_000);
        this.logger.warn(`Groq attempt ${attempt + 1} failed (${error.message}), retrying in ${delay}ms...`);
        await sleep(delay);
      }
    }
  }

  async generateImage(prompt: string, negativePrompt: string, controlImageBase64: string): Promise<string> {
    const maxAttempts = 2;
    let lastError: Error = new Error('Image generation failed');
    for (let attempt = 0; attempt < maxAttempts; attempt++) {
      try {
        this.logger.log('Sending image generation request...');

        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), 10 * 60 * 1000); // 10-min timeout for Modal cold start

        let response: Response;
        try {
          response = await fetch(this.modalEndpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              prompt,
              negative_prompt: negativePrompt,
              control_image: controlImageBase64,
            }),
            signal: controller.signal,
          });
        } finally {
          clearTimeout(timeout);
        }

        if (!response.ok) {
          const err = await response.text();
          throw new Error(`Image API returned ${response.status}: ${err}`);
        }

        const data = await response.json();
        return data.image; // base64 PNG
      } catch (error) {
        lastError = error;
        if (attempt === maxAttempts - 1) break;
        this.logger.warn(`Image attempt ${attempt + 1} failed, retrying in 3s...`);
        await sleep(3000);
      }
    }
    this.logger.error(`Image generation failed: ${lastError.message}`);
    throw new HttpException('Image generation failed.', HttpStatus.INTERNAL_SERVER_ERROR);
  }
}
