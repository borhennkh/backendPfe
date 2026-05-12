export type PairingSessionStatus = 'pending' | 'completed' | 'expired';

export class PairingSession {
  readonly id: string;
  readonly childId: string;
  readonly parentId: string;
  readonly codeHash: string;
  readonly expiresAt: Date;
  readonly createdAt: Date;

  // Mutable lifecycle fields
  status: PairingSessionStatus;
  completedAt?: Date;

  constructor(params: {
    id: string;
    childId: string;
    parentId: string;
    codeHash: string;
    status: PairingSessionStatus;
    expiresAt: Date;
    createdAt: Date;
    completedAt?: Date;
  }) {
    if (
      params.status !== 'pending' &&
      params.status !== 'completed' &&
      params.status !== 'expired'
    ) {
      throw new Error(`Invalid pairing session status: "${params.status}"`);
    }
    this.id = params.id;
    this.childId = params.childId;
    this.parentId = params.parentId;
    this.codeHash = params.codeHash;
    this.status = params.status;
    this.expiresAt = params.expiresAt;
    this.createdAt = params.createdAt;
    this.completedAt = params.completedAt;
  }

  /** Returns true if the session's expiry time is before `now`. */
  isExpired(now: Date): boolean {
    return now >= this.expiresAt;
  }

  /**
   * Mark the session as completed.
   * @throws if already expired or already completed.
   */
  complete(): void {
    if (this.status === 'completed') {
      throw new Error('Pairing session has already been completed');
    }
    if (this.status === 'expired') {
      throw new Error('Cannot complete an expired pairing session');
    }
    this.status = 'completed';
    this.completedAt = new Date();
  }

  /**
   * Mark the session as expired.
   * @throws if already completed.
   */
  expire(): void {
    if (this.status === 'completed') {
      throw new Error('Cannot expire a completed pairing session');
    }
    this.status = 'expired';
  }
}
