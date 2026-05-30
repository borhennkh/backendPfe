import { IsIn, IsInt, IsOptional, IsString, Max, MaxLength, Min, MinLength } from 'class-validator';
import { VALID_AVATAR_IDS } from '../../domain/value-objects/avatar-id.vo';

export class UpdateChildDto {
  @IsOptional()
  @IsString()
  @MinLength(2, { message: 'name must be at least 2 characters long' })
  @MaxLength(100, { message: 'name must be at most 100 characters long' })
  name?: string;

  @IsOptional()
  @IsInt()
  @Min(3, { message: 'age must be at least 3' })
  @Max(17, { message: 'age must be at most 17' })
  age?: number;

  @IsOptional()
  @IsIn([...VALID_AVATAR_IDS], {
    message: `avatarId must be one of: ${VALID_AVATAR_IDS.join(', ')}`,
  })
  avatarId?: string;
}
