import { MigrationInterface, QueryRunner } from 'typeorm';

/**
 * Adds a partial unique index on pairing_session.code_hash for pending sessions only.
 *
 * This guarantees at the database level that no two concurrent PENDING sessions
 * can ever share the same pairing code hash — preventing a collision where two
 * parents happen to receive the same 6-digit code at the same time.
 *
 * Completed/expired sessions are excluded from the uniqueness constraint, so the
 * same code can be reused across different pairing windows.
 */
export class AddUniquePendingCodeHashIndex1740827400000 implements MigrationInterface {
  name = 'AddUniquePendingCodeHashIndex1740827400000';

  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      CREATE UNIQUE INDEX "UQ_PAIRING_SESSION_CODE_HASH_PENDING"
      ON "pairing_session" ("code_hash")
      WHERE "status" = 'pending'
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      DROP INDEX IF EXISTS "UQ_PAIRING_SESSION_CODE_HASH_PENDING"
    `);
  }
}
