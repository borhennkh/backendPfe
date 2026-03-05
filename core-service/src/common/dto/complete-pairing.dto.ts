import { IsString, Length, Matches } from 'class-validator';

export class CompletePairingDto {
  /** 6-digit numeric pairing code displayed on the parent's screen */
  @IsString()
  @Length(6, 6, { message: 'code must be exactly 6 digits' })
  @Matches(/^\d{6}$/, { message: 'code must contain only digits' })
  code!: string;
}
