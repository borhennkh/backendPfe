import {
  BadRequestException,
  ConflictException,
  HttpStatus,
  NotFoundException,
} from '@nestjs/common';
import { QueryFailedError } from 'typeorm';
import { AllExceptionsFilter } from './all-exceptions.filter';

// ── Mock ArgumentsHost ─────────────────────────────────────────────────────────

function makeHost(url = '/test') {
  const json = jest.fn();
  const status = jest.fn().mockReturnValue({ json });
  const getResponse = jest.fn().mockReturnValue({ status });
  const getRequest = jest.fn().mockReturnValue({ method: 'POST', url });
  const switchToHttp = jest.fn().mockReturnValue({ getResponse, getRequest });
  return { host: { switchToHttp } as never, json, status };
}

// ── Helpers ────────────────────────────────────────────────────────────────────

function runFilter(exception: unknown, url = '/test') {
  const filter = new AllExceptionsFilter();
  const { host, json } = makeHost(url);
  filter.catch(exception, host);
  return json.mock.calls[0][0] as Record<string, unknown>;
}

// ── Tests ──────────────────────────────────────────────────────────────────────

describe('AllExceptionsFilter', () => {
  describe('structured HttpException (with code)', () => {
    it('includes code field in response', () => {
      const ex = new ConflictException({
        code: 'CHILD_NAME_DUPLICATE',
        message: 'A child named "Ali" already exists under this account',
      });
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.CONFLICT);
      expect(body['code']).toBe('CHILD_NAME_DUPLICATE');
      expect(body['message']).toBe('A child named "Ali" already exists under this account');
      expect(body['error']).toBeTruthy();
      expect(body['timestamp']).toBeDefined();
      expect(body['path']).toBe('/test');
    });

    it('preserves all standard fields alongside code', () => {
      const ex = new NotFoundException({
        code: 'PARENT_NOT_FOUND',
        message: 'Parent not found',
      });
      const body = runFilter(ex, '/parent/me');

      expect(body['statusCode']).toBe(HttpStatus.NOT_FOUND);
      expect(body['code']).toBe('PARENT_NOT_FOUND');
      expect(body['message']).toBe('Parent not found');
      expect(body['path']).toBe('/parent/me');
    });
  });

  describe('legacy HttpException (no code)', () => {
    it('does NOT include code field for string-message exception', () => {
      const ex = new ConflictException('Something already exists');
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.CONFLICT);
      expect(body).not.toHaveProperty('code');
      expect(body['message']).toBe('Something already exists');
    });

    it('does NOT include code field for NotFoundException with string', () => {
      const ex = new NotFoundException('Not found');
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.NOT_FOUND);
      expect(body).not.toHaveProperty('code');
    });
  });

  describe('ValidationPipe errors (BadRequestException with message array)', () => {
    it('preserves message array and has no code', () => {
      // ValidationPipe throws BadRequestException with object response
      const ex = new BadRequestException({
        message: ['name must be a string', 'age must be a number'],
        error: 'Bad Request',
      });
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.BAD_REQUEST);
      expect(Array.isArray(body['message'])).toBe(true);
      expect(body['message']).toEqual(['name must be a string', 'age must be a number']);
      expect(body).not.toHaveProperty('code');
    });
  });

  describe('QueryFailedError (Postgres unique violation pg code 23505)', () => {
    it('maps to 409 Conflict and includes RESOURCE_ALREADY_EXISTS code', () => {
      const ex = Object.assign(
        new QueryFailedError('INSERT ...', [], new Error('duplicate key')),
        { code: '23505' },
      );
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.CONFLICT);
      expect(body['error']).toBe('Conflict');
      expect(body['code']).toBe('RESOURCE_ALREADY_EXISTS');
      expect(body['message']).toBe('Resource already exists');
    });

    it('does NOT map non-23505 QueryFailedError to 409', () => {
      const ex = Object.assign(
        new QueryFailedError('SELECT ...', [], new Error('some other db error')),
        { code: '42601' },
      );
      const body = runFilter(ex);

      expect(body['statusCode']).toBe(HttpStatus.INTERNAL_SERVER_ERROR);
      expect(body).not.toHaveProperty('code');
    });
  });

  describe('unknown error', () => {
    it('returns 500 with no code', () => {
      const body = runFilter(new Error('unexpected crash'));

      expect(body['statusCode']).toBe(HttpStatus.INTERNAL_SERVER_ERROR);
      expect(body).not.toHaveProperty('code');
    });
  });
});
