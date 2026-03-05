import {
  Body,
  Controller,
  Get,
  HttpCode,
  HttpStatus,
  Param,
  Post,
  Req,
  UseGuards,
} from '@nestjs/common';
import { plainToInstance } from 'class-transformer';
import { JwtAuthGuard } from '../../infrastructure/auth/jwt-auth.guard';
import { CreateChildUseCase } from '../../application/use-cases/create-child.use-case';
import { GetParentProfileUseCase } from '../../application/use-cases/get-parent-profile.use-case';
import { InitiatePairingSessionUseCase } from '../../application/use-cases/initiate-pairing-session.use-case';
import { GetPairingStatusUseCase } from '../../application/use-cases/get-pairing-status.use-case';
import type { Parent } from '../../domain/entities/parent.entity';
import type { Child } from '../../domain/entities/child.entity';
import { ChildResponseDto } from '../../common/dto/child-response.dto';
import { ParentResponseDto } from '../../common/dto/parent-response.dto';
import { CreateChildDto } from '../../common/dto/create-child.dto';
import type { AuthenticatedRequest } from '../../common/interfaces/authenticated-request.interface';

@Controller('parent')
export class ParentController {
  constructor(
    private readonly getParentProfileUseCase: GetParentProfileUseCase,
    private readonly createChildUseCase: CreateChildUseCase,
    private readonly initiatePairingSessionUseCase: InitiatePairingSessionUseCase,
    private readonly getPairingStatusUseCase: GetPairingStatusUseCase,
  ) {}

  @Get('me')
  @UseGuards(JwtAuthGuard)
  async getMyProfile(@Req() req: AuthenticatedRequest): Promise<ParentResponseDto> {
    const parent = await this.getParentProfileUseCase.execute({
      keycloakId: req.user.sub,
      username: req.user.preferredUsername,
    });
    return this.toParentResponse(parent);
  }

  @Post('me/children')
  @UseGuards(JwtAuthGuard)
  @HttpCode(HttpStatus.CREATED)
  async addChild(
    @Req() req: AuthenticatedRequest,
    @Body() dto: CreateChildDto,
  ): Promise<ChildResponseDto> {
    const child = await this.createChildUseCase.execute({
      keycloakId: req.user.sub,
      username: req.user.preferredUsername,
      name: dto.name,
      age: dto.age,
      avatarId: dto.avatarId,
    });
    return this.toChildResponse(child);
  }

  @Get('me/children/:childId/pairing-status')
  @UseGuards(JwtAuthGuard)
  async getPairingStatus(
    @Req() req: AuthenticatedRequest,
    @Param('childId') childId: string,
  ) {
    return this.getPairingStatusUseCase.execute({
      keycloakId: req.user.sub,
      childId,
    });
  }

  @Post('me/children/:childId/pairing-session')
  @UseGuards(JwtAuthGuard)
  @HttpCode(HttpStatus.CREATED)
  async initiatePairing(
    @Req() req: AuthenticatedRequest,
    @Param('childId') childId: string,
  ) {
    const result = await this.initiatePairingSessionUseCase.execute({
      keycloakId: req.user.sub,
      username: req.user.preferredUsername,
      childId,
    });
    return {
      sessionId: result.sessionId,
      code: result.code,
      expiresAt: result.expiresAt,
    };
  }

  private toParentResponse(parent: Parent): ParentResponseDto {
    return plainToInstance(ParentResponseDto, {
      id: parent.id,
      username: parent.username,
      createdAt: parent.createdAt,
      children: parent.children.map((c) => this.toChildResponsePlain(c)),
    });
  }

  private toChildResponse(child: Child): ChildResponseDto {
    return plainToInstance(ChildResponseDto, this.toChildResponsePlain(child));
  }

  private toChildResponsePlain(child: Child): Record<string, unknown> {
    return {
      id: child.id,
      name: child.name,
      age: child.age,
      avatarId: child.avatarId.toString(),
      createdAt: child.createdAt,
      parentId: child.parentId,
      status: child.status.getValue(),
    };
  }
}
