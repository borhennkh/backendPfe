import { CryptoService } from './crypto.service';

describe('CryptoService', () => {
  let service: CryptoService;

  beforeEach(() => {
    service = new CryptoService();
  });

  describe('generateNumericCode', () => {
    it('returns a string of the requested length', () => {
      expect(service.generateNumericCode(6)).toHaveLength(6);
      expect(service.generateNumericCode(4)).toHaveLength(4);
      expect(service.generateNumericCode(8)).toHaveLength(8);
    });

    it('contains only numeric characters', () => {
      const code = service.generateNumericCode(10);
      expect(code).toMatch(/^\d+$/);
    });

    it('produces different values on successive calls', () => {
      const results = new Set(Array.from({ length: 20 }, () => service.generateNumericCode(6)));
      // With 6 digits (1,000,000 possibilities), collision probability over 20 calls is negligible
      expect(results.size).toBeGreaterThan(1);
    });
  });

  describe('generateRandomToken', () => {
    it('returns a non-empty string', () => {
      expect(service.generateRandomToken()).toBeTruthy();
    });

    it('returns a base64url-safe string (no +, /, or = chars)', () => {
      const token = service.generateRandomToken(32);
      expect(token).not.toMatch(/[+/=]/);
    });

    it('returns different values on successive calls', () => {
      const a = service.generateRandomToken();
      const b = service.generateRandomToken();
      expect(a).not.toBe(b);
    });

    it('uses default byte length of 32 (43-char base64url output)', () => {
      // 32 bytes → ceil(32 * 4/3) = 44 base64 chars → minus padding → 43 chars
      const token = service.generateRandomToken();
      expect(token.length).toBeGreaterThanOrEqual(42);
    });
  });

  describe('hash', () => {
    it('returns a string in salt:hash format', () => {
      const result = service.hash('my-secret');
      const parts = result.split(':');
      expect(parts).toHaveLength(2);
      expect(parts[0]).toHaveLength(32); // 16 bytes → 32 hex chars
      expect(parts[1]).toHaveLength(64); // SHA-256 → 32 bytes → 64 hex chars
    });

    it('produces different hashes for the same value (random salt)', () => {
      const a = service.hash('same-value');
      const b = service.hash('same-value');
      expect(a).not.toBe(b);
    });
  });

  describe('compare', () => {
    it('returns true when value matches the stored hash', () => {
      const stored = service.hash('correct-value');
      expect(service.compare('correct-value', stored)).toBe(true);
    });

    it('returns false when value does not match the stored hash', () => {
      const stored = service.hash('correct-value');
      expect(service.compare('wrong-value', stored)).toBe(false);
    });

    it('returns false for malformed stored string (no colon)', () => {
      expect(service.compare('any-value', 'notavalidhash')).toBe(false);
    });

    it('returns false for empty stored string', () => {
      expect(service.compare('any-value', '')).toBe(false);
    });
  });
});
