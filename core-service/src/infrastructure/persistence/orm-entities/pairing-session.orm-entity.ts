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

@Entity('pairing_session')
@Check('CHK_PAIRING_SESSION_STATUS', `status IN ('pending', 'completed', 'expired')`)
@Index('IDX_PAIRING_SESSION_CHILD_STATUS', ['childId', 'status'])
@Index('IDX_PAIRING_SESSION_EXPIRES_AT', ['expiresAt'])
// Partial unique index: at most one pending session may carry a given code hash.
// Prevents two concurrent parents from holding the same active pairing code.
@Index('UQ_PAIRING_SESSION_CODE_HASH_PENDING', ['codeHash'], { unique: true, where: `"status" = 'pending'` })
export class PairingSessionOrmEntity {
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

  @Column({ name: 'code_hash', type: 'varchar', length: 255 })
  codeHash!: string;

  @Column({ type: 'varchar', length: 20 })
  status!: string;

  @Column({ name: 'expires_at', type: 'timestamptz' })
  expiresAt!: Date;

  @CreateDateColumn({ name: 'created_at', type: 'timestamptz' })
  createdAt!: Date;

  @Column({ name: 'completed_at', type: 'timestamptz', nullable: true })
  completedAt!: Date | null;
}
