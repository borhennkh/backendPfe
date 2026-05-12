import 'reflect-metadata';
import { DataSource } from 'typeorm';
import { ParentOrmEntity } from './infrastructure/persistence/orm-entities/parent.orm-entity';
import { ChildOrmEntity } from './infrastructure/persistence/orm-entities/child.orm-entity';
import { DeviceOrmEntity } from './infrastructure/persistence/orm-entities/device.orm-entity';
import { PairingSessionOrmEntity } from './infrastructure/persistence/orm-entities/pairing-session.orm-entity';

/**
 * TypeORM DataSource used exclusively by the migration CLI.
 * The runtime application uses TypeOrmModule.forRootAsync() in AppModule.
 *
 * Usage (compile first):
 *   npx tsc -p tsconfig.build.json
 *   npx typeorm migration:run   -d dist/data-source.js
 *   npx typeorm migration:generate src/migrations/<Name> -d dist/data-source.js
 */
export const AppDataSource = new DataSource({
  type: 'postgres',
  host: process.env.DB_HOST ?? 'localhost',
  port: Number(process.env.DB_PORT ?? 5432),
  username: process.env.DB_USER ?? 'postgres',
  password: process.env.DB_PASSWORD ?? 'postgres',
  database: process.env.DB_NAME ?? 'smartscreens',
  entities: [ParentOrmEntity, ChildOrmEntity, DeviceOrmEntity, PairingSessionOrmEntity],
  migrations: ['src/migrations/*.ts'],
  synchronize: false,
});
