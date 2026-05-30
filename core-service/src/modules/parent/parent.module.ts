import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ParentOrmEntity } from '../../infrastructure/persistence/orm-entities/parent.orm-entity';
import { ChildOrmEntity } from '../../infrastructure/persistence/orm-entities/child.orm-entity';
import { ParentTypeOrmRepository } from '../../infrastructure/persistence/repositories/parent.typeorm.repository';
import { ChildTypeOrmRepository } from '../../infrastructure/persistence/repositories/child.typeorm.repository';
import { PARENT_REPOSITORY } from '../../domain/repositories/parent.repository';
import { CHILD_REPOSITORY } from '../../domain/repositories/child.repository';
import { EVENT_BUS } from '../../application/event-bus/event-bus.interface';
import { InMemoryEventBus } from '../../application/event-bus/in-memory-event-bus';
import { CreateChildUseCase } from '../../application/use-cases/create-child.use-case';
import { UpdateChildUseCase } from '../../application/use-cases/update-child.use-case';
import { GetParentProfileUseCase } from '../../application/use-cases/get-parent-profile.use-case';
import { InitiatePairingSessionUseCase } from '../../application/use-cases/initiate-pairing-session.use-case';
import { GetPairingStatusUseCase } from '../../application/use-cases/get-pairing-status.use-case';
import { UpdateParentProfileUseCase } from '../../application/use-cases/update-parent-profile.use-case';
import { ChangeParentPasswordUseCase } from '../../application/use-cases/change-parent-password.use-case';
import { ParentController } from './parent.controller';
import { DeviceModule } from '../device/device.module';
import { SecurityModule } from '../../infrastructure/security/security.module';
import { KeycloakModule } from '../../infrastructure/keycloak/keycloak.module';

@Module({
  imports: [
    TypeOrmModule.forFeature([ParentOrmEntity, ChildOrmEntity]),
    // Provides PAIRING_SESSION_REPOSITORY (used by InitiatePairingSessionUseCase)
    DeviceModule,
    // Provides CryptoService (used by InitiatePairingSessionUseCase)
    SecurityModule,
    // Provides KeycloakAdminClient (used by profile + password use cases)
    KeycloakModule,
  ],
  providers: [
    { provide: PARENT_REPOSITORY, useClass: ParentTypeOrmRepository },
    { provide: CHILD_REPOSITORY, useClass: ChildTypeOrmRepository },
    { provide: EVENT_BUS, useClass: InMemoryEventBus },
    CreateChildUseCase,
    UpdateChildUseCase,
    GetParentProfileUseCase,
    InitiatePairingSessionUseCase,
    GetPairingStatusUseCase,
    UpdateParentProfileUseCase,
    ChangeParentPasswordUseCase,
  ],
  controllers: [ParentController],
})
export class ParentModule {}
