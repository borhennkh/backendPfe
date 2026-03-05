import { AvatarId } from '../value-objects/avatar-id.vo';
import { ChildStatus } from '../value-objects/child-status.vo';

export class Child {
  readonly id: string;
  readonly name: string;
  readonly age: number;
  readonly avatarId: AvatarId;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly parentId: string;
  // status is intentionally NOT readonly — lifecycle transitions mutate it
  status: ChildStatus;

  constructor(params: {
    id: string;
    name: string;
    age: number;
    avatarId: AvatarId;
    createdAt: Date;
    updatedAt: Date;
    parentId: string;
    status: ChildStatus;
  }) {
    this.id = params.id;
    this.name = params.name;
    this.age = params.age;
    this.avatarId = params.avatarId;
    this.createdAt = params.createdAt;
    this.updatedAt = params.updatedAt;
    this.parentId = params.parentId;
    this.status = params.status;
  }

  activate(): void {
    if (this.status.getValue() === 'disabled') {
      throw new Error('Cannot activate a disabled child');
    }
    this.status = ChildStatus.active();
  }

  disable(): void {
    this.status = ChildStatus.disabled();
  }
}
