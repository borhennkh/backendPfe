import { ConflictException, Inject, Injectable, NotFoundException } from '@nestjs/common';
import { InjectDataSource } from '@nestjs/typeorm';
import { DataSource } from 'typeorm';
import { type ChildRepository, CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import { type ParentRepository, PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import { AvatarId } from '../../domain/value-objects/avatar-id.vo';
import { Child } from '../../domain/entities/child.entity';

export interface UpdateChildCommand {
  keycloakId: string;
  username: string;
  childId: string;
  name?: string;
  age?: number;
  avatarId?: string;
}

@Injectable()
export class UpdateChildUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
    @InjectDataSource()
    private readonly dataSource: DataSource,
  ) {}

  async execute(command: UpdateChildCommand): Promise<Child> {
    const avatarVo = command.avatarId !== undefined
      ? AvatarId.create(command.avatarId)
      : undefined;

    return this.dataSource.transaction(async (manager) => {
      const parent = await this.parentRepo.upsertByKeycloakId(
        command.keycloakId,
        command.username,
        manager,
      );

      const child = await this.childRepo.findByIdAndParentId(command.childId, parent.id);
      if (!child) {
        throw new NotFoundException({
          code: 'CHILD_NOT_FOUND',
          message: 'Child profile not found or does not belong to this account',
        });
      }

      if (command.name !== undefined && command.name !== child.name) {
        const nameTaken = await this.childRepo.existsByParentIdAndNameExcept(
          parent.id,
          command.name,
          child.id,
        );
        if (nameTaken) {
          throw new ConflictException({
            code: 'CHILD_NAME_DUPLICATE',
            message: `A child named "${command.name}" already exists under this account`,
          });
        }
      }

      return this.childRepo.updateById(
        {
          childId: child.id,
          name: command.name,
          age: command.age,
          avatarId: avatarVo,
        },
        manager,
      );
    });
  }
}
