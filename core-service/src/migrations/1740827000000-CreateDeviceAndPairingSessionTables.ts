import { MigrationInterface, QueryRunner } from 'typeorm';

/**
 * Creates:
 *   - device table with CHECK, composite index, and partial unique index
 *     (at most one active device per child at DB level)
 *   - pairing_session table with CHECK, composite index, and expires_at index
 */
export class CreateDeviceAndPairingSessionTables1740827000000
  implements MigrationInterface
{
  public async up(queryRunner: QueryRunner): Promise<void> {
    // ── device ─────────────────────────────────────────────────────────────
    await queryRunner.query(`
      CREATE TABLE "device" (
        "id"          uuid          NOT NULL DEFAULT uuid_generate_v4(),
        "child_id"    uuid          NOT NULL,
        "parent_id"   uuid          NOT NULL,
        "status"      varchar(20)   NOT NULL,
        "created_at"  timestamptz   NOT NULL DEFAULT now(),
        "revoked_at"  timestamptz,
        CONSTRAINT "PK_device" PRIMARY KEY ("id"),
        CONSTRAINT "CHK_DEVICE_STATUS" CHECK (status IN ('active', 'revoked')),
        CONSTRAINT "FK_DEVICE_CHILD"
          FOREIGN KEY ("child_id")
          REFERENCES "child" ("id")
          ON DELETE CASCADE,
        CONSTRAINT "FK_DEVICE_PARENT"
          FOREIGN KEY ("parent_id")
          REFERENCES "parent" ("id")
      )
    `);

    // Composite index for fast look-ups by child_id + status
    await queryRunner.query(`
      CREATE INDEX "IDX_DEVICE_CHILD_STATUS"
        ON "device" ("child_id", "status")
    `);

    // Partial unique index: at most ONE active device per child
    await queryRunner.query(`
      CREATE UNIQUE INDEX "UQ_DEVICE_CHILD_ACTIVE"
        ON "device" ("child_id")
        WHERE status = 'active'
    `);

    // ── pairing_session ────────────────────────────────────────────────────
    await queryRunner.query(`
      CREATE TABLE "pairing_session" (
        "id"            uuid          NOT NULL DEFAULT uuid_generate_v4(),
        "child_id"      uuid          NOT NULL,
        "code_hash"     varchar(255)  NOT NULL,
        "status"        varchar(20)   NOT NULL,
        "expires_at"    timestamptz   NOT NULL,
        "created_at"    timestamptz   NOT NULL DEFAULT now(),
        "completed_at"  timestamptz,
        CONSTRAINT "PK_pairing_session" PRIMARY KEY ("id"),
        CONSTRAINT "CHK_PAIRING_SESSION_STATUS"
          CHECK (status IN ('pending', 'completed', 'expired')),
        CONSTRAINT "FK_PAIRING_SESSION_CHILD"
          FOREIGN KEY ("child_id")
          REFERENCES "child" ("id")
          ON DELETE CASCADE
      )
    `);

    // Composite index for pending-session lookups by child
    await queryRunner.query(`
      CREATE INDEX "IDX_PAIRING_SESSION_CHILD_STATUS"
        ON "pairing_session" ("child_id", "status")
    `);

    // Index to support efficient expiry sweeps
    await queryRunner.query(`
      CREATE INDEX "IDX_PAIRING_SESSION_EXPIRES_AT"
        ON "pairing_session" ("expires_at")
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    // Drop in reverse order of creation (pairing_session first, then device)
    await queryRunner.query(`DROP INDEX IF EXISTS "IDX_PAIRING_SESSION_EXPIRES_AT"`);
    await queryRunner.query(`DROP INDEX IF EXISTS "IDX_PAIRING_SESSION_CHILD_STATUS"`);
    await queryRunner.query(`DROP TABLE IF EXISTS "pairing_session"`);

    await queryRunner.query(`DROP INDEX IF EXISTS "UQ_DEVICE_CHILD_ACTIVE"`);
    await queryRunner.query(`DROP INDEX IF EXISTS "IDX_DEVICE_CHILD_STATUS"`);
    await queryRunner.query(`DROP TABLE IF EXISTS "device"`);
  }
}
