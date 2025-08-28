import { Module, MiddlewareConsumer } from '@nestjs/common';
import { ConfigModule } from '@nestjs/config';
import { ThrottlerModule } from '@nestjs/throttler';
import { TypeOrmModule } from '@nestjs/typeorm';
import { RegulationsModule } from './regulations/regulations.module';
import { QaModule } from './qa/qa.module';
import { AuthModule } from './auth/auth.module';
import { ExportsModule } from './exports/exports.module';
import { HealthModule } from './health/health.module';
import { SecurityModule } from './security/security.module';
import { AuditModule } from './audit/audit.module';
import { DSRModule } from './dsr/dsr.module';
import { ImpactsModule } from './impacts/impacts.module';
import { UpdatesModule } from './updates/updates.module';
import { DatabaseConfig } from './config/database.config';
import { SecurityMiddleware, apiRateLimit, authRateLimit, exportRateLimit } from './security/security.middleware';

@Module({
  imports: [
    ConfigModule.forRoot({
      isGlobal: true,
      envFilePath: ['.env.local', '.env'],
    }),
    ThrottlerModule.forRoot([
      {
        ttl: 60000, // 1 minute
        limit: 100, // requests per ttl
      },
    ]),
    TypeOrmModule.forRootAsync({
      useClass: DatabaseConfig,
    }),
    RegulationsModule,
    QaModule,
    AuthModule,
    ExportsModule,
    HealthModule,
    SecurityModule,
    AuditModule,
    DSRModule,
    ImpactsModule,
    UpdatesModule,
  ],
})
export class AppModule {
  configure(consumer: MiddlewareConsumer) {
    // Apply rate limiting to specific routes
    consumer
      .apply(authRateLimit)
      .forRoutes('auth/*');

    consumer
      .apply(exportRateLimit)
      .forRoutes('exports/*');

    consumer
      .apply(apiRateLimit)
      .forRoutes('*');
  }
}
