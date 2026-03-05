import { Injectable, Logger } from '@nestjs/common';
import {
  DomainEvent,
  EventBus,
  EventHandler,
} from './event-bus.interface';

@Injectable()
export class InMemoryEventBus implements EventBus {
  private readonly logger = new Logger(InMemoryEventBus.name);
  private readonly handlers = new Map<string, EventHandler<DomainEvent>[]>();

  subscribe<T extends DomainEvent>(
    eventType: new (...args: unknown[]) => T,
    handler: EventHandler<T>,
  ): void {
    const key = eventType.name;
    const existing = this.handlers.get(key) ?? [];
    this.handlers.set(key, [...existing, handler as EventHandler<DomainEvent>]);
  }

  async publish(event: DomainEvent): Promise<void> {
    const key = event.constructor.name;
    const handlers = this.handlers.get(key) ?? [];

    for (const handler of handlers) {
      try {
        await handler.handle(event);
      } catch (err) {
        this.logger.error(
          { event: key, error: (err as Error).message },
          'Event handler threw an uncaught error',
        );
      }
    }
  }
}
