import type { EntityManager } from 'typeorm';
import { PairingSession } from '../entities/pairing-session.entity';

export interface PairingSessionRepository {
  /** Persist a new or updated pairing session. Pass manager to participate in an existing transaction. */
  save(session: PairingSession, manager?: EntityManager): Promise<PairingSession>;

  /** Return the most recent pending session for a child, or null if none exists. */
  findPendingByChildId(childId: string): Promise<PairingSession | null>;

  /** Find a pending, non-expired session by code hash — used by the child app to complete pairing with only the code. */
  findPendingByCodeHash(codeHash: string): Promise<PairingSession | null>;

  /** Look up a session by its primary key, or return null. */
  findById(id: string): Promise<PairingSession | null>;

  /**
   * Set status = 'expired' for the given session.
   * Pass manager to participate in an existing transaction.
   */
  markExpired(id: string, manager?: EntityManager): Promise<void>;

  /**
   * Return the most recently created session for a child regardless of status,
   * or null if the child has never had a session.
   */
  findLatestByChildId(childId: string): Promise<PairingSession | null>;
}

export const PAIRING_SESSION_REPOSITORY = Symbol('PairingSessionRepository');
