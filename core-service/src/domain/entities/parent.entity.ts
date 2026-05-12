import type { Child } from './child.entity';

export class Parent {
  readonly id: string;
  readonly keycloakId: string;
  readonly username: string;
  readonly createdAt: Date;
  readonly updatedAt: Date;
  readonly children: Child[];

  constructor(params: {
    id: string;
    keycloakId: string;
    username: string;
    createdAt: Date;
    updatedAt: Date;
    children?: Child[];
  }) {
    this.id = params.id;
    this.keycloakId = params.keycloakId;
    this.username = params.username;
    this.createdAt = params.createdAt;
    this.updatedAt = params.updatedAt;
    this.children = params.children ?? [];
  }
}
