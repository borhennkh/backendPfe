import { Exclude, Expose, Type } from 'class-transformer';
import { ChildResponseDto } from './child-response.dto';

@Exclude()
export class ParentResponseDto {
  @Expose()
  id!: string;

  @Expose()
  username!: string;

  @Expose()
  createdAt!: Date;

  @Expose()
  @Type(() => ChildResponseDto)
  children!: ChildResponseDto[];

  // keycloakId is intentionally NOT exposed
}
