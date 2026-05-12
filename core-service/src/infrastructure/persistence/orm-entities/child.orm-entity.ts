import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  JoinColumn,
  ManyToOne,
  PrimaryGeneratedColumn,
  UpdateDateColumn,
  Unique,
} from 'typeorm';
import { ParentOrmEntity } from './parent.orm-entity';

@Entity('child')
@Unique('UQ_CHILD_PARENT_NAME', ['parentId', 'name'])
export class ChildOrmEntity {
  @PrimaryGeneratedColumn('uuid')
  id!: string;

  @Column({ type: 'varchar', length: 100 })
  name!: string;

  @Column({ type: 'int' })
  age!: number;

  @Column({ name: 'avatar_id', type: 'varchar', length: 50 })
  avatarId!: string;

  @Column({ name: 'status', type: 'varchar', length: 20, default: 'pending_link' })
  status!: string;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @UpdateDateColumn({ name: 'updated_at', type: 'timestamptz' })
  updatedAt!: Date;

  @Index('IDX_CHILD_PARENT_CREATED', ['parentId', 'createdAt'])
  @Column({ name: 'parent_id', type: 'uuid' })
  parentId!: string;

  @ManyToOne(() => ParentOrmEntity, (parent) => parent.children, {
    onDelete: 'CASCADE',
    nullable: false,
  })
  @JoinColumn({ name: 'parent_id' })
  parent!: ParentOrmEntity;
}
