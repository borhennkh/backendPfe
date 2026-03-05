import type { EntityManager } from 'typeorm';
import { Child } from '../entities/child.entity';
import { AvatarId } from '../value-objects/avatar-id.vo';
import { ChildStatus } from '../value-objects/child-status.vo';

export interface CreateChildParams {
  parentId: string;
  name: string;
  age: number;
  avatarId: AvatarId;
  status: ChildStatus;
}

export interface FindChildrenParams {
  parentId: string;
  limit?: number;
  offset?: number;
}

export interface ChildRepository {
  existsByParentIdAndName(parentId: string, name: string): Promise<boolean>;
  findByParentId(params: FindChildrenParams): Promise<Child[]>;
  /** Returns the child only if it belongs to the given parent; null otherwise. */
  findByIdAndParentId(childId: string, parentId: string): Promise<Child | null>;
  /** Pass manager to participate in an existing transaction. */
  save(params: CreateChildParams, manager?: EntityManager): Promise<Child>;
  /**
   * Set status = 'active' for the given child.
   * Pass manager to participate in an existing transaction.
   */
  activateById(childId: string, manager?: EntityManager): Promise<void>;
}

export const CHILD_REPOSITORY = Symbol('ChildRepository');
