export type DeviceStatus = 'active' | 'revoked';

export class Device {
  readonly id: string;
  readonly childId: string;
  readonly parentId: string;
  readonly createdAt: Date;

  // Mutable lifecycle fields
  status: DeviceStatus;
  revokedAt?: Date;
  /** Public token ID — stored in plaintext for indexed lookup. */
  refreshTokenId?: string;
  /** Hash of the token secret — never store the secret itself. */
  refreshTokenHash?: string;

  constructor(params: {
    id: string;
    childId: string;
    parentId: string;
    status: DeviceStatus;
    createdAt: Date;
    revokedAt?: Date;
    refreshTokenId?: string;
    refreshTokenHash?: string;
  }) {
    if (params.status !== 'active' && params.status !== 'revoked') {
      throw new Error(`Invalid device status: "${params.status}"`);
    }
    this.id = params.id;
    this.childId = params.childId;
    this.parentId = params.parentId;
    this.status = params.status;
    this.createdAt = params.createdAt;
    this.revokedAt = params.revokedAt;
    this.refreshTokenId = params.refreshTokenId;
    this.refreshTokenHash = params.refreshTokenHash;
  }

  /** Revoke this device. Idempotent — revoking an already-revoked device is a no-op. */
  revoke(): void {
    if (this.status === 'revoked') {
      return;
    }
    this.status = 'revoked';
    this.revokedAt = new Date();
  }
}
