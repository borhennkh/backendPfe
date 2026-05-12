import type { EntityManager } from 'typeorm';
import { Parent } from '../entities/parent.entity';

export interface ParentRepository {
  findByKeycloakId(keycloakId: string): Promise<Parent | null>;
  findById(id: string): Promise<Parent | null>;
  /**
   * Atomic upsert: insert if keycloakId does not exist, return existing otherwise.
   * Implementations must use INSERT ... ON CONFLICT DO UPDATE or equivalent.
   * Pass manager to participate in an existing transaction.
   */
  upsertByKeycloakId(keycloakId: string, username: string, manager?: EntityManager): Promise<Parent>;
  save(parent: Parent, manager?: EntityManager): Promise<Parent>;
}

export const PARENT_REPOSITORY = Symbol('ParentRepository');
