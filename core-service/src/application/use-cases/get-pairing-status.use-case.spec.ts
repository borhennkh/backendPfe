import { HttpException } from '@nestjs/common';
import { GetPairingStatusUseCase } from './get-pairing-status.use-case';
import { Child } from '../../domain/entities/child.entity';
import { PairingSession } from '../../domain/entities/pairing-session.entity';
import { AvatarId } from '../../domain/value-objects/avatar-id.vo';
import { ChildStatus } from '../../domain/value-objects/child-status.vo';

// ── helpers ──────────────────────────────────────────────────────────────────

function makeChild(status: ChildStatus): Child {
  return new Child({
    id: 'child-1',
    name: 'Alice',
    age: 7,
    avatarId: AvatarId.create('bear'),
    createdAt: new Date('2025-01-01'),
    updatedAt: new Date('2025-01-01'),
    parentId: 'parent-1',
    status,
  });
}

function makeSession(
  status: 'pending' | 'completed' | 'expired',
  expiresAt: Date,
): PairingSession {
  return new PairingSession({
    id: 'session-1',
    childId: 'child-1',
    parentId: 'parent-1',
    codeHash: 'hashed-code',
    status,
    expiresAt,
    createdAt: new Date('2025-01-01T10:00:00Z'),
  });
}

// ── mock repos ────────────────────────────────────────────────────────────────

function buildMocks() {
  const parentRepo = {
    findByKeycloakId: jest.fn().mockResolvedValue({ id: 'parent-1' }),
    findById: jest.fn(),
    upsertByKeycloakId: jest.fn(),
    save: jest.fn(),
  };
  const childRepo = {
    findByIdAndParentId: jest.fn(),
    existsByParentIdAndName: jest.fn(),
    existsByParentIdAndNameExcept: jest.fn(),
    findByParentId: jest.fn(),
    save: jest.fn(),
    activateById: jest.fn(),
    updateById: jest.fn(),
  };
  const pairingSessionRepo = {
    save: jest.fn(),
    findPendingByChildId: jest.fn(),
    findPendingByCodeHash: jest.fn(),
    findById: jest.fn(),
    markExpired: jest.fn(),
    findLatestByChildId: jest.fn(),
  };
  return { parentRepo, childRepo, pairingSessionRepo };
}

// ── tests ─────────────────────────────────────────────────────────────────────

describe('GetPairingStatusUseCase', () => {
  const PARAMS = { keycloakId: 'kc-sub-1', childId: 'child-1' };

  it('returns childStatus active with pairingSession null when child is active', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    childRepo.findByIdAndParentId.mockResolvedValue(makeChild(ChildStatus.active()));

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );
    const result = await useCase.execute(PARAMS);

    expect(result).toEqual({ childStatus: 'active', pairingSession: null });
    // must not touch pairing session repo when child is active
    expect(pairingSessionRepo.findLatestByChildId).not.toHaveBeenCalled();
  });

  it('returns childStatus pending_link with pairingSession null when no session exists', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    childRepo.findByIdAndParentId.mockResolvedValue(makeChild(ChildStatus.pending()));
    pairingSessionRepo.findLatestByChildId.mockResolvedValue(null);

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );
    const result = await useCase.execute(PARAMS);

    expect(result).toEqual({ childStatus: 'pending_link', pairingSession: null });
  });

  it('returns pending session details when session is pending', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    const expiresAt = new Date('2099-12-31T00:00:00Z');
    childRepo.findByIdAndParentId.mockResolvedValue(makeChild(ChildStatus.pending()));
    pairingSessionRepo.findLatestByChildId.mockResolvedValue(
      makeSession('pending', expiresAt),
    );

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );
    const result = await useCase.execute(PARAMS);

    expect(result).toEqual({
      childStatus: 'pending_link',
      pairingSession: { status: 'pending', expiresAt },
    });
  });

  it('returns expired session details when session has expired', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    const expiresAt = new Date('2020-01-01T00:00:00Z');
    childRepo.findByIdAndParentId.mockResolvedValue(makeChild(ChildStatus.pending()));
    pairingSessionRepo.findLatestByChildId.mockResolvedValue(
      makeSession('expired', expiresAt),
    );

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );
    const result = await useCase.execute(PARAMS);

    expect(result).toEqual({
      childStatus: 'pending_link',
      pairingSession: { status: 'expired', expiresAt },
    });
  });

  it('returns completed session details when session is completed', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    const expiresAt = new Date('2099-12-31T00:00:00Z');
    childRepo.findByIdAndParentId.mockResolvedValue(makeChild(ChildStatus.pending()));
    pairingSessionRepo.findLatestByChildId.mockResolvedValue(
      makeSession('completed', expiresAt),
    );

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );
    const result = await useCase.execute(PARAMS);

    expect(result).toEqual({
      childStatus: 'pending_link',
      pairingSession: { status: 'completed', expiresAt },
    });
  });

  it('throws PARENT_NOT_FOUND (404) when keycloak subject has no matching parent row', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    parentRepo.findByKeycloakId.mockResolvedValue(null);

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );

    await expect(useCase.execute(PARAMS)).rejects.toThrow(HttpException);

    try {
      await useCase.execute(PARAMS);
    } catch (err) {
      if (err instanceof HttpException) {
        expect(err.getStatus()).toBe(404);
        expect((err.getResponse() as Record<string, unknown>).code).toBe('PARENT_NOT_FOUND');
      }
    }

    // must not touch downstream repos when parent is missing
    expect(childRepo.findByIdAndParentId).not.toHaveBeenCalled();
    expect(pairingSessionRepo.findLatestByChildId).not.toHaveBeenCalled();
  });

  it('throws CHILD_NOT_FOUND (404) when child does not exist or belongs to another parent', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    childRepo.findByIdAndParentId.mockResolvedValue(null);

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );

    await expect(useCase.execute(PARAMS)).rejects.toThrow(HttpException);

    try {
      await useCase.execute(PARAMS);
    } catch (err) {
      if (err instanceof HttpException) {
        expect(err.getStatus()).toBe(404);
        expect((err.getResponse() as Record<string, unknown>).code).toBe('CHILD_NOT_FOUND');
      }
    }
  });

  it('does not call findLatestByChildId when child is not found', async () => {
    const { parentRepo, childRepo, pairingSessionRepo } = buildMocks();
    childRepo.findByIdAndParentId.mockResolvedValue(null);

    const useCase = new GetPairingStatusUseCase(
      parentRepo as never,
      childRepo as never,
      pairingSessionRepo as never,
    );

    await expect(useCase.execute(PARAMS)).rejects.toThrow(HttpException);
    expect(pairingSessionRepo.findLatestByChildId).not.toHaveBeenCalled();
  });
});
