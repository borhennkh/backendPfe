import { MigrationInterface, QueryRunner } from 'typeorm';

export class AddAvatarCheckConstraint1740827000000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "child"
      ADD CONSTRAINT "CHK_CHILD_AVATAR"
      CHECK (avatar_id IN (
        'bear',
        'cat',
        'chicken',
        'gorilla',
        'meerkat',
        'panda',
        'rabbit'
      ))
    `);
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.query(`
      ALTER TABLE "child"
      DROP CONSTRAINT "CHK_CHILD_AVATAR"
    `);
  }
}
