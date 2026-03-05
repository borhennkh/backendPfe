import { MigrationInterface, QueryRunner } from 'typeorm';

export class AddChildStatusColumn1740827100000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    // Step 1 — Add column with NOT NULL default so existing rows get 'pending_link'
    await queryRunner.query(`
      ALTER TABLE "child"
      ADD COLUMN "status" varchar(20) NOT NULL DEFAULT 'pending_link'
    `);

    // Step 2 — CHECK constraint restricts to allowed lifecycle values
    await queryRunner.query(`
      ALTER TABLE "child"
      ADD CONSTRAINT "CHK_CHILD_STATUS"
      CHECK (status IN ('pending_link', 'active', 'disabled'))
    `);

    // Step 3 — Composite index on (parent_id, status) for future filtered queries
    await queryRunner.query(`
      CREATE INDEX "IDX_CHILD_PARENT_STATUS"
      ON "child" ("parent_id", "status")
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`DROP INDEX IF EXISTS "IDX_CHILD_PARENT_STATUS"`);
    await queryRunner.query(`ALTER TABLE "child" DROP CONSTRAINT IF EXISTS "CHK_CHILD_STATUS"`);
    await queryRunner.query(`ALTER TABLE "child" DROP COLUMN IF EXISTS "status"`);
  }
}
