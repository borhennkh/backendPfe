import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { ConfigController } from './config.controller';
import { ConfigService } from './config.service';
import { ParentDailyConfig } from './entities/parent-daily-config.entity';

@Module({
  imports: [TypeOrmModule.forFeature([ParentDailyConfig])],
  controllers: [ConfigController],
  providers: [ConfigService],
  exports: [ConfigService]
})
export class ConfigModule {}
