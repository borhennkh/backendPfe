import { MigrationInterface, QueryRunner } from 'typeorm';

/**
 * Adds parent_id FK to pairing_session.
 * Needed so that CompletePairing can derive parentId when creating a new Device.
 */
export class AddParentIdToPairingSession1740827200000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "pairing_session"
        ADD COLUMN "parent_id" uuid NOT NULL,
        ADD CONSTRAINT "FK_PAIRING_SESSION_PARENT"
          FOREIGN KEY ("parent_id")
          REFERENCES "parent" ("id")
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "pairing_session"
        DROP CONSTRAINT "FK_PAIRING_SESSION_PARENT",
        DROP COLUMN "parent_id"
    `);
  }
}
