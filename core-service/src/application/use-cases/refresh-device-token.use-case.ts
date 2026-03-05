import { HttpException, HttpStatus, Inject, Injectable } from '@nestjs/common';
import { InjectDataSource } from '@nestjs/typeorm';
import { DataSource } from 'typeorm';
import { type DeviceRepository, DEVICE_REPOSITORY } from '../../domain/repositories/device.repository';
import { CryptoService } from '../../infrastructure/security/crypto.service';
import { TokenService } from '../../infrastructure/security/token.service';

export interface RefreshDeviceTokenCommand {
  /** Raw refresh token extracted from the Authorization header (never logged) */
  rawRefreshToken: string;
}

export interface RefreshDeviceTokenResult {
  accessToken: string;
  refreshToken: string;
}

@Injectable()
export class RefreshDeviceTokenUseCase {
  constructor(
    @Inject(DEVICE_REPOSITORY)
    private readonly deviceRepo: DeviceRepository,
    private readonly cryptoService: CryptoService,
    private readonly tokenService: TokenService,
    @InjectDataSource()
    private readonly dataSource: DataSource,
  ) {}

  async execute(command: RefreshDeviceTokenCommand): Promise<RefreshDeviceTokenResult> {
    // ── 1. Parse tokenId.secret format ────────────────────────────────────────
    const dotIndex = command.rawRefreshToken.indexOf('.');
    if (dotIndex === -1) {
      throw new HttpException(
        { code: 'REFRESH_TOKEN_INVALID', message: 'Refresh token format is invalid' },
        HttpStatus.UNAUTHORIZED,
      );
    }
    const tokenId = command.rawRefreshToken.slice(0, dotIndex);
    const secret  = command.rawRefreshToken.slice(dotIndex + 1);

    if (!tokenId || !secret) {
      throw new HttpException(
        { code: 'REFRESH_TOKEN_INVALID', message: 'Refresh token format is invalid' },
        HttpStatus.UNAUTHORIZED,
      );
    }

    // ── 2. Indexed device lookup by tokenId ────────────────────────────────────
    const device = await this.deviceRepo.findByRefreshTokenId(tokenId);

    if (!device) {
      throw new HttpException(
        { code: 'REFRESH_TOKEN_INVALID', message: 'Refresh token is invalid or has already been rotated' },
        HttpStatus.UNAUTHORIZED,
      );
    }

    // ── 3. Verify device is still active ──────────────────────────────────────
    if (device.status !== 'active') {
      throw new HttpException(
        { code: 'DEVICE_REVOKED', message: 'Device has been revoked' },
        HttpStatus.UNAUTHORIZED,
      );
    }

    // ── 4. Verify secret (constant-time) ──────────────────────────────────────
    const secretValid =
      device.refreshTokenHash !== undefined &&
      this.cryptoService.compare(secret, device.refreshTokenHash);

    if (!secretValid) {
      throw new HttpException(
        { code: 'REFRESH_TOKEN_INVALID', message: 'Refresh token is invalid or has already been rotated' },
        HttpStatus.UNAUTHORIZED,
      );
    }

    // ── 5. Generate rotated tokenId + secret ──────────────────────────────────
    const newTokenId      = this.cryptoService.generateRandomToken(16);
    const newSecret       = this.cryptoService.generateRandomToken(32);
    const newRefreshToken = `${newTokenId}.${newSecret}`;
    const newRefreshTokenHash = this.cryptoService.hash(newSecret);

    // ── 6. Atomically overwrite both fields — old token is immediately invalid ─
    device.refreshTokenId   = newTokenId;
    device.refreshTokenHash = newRefreshTokenHash;
    await this.dataSource.transaction(async (manager) => {
      await this.deviceRepo.save(device, manager);
    });

    // ── 7. Issue new access token (pure in-memory) ────────────────────────────
    const accessToken = this.tokenService.signDeviceAccessToken({
      deviceId: device.id,
      childId:  device.childId,
      parentId: device.parentId,
    });

    return { accessToken, refreshToken: newRefreshToken };
  }
}
