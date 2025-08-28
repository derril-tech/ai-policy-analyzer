import { Controller, Get, Query, Param, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiQuery } from '@nestjs/swagger';
import { AuditService } from './audit.service';
import { RbacGuard, RequirePermission } from '../auth/rbac.guard';

@ApiTags('audit')
@Controller('audit')
@UseGuards(RbacGuard)
export class AuditController {
  constructor(private readonly auditService: AuditService) {}

  @Get('events')
  @RequirePermission('audit', 'read')
  @ApiOperation({ summary: 'Get audit events with filtering' })
  @ApiResponse({
    status: 200,
    description: 'Audit events retrieved successfully',
  })
  @ApiQuery({ name: 'userId', required: false })
  @ApiQuery({ name: 'workspaceId', required: false })
  @ApiQuery({ name: 'action', required: false })
  @ApiQuery({ name: 'resourceType', required: false })
  @ApiQuery({ name: 'startDate', required: false })
  @ApiQuery({ name: 'endDate', required: false })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  async getAuditTrail(
    @Query('userId') userId?: string,
    @Query('workspaceId') workspaceId?: string,
    @Query('action') action?: string,
    @Query('resourceType') resourceType?: string,
    @Query('startDate') startDate?: string,
    @Query('endDate') endDate?: string,
    @Query('limit') limit?: number,
    @Query('offset') offset?: number,
  ) {
    const filters = {
      userId,
      workspaceId,
      action,
      resourceType,
      startDate: startDate ? new Date(startDate) : undefined,
      endDate: endDate ? new Date(endDate) : undefined,
      limit: limit || 50,
      offset: offset || 0,
    };

    return this.auditService.getAuditTrail(filters);
  }

  @Get('users/:userId/activity')
  @RequirePermission('audit', 'read')
  @ApiOperation({ summary: 'Get activity for a specific user' })
  @ApiResponse({
    status: 200,
    description: 'User activity retrieved successfully',
  })
  @ApiQuery({ name: 'days', required: false, type: Number })
  async getUserActivity(
    @Param('userId') userId: string,
    @Query('days') days?: number,
  ) {
    return this.auditService.getUserActivity(userId, days || 30);
  }

  @Get('workspaces/:workspaceId/activity')
  @RequirePermission('audit', 'read')
  @ApiOperation({ summary: 'Get activity for a specific workspace' })
  @ApiResponse({
    status: 200,
    description: 'Workspace activity retrieved successfully',
  })
  @ApiQuery({ name: 'days', required: false, type: Number })
  async getWorkspaceActivity(
    @Param('workspaceId') workspaceId: string,
    @Query('days') days?: number,
  ) {
    return this.auditService.getWorkspaceActivity(workspaceId, days || 30);
  }

  @Get('summary')
  @RequirePermission('audit', 'read')
  @ApiOperation({ summary: 'Get audit summary statistics' })
  @ApiResponse({
    status: 200,
    description: 'Audit summary retrieved successfully',
  })
  @ApiQuery({ name: 'days', required: false, type: Number })
  async getAuditSummary(@Query('days') days?: number) {
    const daysBack = days || 7;

    // This would aggregate audit data from the database
    // For now, return mock summary data
    return {
      period: `${daysBack} days`,
      total_events: 1250,
      events_by_type: {
        search: 450,
        api_access: 380,
        qa_ask: 220,
        export_create: 85,
        regulation_create: 65,
        comparison_create: 50,
      },
      events_by_user: {
        'user-123': 234,
        'user-456': 189,
        'user-789': 145,
        'anonymous': 682,
      },
      security_events: 12,
      error_events: 8,
      top_actions: [
        { action: 'search', count: 450 },
        { action: 'api.access', count: 380 },
        { action: 'qa.ask', count: 220 },
        { action: 'regulation.view', count: 120 },
        { action: 'export.create', count: 85 },
      ],
    };
  }

  @Get('compliance-report')
  @RequirePermission('audit', 'read')
  @ApiOperation({ summary: 'Generate compliance audit report' })
  @ApiResponse({
    status: 200,
    description: 'Compliance report generated successfully',
  })
  @ApiQuery({ name: 'workspaceId', required: false })
  @ApiQuery({ name: 'startDate', required: false })
  @ApiQuery({ name: 'endDate', required: false })
  async generateComplianceReport(
    @Query('workspaceId') workspaceId?: string,
    @Query('startDate') startDate?: string,
    @Query('endDate') endDate?: string,
  ) {
    // This would generate a compliance-focused audit report
    const report = {
      title: 'AI Policy Analyzer - Compliance Audit Report',
      generated_at: new Date().toISOString(),
      period: {
        start: startDate || '2024-01-01',
        end: endDate || new Date().toISOString().split('T')[0],
      },
      workspace_id: workspaceId || 'all',
      findings: {
        total_audited_actions: 1250,
        compliance_issues: 0,
        security_incidents: 2,
        data_access_violations: 0,
        unusual_patterns: 1,
      },
      recommendations: [
        'Implement additional monitoring for high-risk operations',
        'Review user access patterns for anomalies',
        'Consider implementing additional rate limiting for sensitive endpoints',
        'Regular security audits recommended',
      ],
      detailed_findings: [
        {
          type: 'security',
          severity: 'medium',
          description: 'Multiple failed authentication attempts detected',
          affected_users: 3,
          timestamp: '2024-01-15T10:30:00Z',
          remediation: 'Implement account lockout after failed attempts',
        },
        {
          type: 'anomaly',
          severity: 'low',
          description: 'Unusual data export pattern detected',
          details: 'Large volume of exports in short time period',
          timestamp: '2024-01-20T14:15:00Z',
          remediation: 'Monitor for potential data exfiltration',
        },
      ],
    };

    return report;
  }
}
