export class ParentCreatedEvent {
  readonly occurredAt: Date;

  constructor(
    public readonly parentId: string,
    public readonly keycloakId: string,
    public readonly username: string,
  ) {
    this.occurredAt = new Date();
  }
}
