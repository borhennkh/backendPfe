import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { EntityManager, Repository } from 'typeorm';
import { Device } from '../../../domain/entities/device.entity';
import { DeviceRepository } from '../../../domain/repositories/device.repository';
import { DeviceOrmEntity } from '../orm-entities/device.orm-entity';

@Injectable()
export class DeviceTypeOrmRepository implements DeviceRepository {
  constructor(
    @InjectRepository(DeviceOrmEntity)
    private readonly repo: Repository<DeviceOrmEntity>,
  ) {}

  async save(device: Device, manager?: EntityManager): Promise<Device> {
    const repo = manager ? manager.getRepository(DeviceOrmEntity) : this.repo;

    const entity = repo.create({
      id: device.id,
      childId: device.childId,
      parentId: device.parentId,
      status: device.status,
      createdAt: device.createdAt,
      revokedAt: device.revokedAt ?? null,
      refreshTokenId: device.refreshTokenId ?? null,
      refreshTokenHash: device.refreshTokenHash ?? null,
    });

    const saved = await repo.save(entity);
    return this.toDomain(saved);
  }

  async findActiveByChildId(childId: string): Promise<Device | null> {
    const orm = await this.repo.findOne({
      where: { childId, status: 'active' },
    });
    return orm ? this.toDomain(orm) : null;
  }

  async findByRefreshTokenId(tokenId: string): Promise<Device | null> {
    const orm = await this.repo.findOne({ where: { refreshTokenId: tokenId } });
    return orm ? this.toDomain(orm) : null;
  }

  async revokeActiveByChildId(childId: string, manager?: EntityManager): Promise<void> {
    const repo = manager ? manager.getRepository(DeviceOrmEntity) : this.repo;
    await repo.update(
      { childId, status: 'active' },
      { status: 'revoked', revokedAt: new Date() },
    );
  }

  private toDomain(orm: DeviceOrmEntity): Device {
    return new Device({
      id: orm.id,
      childId: orm.childId,
      parentId: orm.parentId,
      status: orm.status as 'active' | 'revoked',
      createdAt: orm.createdAt,
      revokedAt: orm.revokedAt ?? undefined,
      refreshTokenId: orm.refreshTokenId ?? undefined,
      refreshTokenHash: orm.refreshTokenHash ?? undefined,
    });
  }
}
