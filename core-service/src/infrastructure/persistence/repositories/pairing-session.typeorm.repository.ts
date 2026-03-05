import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { EntityManager, Repository } from 'typeorm';
import { PairingSession } from '../../../domain/entities/pairing-session.entity';
import { PairingSessionRepository } from '../../../domain/repositories/pairing-session.repository';
import { PairingSessionOrmEntity } from '../orm-entities/pairing-session.orm-entity';

@Injectable()
export class PairingSessionTypeOrmRepository implements PairingSessionRepository {
  constructor(
    @InjectRepository(PairingSessionOrmEntity)
    private readonly repo: Repository<PairingSessionOrmEntity>,
  ) {}

  async save(session: PairingSession, manager?: EntityManager): Promise<PairingSession> {
    const repo = manager ? manager.getRepository(PairingSessionOrmEntity) : this.repo;

    const entity = repo.create({
      id: session.id,
      childId: session.childId,
      parentId: session.parentId,
      codeHash: session.codeHash,
      status: session.status,
      expiresAt: session.expiresAt,
      createdAt: session.createdAt,
      completedAt: session.completedAt ?? null,
    });

    const saved = await repo.save(entity);
    return this.toDomain(saved);
  }

  async findPendingByChildId(childId: string): Promise<PairingSession | null> {
    const orm = await this.repo.findOne({
      where: { childId, status: 'pending' },
      order: { createdAt: 'DESC' },
    });
    return orm ? this.toDomain(orm) : null;
  }

  async findPendingByCodeHash(codeHash: string): Promise<PairingSession | null> {
    const orm = await this.repo.findOne({
      where: { codeHash, status: 'pending' },
      order: { createdAt: 'DESC' },
    });
    return orm ? this.toDomain(orm) : null;
  }

  async findById(id: string): Promise<PairingSession | null> {
    const orm = await this.repo.findOne({ where: { id } });
    return orm ? this.toDomain(orm) : null;
  }

  async markExpired(id: string, manager?: EntityManager): Promise<void> {
    const repo = manager ? manager.getRepository(PairingSessionOrmEntity) : this.repo;
    await repo.update({ id }, { status: 'expired' });
  }

  async findLatestByChildId(childId: string): Promise<PairingSession | null> {
    const orm = await this.repo.findOne({
      where: { childId },
      order: { createdAt: 'DESC' },
    });
    return orm ? this.toDomain(orm) : null;
  }

  private toDomain(orm: PairingSessionOrmEntity): PairingSession {
    return new PairingSession({
      id: orm.id,
      childId: orm.childId,
      parentId: orm.parentId,
      codeHash: orm.codeHash,
      status: orm.status as 'pending' | 'completed' | 'expired',
      expiresAt: orm.expiresAt,
      createdAt: orm.createdAt,
      completedAt: orm.completedAt ?? undefined,
    });
  }
}
