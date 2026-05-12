import { MigrationInterface, QueryRunner } from 'typeorm';

/**
 * Adds refresh_token_hash column to device table.
 * Nullable because it is set after device creation during pairing completion.
 */
export class AddRefreshTokenHashToDevice1740827100000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "device"
        ADD COLUMN "refresh_token_hash" varchar(255)
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "device"
        DROP COLUMN "refresh_token_hash"
    `);
  }
}
