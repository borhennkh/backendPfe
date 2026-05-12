export interface DomainEvent {
  occurredAt: Date;
}

export interface EventHandler<T extends DomainEvent> {
  handle(event: T): Promise<void> | void;
}

export interface EventBus {
  publish(event: DomainEvent): Promise<void>;
  subscribe<T extends DomainEvent>(
    eventType: new (...args: unknown[]) => T,
    handler: EventHandler<T>,
  ): void;
}

export const EVENT_BUS = Symbol('EventBus');
