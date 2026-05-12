import { Body, Controller, HttpCode, HttpException, HttpStatus, Inject, Post } from '@nestjs/common';
import { CompletePairingUseCase } from '../../application/use-cases/complete-pairing.use-case';
import { CompletePairingDto } from '../../common/dto/complete-pairing.dto';
import { CHILD_REPOSITORY, type ChildRepository } from '../../domain/repositories/child.repository';

@Controller('pairing')
export class PairingController {
  constructor(
    private readonly completePairingUseCase: CompletePairingUseCase,
    @Inject(CHILD_REPOSITORY)
    private readonly childRepo: ChildRepository,
  ) {}

  /**
   * POST /pairing/complete
   *
   * Called by the child device with the 6-digit code shown on the parent's screen.
   * No authentication guard — the pairing code IS the credential for this endpoint.
   */
  @Post('complete')
  @HttpCode(HttpStatus.OK)
  async complete(@Body() dto: CompletePairingDto) {
    const result = await this.completePairingUseCase.execute({
      code: dto.code,
    });

    // Fetch child profile to include in response — childId comes from the session, not the request
    const child = await this.childRepo.findByIdAndParentId(result.childId, result.parentId);
    if (!child) {
      throw new HttpException(
        { code: 'CHILD_NOT_FOUND', message: 'Child profile not found' },
        HttpStatus.NOT_FOUND,
      );
    }
    
    return {
      accessToken: result.accessToken,
      refreshToken: result.refreshToken,
      deviceId: result.deviceId,
      childProfile: {
        id: child.id,
        name: child.name,
        age: child.age,
        avatarId: child.avatarId.toString(),
        status: child.status.getValue(),
        createdAt: child.createdAt.toISOString(),
        parentId: child.parentId,
      },
    };
  }
}
