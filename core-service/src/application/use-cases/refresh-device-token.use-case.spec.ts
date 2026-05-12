import { HttpException, HttpStatus } from '@nestjs/common';
import { DataSource, EntityManager } from 'typeorm';
import { RefreshDeviceTokenUseCase } from './refresh-device-token.use-case';
import { CryptoService } from '../../infrastructure/security/crypto.service';
import { Device } from '../../domain/entities/device.entity';

// ── Helpers ────────────────────────────────────────────────────────────────────

const crypto = new CryptoService();

function makeDevice(overrides: Partial<ConstructorParameters<typeof Device>[0]> = {}): Device {
  return new Device({
    id: 'device-uuid',
    childId: 'child-uuid',
    parentId: 'parent-uuid',
    status: 'active',
    createdAt: new Date(),
    ...overrides,
  });
}

/** Build a real `tokenId.secret` refresh token and return token + pre-hashed device. */
function buildValidToken(): { tokenId: string; secret: string; refreshToken: string; secretHash: string } {
  const tokenId = crypto.generateRandomToken(16);
  const secret  = crypto.generateRandomToken(32);
  const secretHash = crypto.hash(secret);
  return { tokenId, secret, refreshToken: `${tokenId}.${secret}`, secretHash };
}

// ── Test suite ─────────────────────────────────────────────────────────────────

