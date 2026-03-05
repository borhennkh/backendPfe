import { HttpException, HttpStatus, Inject, Injectable } from '@nestjs/common';
import { CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import type { ChildRepository } from '../../domain/repositories/child.repository';
import { PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import type { ParentRepository } from '../../domain/repositories/parent.repository';
import {
  PAIRING_SESSION_REPOSITORY,
} from '../../domain/repositories/pairing-session.repository';
import type { PairingSessionRepository } from '../../domain/repositories/pairing-session.repository';
import type { PairingSessionStatus } from '../../domain/entities/pairing-session.entity';

export interface PairingStatusResult {
  childStatus: string;
  pairingSession: {
    status: PairingSessionStatus;
    expiresAt: Date;
  } | null;
}

@Injectable()
export class GetPairingStatusUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
    @Inject(PAIRING_SESSION_REPOSITORY)
    private readonly pairingSessionRepo: PairingSessionRepository,
  ) {}

  async execute(params: {
    keycloakId: string;
    childId: string;
  }): Promise<PairingStatusResult> {
    const { keycloakId, childId } = params;

    // Resolve the database parent UUID from the Keycloak subject claim
    const parent = await this.parentRepo.findByKeycloakId(keycloakId);
    if (!parent) {
      throw new HttpException(
        { code: 'PARENT_NOT_FOUND', message: 'Parent not found' },
        HttpStatus.NOT_FOUND,
      );
    }

    const child = await this.childRepo.findByIdAndParentId(childId, parent.id);
    if (!child) {
      throw new HttpException(
        { code: 'CHILD_NOT_FOUND', message: 'Child not found' },
        HttpStatus.NOT_FOUND,
      );
    }

    const childStatus = child.status.getValue();

    if (childStatus === 'active') {
      return { childStatus: 'active', pairingSession: null };
    }

    // pending_link — load the most recent session, any status
    const session = await this.pairingSessionRepo.findLatestByChildId(childId);
    if (!session) {
      return { childStatus: 'pending_link', pairingSession: null };
    }

    return {
      childStatus: 'pending_link',
      pairingSession: {
        status: session.status,
        expiresAt: session.expiresAt,
      },
    };
  }
}
