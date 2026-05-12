import { HttpException, HttpStatus, Inject, Injectable } from '@nestjs/common';
import { InjectDataSource } from '@nestjs/typeorm';
import { randomUUID } from 'crypto';
import { DataSource } from 'typeorm';
import { type ChildRepository, CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import { type ParentRepository, PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import {
  type PairingSessionRepository,
  PAIRING_SESSION_REPOSITORY,
} from '../../domain/repositories/pairing-session.repository';
import { PairingSession } from '../../domain/entities/pairing-session.entity';
import { CryptoService } from '../../infrastructure/security/crypto.service';

const PAIRING_CODE_LENGTH = 6;
const PAIRING_SESSION_TTL_MS = 5 * 60 * 1_000; // 5 minutes
const MAX_CODE_ATTEMPTS = 5; // retry limit if a code hash collides with an existing pending session

export interface InitiatePairingCommand {
  keycloakId: string;
  username: string;
  childId: string;
}

export interface InitiatePairingResult {
  sessionId: string;
  code: string;
  expiresAt: Date;
}

@Injectable()
export class InitiatePairingSessionUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
    @Inject(PAIRING_SESSION_REPOSITORY)
    private readonly sessionRepo: PairingSessionRepository,
    private readonly cryptoService: CryptoService,
    @InjectDataSource()
    private readonly dataSource: DataSource,
  ) {}

  async execute(command: InitiatePairingCommand): Promise<InitiatePairingResult> {
    // Resolve parent UUID from Keycloak ID (upsert is idempotent — parent must already exist)
    const parent = await this.parentRepo.upsertByKeycloakId(
      command.keycloakId,
      command.username,
    );

    // Verify the child belongs to this parent
    const child = await this.childRepo.findByIdAndParentId(command.childId, parent.id);
    if (!child) {
      throw new HttpException(
        { code: 'CHILD_NOT_FOUND', message: 'Child not found or does not belong to this account' },
        HttpStatus.NOT_FOUND,
      );
    }

    // Generate a globally unique 6-digit pairing code.
    // Deterministic hash allows lookup-by-code without needing childId on the child app side.
    // Retry if the generated hash already exists in a pending session (astronomically rare
    // but possible: 10^6 codes, potentially N concurrent active sessions).
    let code!: string;
    let codeHash!: string;

    for (let attempt = 0; attempt < MAX_CODE_ATTEMPTS; attempt++) {
      code = this.cryptoService.generateNumericCode(PAIRING_CODE_LENGTH);
      codeHash = this.cryptoService.deterministicHash(code);
      const collision = await this.sessionRepo.findPendingByCodeHash(codeHash);
      if (!collision) break;
      if (attempt === MAX_CODE_ATTEMPTS - 1) {
        throw new HttpException(
          { code: 'PAIRING_CODE_GENERATION_FAILED', message: 'Could not generate a unique pairing code, please try again' },
          HttpStatus.SERVICE_UNAVAILABLE,
        );
      }
    }

    const now = new Date();
    const expiresAt = new Date(now.getTime() + PAIRING_SESSION_TTL_MS);

    const sessionId = randomUUID();

    await this.dataSource.transaction(async (manager) => {
      // Expire any existing pending session so only one is ever valid at a time
      const existing = await this.sessionRepo.findPendingByChildId(command.childId);
      if (existing) {
        await this.sessionRepo.markExpired(existing.id, manager);
      }

      // Create the new session
      const session = new PairingSession({
        id: sessionId,
        childId: command.childId,
        parentId: parent.id,
        codeHash,
        status: 'pending',
        expiresAt,
        createdAt: now,
      });
      await this.sessionRepo.save(session, manager);
    });

    return { sessionId, code, expiresAt };
  }
}
