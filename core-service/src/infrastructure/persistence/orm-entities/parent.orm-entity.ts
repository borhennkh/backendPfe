import {
  Column,
  CreateDateColumn,
  Entity,
  OneToMany,
  PrimaryGeneratedColumn,
  UpdateDateColumn,
} from 'typeorm';
import { ChildOrmEntity } from './child.orm-entity';

@Entity('parent')
export class ParentOrmEntity {
  @PrimaryGeneratedColumn('uuid')
  id!: string;

  @Column({ name: 'keycloak_id', type: 'varchar', unique: true })
  keycloakId!: string;

  @Column({ type: 'varchar' })
  username!: string;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;

  @OneToMany(() => ChildOrmEntity, (child) => child.parent)
  children!: ChildOrmEntity[];
}
