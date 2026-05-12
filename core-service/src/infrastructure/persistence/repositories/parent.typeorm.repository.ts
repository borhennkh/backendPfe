import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { EntityManager, Repository } from 'typeorm';
import { Child } from '../../../domain/entities/child.entity';
import { Parent } from '../../../domain/entities/parent.entity';
import { ParentRepository } from '../../../domain/repositories/parent.repository';
import { AvatarId } from '../../../domain/value-objects/avatar-id.vo';
import { ChildStatus } from '../../../domain/value-objects/child-status.vo';
import { ChildOrmEntity } from '../orm-entities/child.orm-entity';
import { ParentOrmEntity } from '../orm-entities/parent.orm-entity';

@Injectable()
export class ParentTypeOrmRepository implements ParentRepository {
  constructor(
    @InjectRepository(ParentOrmEntity)
    private readonly repo: Repository<ParentOrmEntity>,
  ) {}

  async findByKeycloakId(keycloakId: string): Promise<Parent | null> {
    const orm = await this.repo.findOne({
      where: { keycloakId },
      relations: { children: true },
      order: { children: { createdAt: 'ASC' } },
    });
    return orm ? this.toDomain(orm) : null;
  }

  async findById(id: string): Promise<Parent | null> {
    const orm = await this.repo.findOne({
      where: { id },
      relations: { children: true },
      order: { children: { createdAt: 'ASC' } },
    });
    return orm ? this.toDomain(orm) : null;
  }

  /**
   * Atomic upsert using Postgres INSERT … ON CONFLICT DO UPDATE.
   * Eliminates the read-then-write TOCTOU race present in findOrCreate.
   */
  async upsertByKeycloakId(keycloakId: string, username: string, manager?: EntityManager): Promise<Parent> {
    const repo = manager ? manager.getRepository(ParentOrmEntity) : this.repo;

    await repo
      .createQueryBuilder()
      .insert()
      .into(ParentOrmEntity)
      .values({ keycloakId, username })
      .orUpdate(['username'], ['keycloak_id'])
      .execute();

    const orm = await repo.findOneOrFail({
      where: { keycloakId },
      relations: { children: true },
      order: { children: { createdAt: 'ASC' } },
    });

    return this.toDomain(orm);
  }

  async save(parent: Parent, manager?: EntityManager): Promise<Parent> {
    const repo = manager ? manager.getRepository(ParentOrmEntity) : this.repo;
    const orm = repo.create({
      id: parent.id,
      keycloakId: parent.keycloakId,
      username: parent.username,
    });
    const saved = await repo.save(orm);
    return this.toDomain(saved);
  }

  private toDomain(orm: ParentOrmEntity): Parent {
    return new Parent({
      id: orm.id,
      keycloakId: orm.keycloakId,
      username: orm.username,
      createdAt: orm.createdAt,
      updatedAt: orm.updatedAt,
      children: (orm.children ?? []).map(
        (c: ChildOrmEntity) =>
          new Child({
            id: c.id,
            name: c.name,
            age: c.age,
            avatarId: AvatarId.create(c.avatarId),
            createdAt: c.createdAt,
            updatedAt: c.updatedAt,
            parentId: c.parentId,
            status: ChildStatus.from(c.status),
          }),
      ),
    });
  }
}
