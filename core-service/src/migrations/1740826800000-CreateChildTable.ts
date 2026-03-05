import {
  MigrationInterface,
  QueryRunner,
  Table,
  TableIndex,
  TableForeignKey,
} from 'typeorm';

export class CreateChildTable1740826800000 implements MigrationInterface {
  public async up(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.createTable(
      new Table({
        name: 'child',
        columns: [
          {
            name: 'id',
            type: 'uuid',
            isPrimary: true,
            generationStrategy: 'uuid',
            default: 'uuid_generate_v4()',
          },
          {
            name: 'name',
            type: 'varchar',
            length: '100',
            isNullable: false,
          },
          {
            name: 'age',
            type: 'int',
            isNullable: false,
          },
          {
            name: 'avatar_id',
            type: 'varchar',
            length: '50',
            isNullable: false,
          },
          {
            name: 'created_at',
            type: 'timestamptz',
            default: 'now()',
            isNullable: false,
          },
          {
            name: 'updated_at',
            type: 'timestamptz',
            default: 'now()',
            isNullable: false,
          },
          {
            name: 'parent_id',
            type: 'uuid',
            isNullable: false,
          },
        ],
        checks: [
          {
            name: 'CHK_CHILD_AGE_RANGE',
            expression: 'age BETWEEN 3 AND 17',
          },
          {
            name: 'CHK_CHILD_NAME_LENGTH',
            expression: 'char_length(name) >= 2',
          },
        ],
        uniques: [
          {
            name: 'UQ_CHILD_PARENT_NAME',
            columnNames: ['parent_id', 'name'],
          },
        ],
      }),
      true,
    );

    // Index: parent_id for FK lookups
    await queryRunner.createIndex(
      'child',
      new TableIndex({
        name: 'IDX_CHILD_PARENT_ID',
        columnNames: ['parent_id'],
      }),
    );

    // Composite index: parent_id + created_at for sorted child queries
    await queryRunner.createIndex(
      'child',
      new TableIndex({
        name: 'IDX_CHILD_PARENT_CREATED_AT',
        columnNames: ['parent_id', 'created_at'],
      }),
    );

    await queryRunner.createForeignKey(
      'child',
      new TableForeignKey({
        name: 'FK_CHILD_PARENT',
        columnNames: ['parent_id'],
        referencedTableName: 'parent',
        referencedColumnNames: ['id'],
        onDelete: 'CASCADE',
      }),
    );
  }

  public async down(queryRunner: QueryRunner): Promise<void> {
    await queryRunner.dropForeignKey('child', 'FK_CHILD_PARENT');
    await queryRunner.dropIndex('child', 'IDX_CHILD_PARENT_CREATED_AT');
    await queryRunner.dropIndex('child', 'IDX_CHILD_PARENT_ID');
    await queryRunner.dropTable('child');
  }
}

