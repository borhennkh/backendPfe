export class ChildCreatedEvent {
  readonly occurredAt: Date;

  constructor(
    public readonly childId: string,
    public readonly parentId: string,
    public readonly name: string,
    public readonly avatarId: string,
  ) {
    this.occurredAt = new Date();
  }
}