describe('RefreshDeviceTokenUseCase', () => {
  let deviceRepo: {
    save: jest.Mock;
    findActiveByChildId: jest.Mock;
    findByRefreshTokenId: jest.Mock;
    revokeActiveByChildId: jest.Mock;
  };
  let tokenService: { signDeviceAccessToken: jest.Mock; signDeviceRefreshToken: jest.Mock; verifyDeviceToken: jest.Mock };
  let mockManager: Partial<EntityManager>;
  let dataSource: { transaction: jest.Mock };
  let useCase: RefreshDeviceTokenUseCase;

  beforeEach(() => {
    deviceRepo = {
      save: jest.fn(),
      findActiveByChildId: jest.fn(),
      findByRefreshTokenId: jest.fn(),
      revokeActiveByChildId: jest.fn(),
    };

    tokenService = {
      signDeviceAccessToken: jest.fn().mockReturnValue('signed-access-token'),
      signDeviceRefreshToken: jest.fn(),
      verifyDeviceToken: jest.fn(),
    };

    mockManager = {} as Partial<EntityManager>;

    dataSource = {
      transaction: jest.fn().mockImplementation(async (cb: (m: typeof mockManager) => Promise<void>) => {
        await cb(mockManager);
      }),
    };

    useCase = new RefreshDeviceTokenUseCase(
      deviceRepo as never,
      crypto,
      tokenService as never,
      dataSource as unknown as DataSource,
    );
  });

  // ── Format validation ──────────────────────────────────────────────────────

  it('throws REFRESH_TOKEN_INVALID for token with no dot separator', async () => {
    await expect(useCase.execute({ rawRefreshToken: 'nodothere' })).rejects.toMatchObject({
      response: { code: 'REFRESH_TOKEN_INVALID' },
      status: HttpStatus.UNAUTHORIZED,
    });
    expect(deviceRepo.findByRefreshTokenId).not.toHaveBeenCalled();
  });

  it('throws REFRESH_TOKEN_INVALID for token starting with a dot', async () => {
    await expect(useCase.execute({ rawRefreshToken: '.secretonly' })).rejects.toMatchObject({
      response: { code: 'REFRESH_TOKEN_INVALID' },
      status: HttpStatus.UNAUTHORIZED,
    });
  });

  it('throws REFRESH_TOKEN_INVALID for token ending with a dot', async () => {
    await expect(useCase.execute({ rawRefreshToken: 'tokenidonly.' })).rejects.toMatchObject({
      response: { code: 'REFRESH_TOKEN_INVALID' },
      status: HttpStatus.UNAUTHORIZED,
    });
  });

  // ── Wrong tokenId ────────────────────────────────────────────────────────────

  it('throws REFRESH_TOKEN_INVALID when tokenId is not found in DB', async () => {
    deviceRepo.findByRefreshTokenId.mockResolvedValue(null);

    await expect(useCase.execute({ rawRefreshToken: 'unknownId.someSecret' })).rejects.toMatchObject({
      response: { code: 'REFRESH_TOKEN_INVALID' },
      status: HttpStatus.UNAUTHORIZED,
    });
  });

  // ── Wrong secret ─────────────────────────────────────────────────────────────

  it('throws REFRESH_TOKEN_INVALID when secret does not match hash', async () => {
    const { tokenId, secretHash } = buildValidToken();
    const device = makeDevice({ refreshTokenId: tokenId, refreshTokenHash: secretHash });
    deviceRepo.findByRefreshTokenId.mockResolvedValue(device);

    await expect(
      useCase.execute({ rawRefreshToken: `${tokenId}.wrong-secret` }),
    ).rejects.toMatchObject({
      response: { code: 'REFRESH_TOKEN_INVALID' },
      status: HttpStatus.UNAUTHORIZED,
    });
    expect(dataSource.transaction).not.toHaveBeenCalled();
  });

  // ── Revoked device ────────────────────────────────────────────────────────────

  it('throws DEVICE_REVOKED when device status is revoked', async () => {
    const { tokenId, secretHash, refreshToken } = buildValidToken();
    const device = makeDevice({ refreshTokenId: tokenId, refreshTokenHash: secretHash, status: 'revoked' });
    deviceRepo.findByRefreshTokenId.mockResolvedValue(device);

    await expect(useCase.execute({ rawRefreshToken: refreshToken })).rejects.toMatchObject({
      response: { code: 'DEVICE_REVOKED' },
      status: HttpStatus.UNAUTHORIZED,
    });
  });

  // ── Successful rotation ───────────────────────────────────────────────────────

  it('returns new accessToken and rotated refreshToken on success', async () => {
    const { tokenId, refreshToken, secretHash } = buildValidToken();
    const device = makeDevice({ refreshTokenId: tokenId, refreshTokenHash: secretHash });
    deviceRepo.findByRefreshTokenId.mockResolvedValue(device);
    deviceRepo.save.mockResolvedValue(device);

    const result = await useCase.execute({ rawRefreshToken: refreshToken });

    expect(result.accessToken).toBe('signed-access-token');
    expect(typeof result.refreshToken).toBe('string');
    // New token must contain a dot (tokenId.secret format)
    expect(result.refreshToken).toContain('.');
    // New token must differ from the original
    expect(result.refreshToken).not.toBe(refreshToken);
    // Access token was signed with correct payload
    expect(tokenService.signDeviceAccessToken).toHaveBeenCalledWith({
      deviceId: device.id,
      childId:  device.childId,
      parentId: device.parentId,
    });
    // DB was updated inside a transaction
    expect(dataSource.transaction).toHaveBeenCalledTimes(1);
    expect(deviceRepo.save).toHaveBeenCalledWith(device, mockManager);
  });

  it('old token becomes invalid after rotation (hash is overwritten)', async () => {
    const { tokenId, refreshToken, secretHash } = buildValidToken();
    const device = makeDevice({ refreshTokenId: tokenId, refreshTokenHash: secretHash });
    deviceRepo.findByRefreshTokenId.mockResolvedValue(device);
    deviceRepo.save.mockImplementation(async (d: Device) => d);

    await useCase.execute({ rawRefreshToken: refreshToken });

    // After rotation, device.refreshTokenHash holds a NEW hash that does NOT
    // match the old secret — verify the hash changed.
    const { secret: oldSecret } = (() => {
      const dot = refreshToken.indexOf('.');
      return { secret: refreshToken.slice(dot + 1) };
    })();

    // The hash stored on the device must no longer match the original secret
    expect(crypto.compare(oldSecret, device.refreshTokenHash!)).toBe(false);
  });
});
