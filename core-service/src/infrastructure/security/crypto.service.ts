import { Injectable } from '@nestjs/common';
import { randomBytes, randomInt, createHash, timingSafeEqual } from 'crypto';

@Injectable()
export class CryptoService {
  /**
   * Generates a cryptographically random numeric string of the given length.
   * Uses crypto.randomInt — never Math.random.
   * Example: generateNumericCode(6) → "483729"
   */
  generateNumericCode(length: number): string {
    let code = '';
    for (let i = 0; i < length; i++) {
      code += randomInt(0, 10).toString();
    }
    return code;
  }

  /**
   * Generates a cryptographically random base64url-safe token.
   * No +, /, or = characters — safe for use in URLs and headers.
   * Default: 32 bytes → 43-character string.
   */
  generateRandomToken(byteLength: number = 32): string {
    return randomBytes(byteLength)
      .toString('base64')
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=/g, '');
  }

  /**
   * Hashes a value with a random 16-byte salt using SHA-256.
   * Return format: "<saltHex>:<hashHex>"
   * Example: "a1b2c3d4...:9f8e7d6c..."
   * Use for passwords and long-lived secrets that must be stored securely.
   */
  hash(value: string): string {
    const salt = randomBytes(16).toString('hex');
    const hash = createHash('sha256')
      .update(salt + value)
      .digest('hex');
    return `${salt}:${hash}`;
  }

  /**
   * Deterministic SHA-256 hash with no salt.
   * Use ONLY for short-lived, single-use tokens where lookup-by-hash is required
   * (e.g. 5-minute pairing codes). NOT suitable for passwords.
   * Returns a 64-char hex string.
   */
  deterministicHash(value: string): string {
    return createHash('sha256').update(value).digest('hex');
  }

  /**
   * Constant-time comparison of a plain value against a stored hash.
   * Uses crypto.timingSafeEqual to prevent timing-based attacks.
   * Returns false if the stored format is invalid.
   */
  compare(value: string, stored: string): boolean {
    const parts = stored.split(':');
    if (parts.length !== 2) {
      return false;
    }
    const [salt, storedHash] = parts;
    const recomputed = createHash('sha256')
      .update(salt + value)
      .digest('hex');

    const storedBuf = Buffer.from(storedHash, 'hex');
    const recomputedBuf = Buffer.from(recomputed, 'hex');

    if (storedBuf.length !== recomputedBuf.length) {
      return false;
    }

    return timingSafeEqual(storedBuf, recomputedBuf);
  }
}
