import {
  Check,
  Column,
  CreateDateColumn,
  Entity,
  Index,
  JoinColumn,
  ManyToOne,
  PrimaryGeneratedColumn,
} from 'typeorm';
import { ChildOrmEntity } from './child.orm-entity';
import { ParentOrmEntity } from './parent.orm-entity';

@Entity('device')
@Check('CHK_DEVICE_STATUS', `status IN ('active', 'revoked')`)
@Index('IDX_DEVICE_CHILD_STATUS', ['childId', 'status'])
export class DeviceOrmEntity {
  @PrimaryGeneratedColumn('uuid')
  id!: string;

  @Column({ name: 'child_id', type: 'uuid' })
  childId!: string;

  @ManyToOne(() => ChildOrmEntity, { onDelete: 'CASCADE', nullable: false })
  @JoinColumn({ name: 'child_id' })
  child!: ChildOrmEntity;

  @Column({ name: 'parent_id', type: 'uuid' })
  parentId!: string;

  @ManyToOne(() => ParentOrmEntity, { nullable: false })
  @JoinColumn({ name: 'parent_id' })
  parent!: ParentOrmEntity;

  @Column({ type: 'varchar', length: 20 })
  status!: string;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @Column({ name: 'revoked_at', type: 'timestamptz', nullable: true })
  revokedAt!: Date | null;

  @Column({ name: 'refresh_token_id', type: 'varchar', length: 64, nullable: true, unique: true })
  refreshTokenId!: string | null;

  @Column({ name: 'refresh_token_hash', type: 'varchar', length: 255, nullable: true })
  refreshTokenHash!: string | null;
}
