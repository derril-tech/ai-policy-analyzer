import { Module, MiddlewareConsumer } from '@nestjs/common';
import { SecurityService } from './security.service';
import { SecurityMiddleware } from './security.middleware';

@Module({
  providers: [SecurityService],
  exports: [SecurityService],
})
export class SecurityModule {
  configure(consumer: MiddlewareConsumer) {
    // Apply security middleware to all routes
    consumer
      .apply(SecurityMiddleware)
      .forRoutes('*');
  }
}
