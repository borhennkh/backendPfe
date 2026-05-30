import { ConflictException } from '@nestjs/common';
import { DataSource, EntityManager } from 'typeorm';
import { CreateChildUseCase } from './create-child.use-case';
import { ParentRepository } from '../../domain/repositories/parent.repository';
import { ChildRepository } from '../../domain/repositories/child.repository';
import { EventBus } from '../event-bus/event-bus.interface';
import { Parent } from '../../domain/entities/parent.entity';
import { Child } from '../../domain/entities/child.entity';
import { AvatarId } from '../../domain/value-objects/avatar-id.vo';
import { ChildStatus } from '../../domain/value-objects/child-status.vo';

// ── Helpers ───────────────────────────────────────────────────────────────────

function makeParent(): Parent {
  return new Parent({
    id: 'parent-uuid',
    keycloakId: 'kc-uuid',
    username: 'testuser',
    createdAt: new Date(),
    updatedAt: new Date(),
    children: [],
  });
}

function makeChild(): Child {
  return new Child({
    id: 'child-uuid',
    name: 'Alice',
    age: 8,
    avatarId: AvatarId.create('panda'),
    createdAt: new Date(),
    updatedAt: new Date(),
    parentId: 'parent-uuid',
    status: ChildStatus.pending(),
  });
}

// ── Factory ───────────────────────────────────────────────────────────────────

function buildUseCase({
  parentRepo,
  childRepo,
  eventBus,
  dataSource,
}: {
  parentRepo: Partial<ParentRepository>;
  childRepo: Partial<ChildRepository>;
  eventBus: Partial<EventBus>;
  dataSource: Partial<DataSource>;
}) {
  return new CreateChildUseCase(
    parentRepo as ParentRepository,
    childRepo as ChildRepository,
    eventBus as EventBus,
    dataSource as DataSource,
  );
}

// ── Tests ─────────────────────────────────────────────────────────────────────

describe('CreateChildUseCase', () => {
  let parentRepo: jest.Mocked<ParentRepository>;
  let childRepo: jest.Mocked<ChildRepository>;
  let eventBus: jest.Mocked<EventBus>;
  let mockManager: Partial<EntityManager>;
  let dataSource: { transaction: jest.Mock };

  beforeEach(() => {
    parentRepo = {
      upsertByKeycloakId: jest.fn().mockResolvedValue(makeParent()),
      findByKeycloakId: jest.fn(),
      findById: jest.fn(),
      save: jest.fn(),
    };

    childRepo = {
      existsByParentIdAndName: jest.fn().mockResolvedValue(false),
      existsByParentIdAndNameExcept: jest.fn().mockResolvedValue(false),
      findByParentId: jest.fn(),
      findByIdAndParentId: jest.fn(),
      save: jest.fn().mockResolvedValue(makeChild()),
      activateById: jest.fn(),
      updateById: jest.fn(),
    };

    eventBus = {
      publish: jest.fn().mockResolvedValue(undefined),
      subscribe: jest.fn(),
    };

    mockManager = {} as Partial<EntityManager>;

    // DataSource.transaction() executes the callback and returns its result
    dataSource = {
      transaction: jest.fn().mockImplementation(async (cb: (m: EntityManager) => Promise<unknown>) =>
        cb(mockManager as EntityManager),
      ),
    };
  });

  describe('successful child creation', () => {
    it('returns the created child', async () => {
      const useCase = buildUseCase({ parentRepo, childRepo, eventBus, dataSource });
      const result = await useCase.execute({
        keycloakId: 'kc-uuid',
        username: 'testuser',
        name: 'Alice',
        age: 8,
        avatarId: 'panda',
      });

      expect(result.name).toBe('Alice');
      expect(childRepo.save).toHaveBeenCalledTimes(1);
      expect(eventBus.publish).toHaveBeenCalledTimes(1);
    });

    it('passes the EntityManager to upsertByKeycloakId and save', async () => {
      const useCase = buildUseCase({ parentRepo, childRepo, eventBus, dataSource });
      await useCase.execute({
        keycloakId: 'kc-uuid',
        username: 'testuser',
        name: 'Alice',
        age: 8,
        avatarId: 'panda',
      });

      expect(parentRepo.upsertByKeycloakId).toHaveBeenCalledWith('kc-uuid', 'testuser', mockManager);
      expect(childRepo.save).toHaveBeenCalledWith(
        expect.objectContaining({ name: 'Alice' }),
        mockManager,
      );
    });
  });

  describe('transaction rollback on mid-transaction error', () => {
    it('propagates the error when childRepo.save throws', async () => {
      const dbError = new Error('DB write failed');
      childRepo.save = jest.fn().mockRejectedValue(dbError);

      // Simulate DataSource rolling back by re-throwing the error from the callback
      dataSource.transaction = jest.fn().mockImplementation(
        async (cb: (m: EntityManager) => Promise<unknown>) => {
          try {
            return await cb(mockManager as EntityManager);
          } catch (err) {
            // Tx rolled back; re-throw so the use-case caller sees the error
            throw err;
          }
        },
      );

      const useCase = buildUseCase({ parentRepo, childRepo, eventBus, dataSource });

      await expect(
        useCase.execute({
          keycloakId: 'kc-uuid',
          username: 'testuser',
          name: 'Alice',
          age: 8,
          avatarId: 'panda',
        }),
      ).rejects.toThrow('DB write failed');
    });

    it('does not publish event when childRepo.save throws', async () => {
      childRepo.save = jest.fn().mockRejectedValue(new Error('DB write failed'));

      dataSource.transaction = jest.fn().mockImplementation(
        async (cb: (m: EntityManager) => Promise<unknown>) => {
          try {
            return await cb(mockManager as EntityManager);
          } catch (err) {
            throw err;
          }
        },
      );

      const useCase = buildUseCase({ parentRepo, childRepo, eventBus, dataSource });

      await expect(
        useCase.execute({
          keycloakId: 'kc-uuid',
          username: 'testuser',
          name: 'Alice',
          age: 8,
          avatarId: 'panda',
        }),
      ).rejects.toThrow();

      // No event must have been emitted — child was never persisted
      expect(eventBus.publish).not.toHaveBeenCalled();
    });

    it('throws ConflictException when child name already exists', async () => {
      childRepo.existsByParentIdAndName = jest.fn().mockResolvedValue(true);

      const useCase = buildUseCase({ parentRepo, childRepo, eventBus, dataSource });

      await expect(
        useCase.execute({
          keycloakId: 'kc-uuid',
          username: 'testuser',
          name: 'Alice',
          age: 8,
          avatarId: 'panda',
        }),
      ).rejects.toThrow(ConflictException);

      expect(childRepo.save).not.toHaveBeenCalled();
      expect(eventBus.publish).not.toHaveBeenCalled();
    });
  });
});
