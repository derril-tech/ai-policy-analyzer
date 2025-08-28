import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { QaController } from './qa.controller';
import { QaService } from './qa.service';
import { QaSession } from './entities/qa-session.entity';
import { Answer } from './entities/answer.entity';
import { Citation } from './entities/citation.entity';

@Module({
  imports: [TypeOrmModule.forFeature([QaSession, Answer, Citation])],
  controllers: [QaController],
  providers: [QaService],
  exports: [QaService],
})
export class QaModule {}