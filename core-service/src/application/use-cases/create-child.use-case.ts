import { ConflictException, Inject, Injectable } from '@nestjs/common';
import { InjectDataSource } from '@nestjs/typeorm';
import { DataSource } from 'typeorm';
import { type ChildRepository, CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import { type ParentRepository, PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import { AvatarId } from '../../domain/value-objects/avatar-id.vo';
import { ChildStatus } from '../../domain/value-objects/child-status.vo';
import { ChildCreatedEvent } from '../../domain/events/child-created.event';
import { type EventBus, EVENT_BUS } from '../event-bus/event-bus.interface';
import { Child } from '../../domain/entities/child.entity';

export interface CreateChildCommand {
  keycloakId: string;
  username: string;
  name: string;
  age: number;
  avatarId: string;
}

@Injectable()
export class CreateChildUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
    @Inject(EVENT_BUS)
    private readonly eventBus: EventBus,
    @InjectDataSource()
    private readonly dataSource: DataSource,
  ) {}

  async execute(command: CreateChildCommand): Promise<Child> {
    const avatarId = AvatarId.create(command.avatarId);

    return this.dataSource.transaction(async (manager) => {
      const parent = await this.parentRepo.upsertByKeycloakId(
        command.keycloakId,
        command.username,
        manager,
      );

      const nameConflict = await this.childRepo.existsByParentIdAndName(
        parent.id,
        command.name,
      );

      if (nameConflict) {
        throw new ConflictException({
          code: 'CHILD_NAME_DUPLICATE',
          message: `A child named "${command.name}" already exists under this account`,
        });
      }

      const child = await this.childRepo.save(
        {
          parentId: parent.id,
          name: command.name,
          age: command.age,
          avatarId,
          status: ChildStatus.pending(),
        },
        manager,
      );

      // Event published after successful DB writes, inside the transaction callback.
      await this.eventBus.publish(
        new ChildCreatedEvent(child.id, parent.id, child.name, child.avatarId.toString()),
      );

      return child;
    });
  }
}
