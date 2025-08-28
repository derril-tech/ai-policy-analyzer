import { Module } from '@nestjs/common';
import { DSRService } from './dsr.service';
import { DSRController } from './dsr.controller';
import { AuditModule } from '../audit/audit.module';
import { SecurityModule } from '../security/security.module';

@Module({
  imports: [AuditModule, SecurityModule],
  controllers: [DSRController],
  providers: [DSRService],
  exports: [DSRService],
})
export class DSRModule {}
