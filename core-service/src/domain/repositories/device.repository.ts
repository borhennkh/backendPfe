import type { EntityManager } from 'typeorm';
import { Device } from '../entities/device.entity';

export interface DeviceRepository {
  /** Persist a new or updated device. Pass manager to participate in an existing transaction. */
  save(device: Device, manager?: EntityManager): Promise<Device>;

  /** Return the single active device for a child, or null if none exists. */
  findActiveByChildId(childId: string): Promise<Device | null>;

  /**
   * Indexed lookup by the public token ID portion of a refresh token.
   * Returns null if no device has that tokenId.
   */
  findByRefreshTokenId(tokenId: string): Promise<Device | null>;

  /**
   * Set status = 'revoked' and revoked_at = NOW() for all active devices belonging
   * to the given child. Pass manager to participate in an existing transaction.
   */
  revokeActiveByChildId(childId: string, manager?: EntityManager): Promise<void>;
}

export const DEVICE_REPOSITORY = Symbol('DeviceRepository');
