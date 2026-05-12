import { ConflictException, Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { EntityManager, QueryFailedError, Repository } from 'typeorm';
import { Child } from '../../../domain/entities/child.entity';
import {
  ChildRepository,
  CreateChildParams,
  FindChildrenParams,
} from '../../../domain/repositories/child.repository';
import { AvatarId } from '../../../domain/value-objects/avatar-id.vo';
import { ChildStatus } from '../../../domain/value-objects/child-status.vo';
import { ChildOrmEntity } from '../orm-entities/child.orm-entity';

// Postgres unique violation error code
const PG_UNIQUE_VIOLATION = '23505';

@Injectable()
export class ChildTypeOrmRepository implements ChildRepository {
  constructor(
    @InjectRepository(ChildOrmEntity)
    private readonly repo: Repository<ChildOrmEntity>,
  ) {}

  async existsByParentIdAndName(parentId: string, name: string): Promise<boolean> {
    const count = await this.repo.count({ where: { parentId, name } });
    return count > 0;
  }

  async findByIdAndParentId(childId: string, parentId: string): Promise<Child | null> {
    const orm = await this.repo.findOne({ where: { id: childId, parentId } });
    return orm ? this.toDomain(orm) : null;
  }

  async findByParentId(params: FindChildrenParams): Promise<Child[]> {
    const { parentId, limit = 100, offset = 0 } = params;
    const orms = await this.repo.find({
      where: { parentId },
      order: { createdAt: 'ASC' },
      take: limit,
      skip: offset,
    });
    return orms.map((c) => this.toDomain(c));
  }

  async activateById(childId: string, manager?: EntityManager): Promise<void> {
    const repo = manager ? manager.getRepository(ChildOrmEntity) : this.repo;
    await repo.update({ id: childId }, { status: 'active' });
  }

  async save(params: CreateChildParams, manager?: EntityManager): Promise<Child> {
    const repo = manager ? manager.getRepository(ChildOrmEntity) : this.repo;
    const entity = repo.create({
      parentId: params.parentId,
      name: params.name,
      age: params.age,
      avatarId: params.avatarId.toString(),
      status: params.status.getValue(),
    });

    try {
      const saved = await repo.save(entity);
      return this.toDomain(saved);
    } catch (err) {
      if (
        err instanceof QueryFailedError &&
        (err as QueryFailedError & { code: string }).code === PG_UNIQUE_VIOLATION
      ) {
        throw new ConflictException({
          code: 'CHILD_NAME_DUPLICATE',
          message: `A child named "${params.name}" already exists under this account`,
        });
      }
      throw err;
    }
  }

  private toDomain(orm: ChildOrmEntity): Child {
    return new Child({
      id: orm.id,
      name: orm.name,
      age: orm.age,
      avatarId: AvatarId.create(orm.avatarId),
      createdAt: orm.createdAt,
      updatedAt: orm.updatedAt,
      parentId: orm.parentId,
      status: ChildStatus.from(orm.status),
    });
  }
}
