import { Module } from '@nestjs/common';
import { ImpactsController } from './impacts.controller';
import { ImpactsService } from './impacts.service';

@Module({
  controllers: [ImpactsController],
  providers: [ImpactsService],
  exports: [ImpactsService],
})
export class ImpactsModule {}
