import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';

@Injectable()
export class AuditService {
  constructor() {
    // Repository injection would go here if we had an Audit entity
  }

  async logEvent(event: {
    userId?: string;
    action: string;
    resourceType: string;
    resourceId?: string;
    workspaceId?: string;
    details?: Record<string, any>;
    ipAddress?: string;
    userAgent?: string;
    success: boolean;
    errorMessage?: string;
  }): Promise<void> {
    const auditEntry = {
      user_id: event.userId || 'anonymous',
      action: event.action,
      resource_type: event.resourceType,
      resource_id: event.resourceId,
      workspace_id: event.workspaceId,
      details: event.details || {},
      ip_address: event.ipAddress,
      user_agent: event.userAgent,
      success: event.success,
      error_message: event.errorMessage,
      timestamp: new Date().toISOString(),
    };

    // Log to database (would use repository in real implementation)
    console.log('[AUDIT]', JSON.stringify(auditEntry));

    // Could also send to external logging service
    // await this.externalAuditService.log(auditEntry);
  }

  async logSearch(query: {
    userId?: string;
    workspaceId?: string;
    searchType: 'regulation' | 'clause' | 'qa' | 'comparison';
    query: string;
    filters?: Record<string, any>;
    resultsCount: number;
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: query.userId,
      action: 'search',
      resourceType: query.searchType,
      workspaceId: query.workspaceId,
      details: {
        query: query.query,
        filters: query.filters,
        results_count: query.resultsCount,
      },
      ipAddress: query.ipAddress,
      userAgent: query.userAgent,
      success: true,
    });
  }

  async logRegulationAccess(access: {
    userId?: string;
    regulationId: string;
    workspaceId?: string;
    action: 'view' | 'update' | 'delete' | 'export';
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: access.userId,
      action: `regulation.${access.action}`,
      resourceType: 'regulation',
      resourceId: access.regulationId,
      workspaceId: access.workspaceId,
      details: {
        action: access.action,
      },
      ipAddress: access.ipAddress,
      userAgent: access.userAgent,
      success: true,
    });
  }

  async logQaInteraction(interaction: {
    userId?: string;
    workspaceId?: string;
    question: string;
    sessionId: string;
    hasAnswer: boolean;
    citationsCount: number;
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: interaction.userId,
      action: 'qa.ask',
      resourceType: 'qa_session',
      resourceId: interaction.sessionId,
      workspaceId: interaction.workspaceId,
      details: {
        question: interaction.question,
        has_answer: interaction.hasAnswer,
        citations_count: interaction.citationsCount,
      },
      ipAddress: interaction.ipAddress,
      userAgent: interaction.userAgent,
      success: true,
    });
  }

  async logExport(exportData: {
    userId?: string;
    workspaceId?: string;
    exportId: string;
    type: string;
    format: string;
    fileSize: number;
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: exportData.userId,
      action: 'export.create',
      resourceType: 'export',
      resourceId: exportData.exportId,
      workspaceId: exportData.workspaceId,
      details: {
        export_type: exportData.type,
        format: exportData.format,
        file_size: exportData.fileSize,
      },
      ipAddress: exportData.ipAddress,
      userAgent: exportData.userAgent,
      success: true,
    });
  }

  async logComparison(comparison: {
    userId?: string;
    workspaceId?: string;
    comparisonId: string;
    regulation1Id: string;
    regulation2Id: string;
    similarityScore: number;
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: comparison.userId,
      action: 'comparison.create',
      resourceType: 'comparison',
      resourceId: comparison.comparisonId,
      workspaceId: comparison.workspaceId,
      details: {
        regulation_1_id: comparison.regulation1Id,
        regulation_2_id: comparison.regulation2Id,
        similarity_score: comparison.similarityScore,
      },
      ipAddress: comparison.ipAddress,
      userAgent: comparison.userAgent,
      success: true,
    });
  }

  async logAuthEvent(event: {
    userId?: string;
    action: 'login' | 'logout' | 'password_change' | 'api_key_create' | 'api_key_delete';
    ipAddress?: string;
    userAgent?: string;
    success: boolean;
    errorMessage?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: event.userId,
      action: `auth.${event.action}`,
      resourceType: 'authentication',
      details: {
        action: event.action,
      },
      ipAddress: event.ipAddress,
      userAgent: event.userAgent,
      success: event.success,
      errorMessage: event.errorMessage,
    });
  }

  async logSecurityEvent(event: {
    userId?: string;
    action: 'rate_limit_exceeded' | 'suspicious_activity' | 'blocked_request';
    ipAddress?: string;
    userAgent?: string;
    details?: Record<string, any>;
  }): Promise<void> {
    await this.logEvent({
      userId: event.userId,
      action: `security.${event.action}`,
      resourceType: 'security',
      details: event.details || {},
      ipAddress: event.ipAddress,
      userAgent: event.userAgent,
      success: false,
      errorMessage: event.action,
    });
  }

  async logApiAccess(access: {
    userId?: string;
    method: string;
    path: string;
    statusCode: number;
    responseTime: number;
    ipAddress?: string;
    userAgent?: string;
  }): Promise<void> {
    await this.logEvent({
      userId: access.userId,
      action: 'api.access',
      resourceType: 'api_endpoint',
      details: {
        method: access.method,
        path: access.path,
        status_code: access.statusCode,
        response_time_ms: access.responseTime,
      },
      ipAddress: access.ipAddress,
      userAgent: access.userAgent,
      success: access.statusCode < 400,
    });
  }

  async getAuditTrail(filters: {
    userId?: string;
    workspaceId?: string;
    action?: string;
    resourceType?: string;
    startDate?: Date;
    endDate?: Date;
    limit?: number;
    offset?: number;
  }): Promise<any[]> {
    // This would query the audit log from database
    // For now, return mock data
    return [
      {
        id: 'audit-1',
        user_id: filters.userId || 'user-123',
        action: filters.action || 'search',
        resource_type: filters.resourceType || 'regulation',
        timestamp: new Date().toISOString(),
        details: { query: 'data protection' },
      },
    ];
  }

  async getUserActivity(userId: string, days: number = 30): Promise<any[]> {
    // Get activity for a specific user
    return this.getAuditTrail({
      userId,
      startDate: new Date(Date.now() - days * 24 * 60 * 60 * 1000),
    });
  }

  async getWorkspaceActivity(workspaceId: string, days: number = 30): Promise<any[]> {
    // Get activity for a specific workspace
    return this.getAuditTrail({
      workspaceId,
      startDate: new Date(Date.now() - days * 24 * 60 * 60 * 1000),
    });
  }
}
