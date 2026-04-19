import { Injectable, Logger, HttpException, HttpStatus } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';

@Injectable()
export class AiService {
  private readonly logger = new Logger(AiService.name);
  private apiKey: string;
  
  constructor(private configService: ConfigService) {
    this.apiKey = this.configService.get<string>('MISTRAL_API_KEY') || 'xm3tRcIpA4X5otomR3cVHZ0jlfRLOTV3';
    if (!this.apiKey) {
      this.logger.error('MISTRAL_API_KEY is not defined in environment variables');
    }
  }

  async generateStory(systemPrompt: string, userPrompt: string): Promise<any> {
    try {
      this.logger.log('Sending request to Mistral AI API...');
      
      const response = await fetch('https://api.mistral.ai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${this.apiKey}`
        },
        body: JSON.stringify({
          model: "mistral-large-latest",
          response_format: { type: "json_object" },
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt }
          ]
        })
      });

      if (!response.ok) {
        const errorText = await response.text();
        this.logger.error(`Mistral API Error (${response.status}): ${errorText}`);
        throw new Error(`Mistral API failed with status ${response.status}`);
      }
      
      const data = await response.json();
      const responseText = data.choices[0].message.content;
      
      // Attempt to parse out the JSON content
      return JSON.parse(responseText);
    } catch (error) {
      this.logger.error(`Failed to generate story from Mistral AI: ${error.message}`, error.stack);
      throw new HttpException(
        'AI generation failed. Please try again later.',
        HttpStatus.INTERNAL_SERVER_ERROR
      );
    }
  }
}
