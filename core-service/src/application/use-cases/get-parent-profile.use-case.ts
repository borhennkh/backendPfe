import { Inject, Injectable } from '@nestjs/common';
import { type ParentRepository, PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import { ParentCreatedEvent } from '../../domain/events/parent-created.event';
import { type EventBus, EVENT_BUS } from '../event-bus/event-bus.interface';
import { Parent } from '../../domain/entities/parent.entity';

export interface GetParentProfileCommand {
  keycloakId: string;
  username: string;
}

@Injectable()
export class GetParentProfileUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
    @Inject(EVENT_BUS)
    private readonly eventBus: EventBus,
  ) {}

  async execute(command: GetParentProfileCommand): Promise<Parent> {
    const existing = await this.parentRepo.findByKeycloakId(command.keycloakId);

    if (existing) {
      return existing;
    }

    const parent = await this.parentRepo.upsertByKeycloakId(
      command.keycloakId,
      command.username,
    );

    await this.eventBus.publish(
      new ParentCreatedEvent(parent.id, parent.keycloakId, parent.username),
    );

    return parent;
  }
}
