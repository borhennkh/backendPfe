import { Inject, Injectable } from '@nestjs/common';
import { Parent } from '../../domain/entities/parent.entity';
import type { ParentRepository } from '../../domain/repositories/parent.repository';
import { PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';

export interface CompleteOnboardingInput {
  keycloakId: string;
  username: string;
}

@Injectable()
export class CompleteOnboardingUseCase {
  constructor(
    @Inject(PARENT_REPOSITORY)
    private readonly parentRepo: ParentRepository,
  ) {}

  async execute(input: CompleteOnboardingInput): Promise<Parent> {
    return this.parentRepo.upsertByKeycloakId(
      input.keycloakId,
      input.username,
    );
  }
}
