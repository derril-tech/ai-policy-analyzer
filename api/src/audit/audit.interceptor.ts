import {
  Injectable,
  NestInterceptor,
  ExecutionContext,
  CallHandler,
  Logger,
} from '@nestjs/common';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';
import { AuditService } from './audit.service';

@Injectable()
export class AuditInterceptor implements NestInterceptor {
  private readonly logger = new Logger(AuditInterceptor.name);

  constructor(private readonly auditService: AuditService) {}

  intercept(context: ExecutionContext, next: CallHandler): Observable<any> {
    const request = context.switchToHttp().getRequest();
    const response = context.switchToHttp().getResponse();
    const startTime = Date.now();

    // Extract request information
    const userId = this.extractUserId(request);
    const workspaceId = this.extractWorkspaceId(request);
    const ipAddress = this.extractIpAddress(request);
    const userAgent = request.get('User-Agent');

    const method = request.method;
    const path = request.route?.path || request.url;

    return next.handle().pipe(
      tap(async (data) => {
        const responseTime = Date.now() - startTime;
        const statusCode = response.statusCode;

        // Log API access
        try {
          await this.auditService.logApiAccess({
            userId,
            method,
            path,
            statusCode,
            responseTime,
            ipAddress,
            userAgent,
          });
        } catch (error) {
          this.logger.error('Failed to log API access:', error);
        }

        // Log specific actions based on endpoint
        await this.logSpecificActions(request, response, userId, workspaceId, ipAddress, userAgent);
      }),
    );
  }

  private extractUserId(request: any): string | undefined {
    return (
      request.user?.id ||
      request.user?.sub ||
      request.user?.userId ||
      request.headers['x-user-id']
    );
  }

  private extractWorkspaceId(request: any): string | undefined {
    return (
      request.body?.workspace_id ||
      request.params?.workspaceId ||
      request.query?.workspace_id ||
      request.headers['x-workspace-id']
    );
  }

  private extractIpAddress(request: any): string | undefined {
    return (
      request.ip ||
      request.connection?.remoteAddress ||
      request.socket?.remoteAddress ||
      request.headers['x-forwarded-for']?.split(',')[0] ||
      request.headers['x-real-ip']
    );
  }

  private async logSpecificActions(
    request: any,
    response: any,
    userId: string | undefined,
    workspaceId: string | undefined,
    ipAddress: string | undefined,
    userAgent: string | undefined,
  ): Promise<void> {
    const method = request.method;
    const path = request.route?.path || request.url;

    try {
      // Log search operations
      if (path.includes('/regulations') && method === 'GET') {
        const hasSearchParam = request.query && Object.keys(request.query).length > 0;
        if (hasSearchParam) {
          await this.auditService.logSearch({
            userId,
            workspaceId,
            searchType: 'regulation',
            query: JSON.stringify(request.query),
            filters: request.query,
            resultsCount: 0, // Would need to extract from response
            ipAddress,
            userAgent,
          });
        }
      }

      // Log regulation ingestion
      if (path.includes('/regulations/ingest') && method === 'POST') {
        const regulationData = request.body;
        await this.auditService.logRegulationAccess({
          userId,
          regulationId: response.locals?.regulationId || 'unknown',
          workspaceId,
          action: 'create',
          ipAddress,
          userAgent,
        });
      }

      // Log QA interactions
      if (path.includes('/qa') && method === 'POST') {
        const qaData = request.body;
        await this.auditService.logQaInteraction({
          userId,
          workspaceId,
          question: qaData.question,
          sessionId: response.locals?.sessionId || 'unknown',
          hasAnswer: false,
          citationsCount: 0,
          ipAddress,
          userAgent,
        });
      }

      // Log export operations
      if (path.includes('/exports/report') && method === 'POST') {
        const exportData = request.body;
        await this.auditService.logExport({
          userId,
          workspaceId,
          exportId: response.locals?.exportId || 'unknown',
          type: exportData.type,
          format: exportData.format,
          fileSize: 0,
          ipAddress,
          userAgent,
        });
      }

    } catch (error) {
      this.logger.error('Failed to log specific action:', error);
    }
  }
}
