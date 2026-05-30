import { IsString, MaxLength, MinLength } from 'class-validator';

export class UpdateParentProfileDto {
  @IsString()
  @MinLength(1, { message: 'firstName cannot be empty' })
  @MaxLength(80)
  firstName!: string;
}
