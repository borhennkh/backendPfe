import { HttpException, HttpStatus, Inject, Injectable } from '@nestjs/common';
import { InjectDataSource } from '@nestjs/typeorm';
import { randomUUID } from 'crypto';
import { DataSource } from 'typeorm';
import { type DeviceRepository, DEVICE_REPOSITORY } from '../../domain/repositories/device.repository';
import {
  type PairingSessionRepository,
  PAIRING_SESSION_REPOSITORY,
} from '../../domain/repositories/pairing-session.repository';
import { type ChildRepository, CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import { Device } from '../../domain/entities/device.entity';
import { CryptoService } from '../../infrastructure/security/crypto.service';
import { TokenService } from '../../infrastructure/security/token.service';
import { BondingService } from '../../modules/bonding/bonding.service';

export interface CompletePairingCommand {
  code: string;
}

export interface CompletePairingResult {
  accessToken: string;
  refreshToken: string;
  deviceId: string;
  childId: string;
  parentId: string;
}

@Injectable()
export class CompletePairingUseCase {
  constructor(
    @Inject(DEVICE_REPOSITORY)
    private readonly deviceRepo: DeviceRepository,
    @Inject(PAIRING_SESSION_REPOSITORY)
    private readonly sessionRepo: PairingSessionRepository,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
    private readonly cryptoService: CryptoService,
    private readonly tokenService: TokenService,
    @InjectDataSource()
    private readonly dataSource: DataSource,
    private readonly bondingService: BondingService,
  ) {}

  async execute(command: CompletePairingCommand): Promise<CompletePairingResult> {
    const now = new Date();

    // ── 1. Hash the submitted code and look up the session ───────────────────
    // The child app only sends the code — no childId needed.
    // deterministicHash gives the same output for the same input,
    // matching exactly what was stored at session creation.
    const codeHash = this.cryptoService.deterministicHash(command.code);
    const session = await this.sessionRepo.findPendingByCodeHash(codeHash);

    // Use a generic error to avoid leaking whether a session exists
    if (!session) {
      throw new HttpException(
        { code: 'PAIRING_CODE_INVALID', message: 'Pairing code is invalid or has already been used' },
        HttpStatus.BAD_REQUEST,
      );
    }

    // ── 2. Check expiry ────────────────────────────────────────────────────────
    if (session.isExpired(now)) {
      await this.sessionRepo.markExpired(session.id);
      throw new HttpException(
        { code: 'PAIRING_CODE_EXPIRED', message: 'Pairing code has expired — please request a new one' },
        HttpStatus.GONE,
      );
    }

    // ── 4. Issue refresh token using tokenId.secret pattern ──────────────────
    // tokenId is stored in plaintext for indexed lookup.
    // Only the hash of the secret is stored — the secret itself never touches the DB.
    const tokenId = this.cryptoService.generateRandomToken(16);   // 16 bytes → base64url
    const secret  = this.cryptoService.generateRandomToken(32);   // 32 bytes → base64url
    const refreshToken = `${tokenId}.${secret}`;
    const refreshTokenHash = this.cryptoService.hash(secret);

    const deviceId = randomUUID();

    // ── 5. Atomic transaction: revoke old device + create new device + complete session
    let savedDevice!: Device;

    await this.dataSource.transaction(async (manager) => {
      // Revoke any currently active device for this child
      await this.deviceRepo.revokeActiveByChildId(session.childId, manager);

      // Create and persist the new active device.
      // parentId is stored on the session at creation time (set by InitiatePairingSession).
      const newDevice = new Device({
        id: deviceId,
        childId: session.childId,
        parentId: session.parentId,
        status: 'active',
        createdAt: now,
        refreshTokenId: tokenId,
        refreshTokenHash,
      });
      savedDevice = await this.deviceRepo.save(newDevice, manager);

      // Mark session completed (mutates .status and .completedAt, then persists)
      session.complete();
      await this.sessionRepo.save(session, manager);

      // Promote child from pending_link → active
      await this.childRepo.activateById(session.childId, manager);
    });

    // ── 6. Sign access token (pure in-memory — outside transaction)
    const accessToken = this.tokenService.signDeviceAccessToken({
      deviceId,
      childId: savedDevice.childId,
      parentId: savedDevice.parentId,
    });

    // ── 7. Initialize bonding in gamification service (best-effort)
    // This creates the Pairing record and related gamification entities
    // Using session.childId as the pairing identifier for the gamification service
    this.bondingService.notifyPairingInit({
      pairingId: session.childId,
      parentId: session.parentId,
      childId: session.childId,
    }).catch((err) => {
      // BondingService already logs errors internally; we catch here to ensure
      // the pairing flow completes even if gamification service is unavailable
      console.error('Bonding initialization failed (pairing still succeeded):', err);
    });

    return { accessToken, refreshToken, deviceId, childId: session.childId, parentId: session.parentId };
  }
}
