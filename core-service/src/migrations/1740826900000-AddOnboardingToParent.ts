import { MigrationInterface, QueryRunner } from 'typeorm';

export class AddOnboardingToParent1740826900000 implements MigrationInterface {
  name = 'AddOnboardingToParent1740826900000';

  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "parent"
      ADD COLUMN IF NOT EXISTS "has_completed_onboarding" boolean NOT NULL DEFAULT false
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "parent"
      DROP COLUMN IF EXISTS "has_completed_onboarding"
    `);
  }
}
