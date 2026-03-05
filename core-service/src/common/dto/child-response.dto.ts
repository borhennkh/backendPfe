import { Exclude, Expose } from 'class-transformer';

@Exclude()
export class ChildResponseDto {
  @Expose()
  id!: string;

  @Expose()
  name!: string;

  @Expose()
  age!: number;

  @Expose()
  avatarId!: string;

  @Expose()
  createdAt!: Date;

  @Expose()
  parentId!: string;

  @Expose()
  status!: string;
}
