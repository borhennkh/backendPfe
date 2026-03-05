import { MigrationInterface, QueryRunner } from 'typeorm';

/**
 * Adds refresh_token_id to device for indexed refresh-token lookup.
 * Uses the tokenId.secret pattern: the tokenId is stored in plaintext (for
 * indexed lookup), while only the hash of the secret is stored.
 */
export class AddRefreshTokenIdToDevice1740827300000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "device"
        ADD COLUMN "refresh_token_id" varchar(64)
    `);

    await queryRunner.query(`
      CREATE UNIQUE INDEX "UQ_DEVICE_REFRESH_TOKEN_ID"
        ON "device" ("refresh_token_id")
        WHERE "refresh_token_id" IS NOT NULL
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`DROP INDEX IF EXISTS "UQ_DEVICE_REFRESH_TOKEN_ID"`);
    await queryRunner.query(`ALTER TABLE "device" DROP COLUMN "refresh_token_id"`);
  }
}
