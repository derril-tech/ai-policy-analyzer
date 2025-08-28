import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { RegulationsController } from './regulations.controller';
import { RegulationsService } from './regulations.service';
import { Regulation } from './entities/regulation.entity';
import { Clause } from './entities/clause.entity';

@Module({
  imports: [TypeOrmModule.forFeature([Regulation, Clause])],
  controllers: [RegulationsController],
  providers: [RegulationsService],
  exports: [RegulationsService],
})
export class RegulationsModule {}
