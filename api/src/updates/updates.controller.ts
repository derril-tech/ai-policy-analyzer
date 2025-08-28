import { Controller, Get, Post, Body, Param, Query, UseGuards, HttpStatus } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiQuery } from '@nestjs/swagger';
import { RbacGuard, RequirePermission } from '../auth/rbac.guard';

@ApiTags('updates')
@Controller('updates')
@UseGuards(RbacGuard)
export class UpdatesController {
  constructor() {}

  @Get('regulation/:regulation_id')
  @RequirePermission('update', 'read')
  @ApiOperation({
    summary: 'Get updates for a regulation',
    description: 'Retrieve all updates and changes detected for a specific regulation',
  })
  @ApiParam({
    name: 'regulation_id',
    description: 'ID of the regulation',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Updates retrieved successfully',
    schema: {
      type: 'object',
      properties: {
        regulation_id: { type: 'string' },
        updates: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              id: { type: 'string' },
              update_type: { type: 'string', enum: ['amendment', 'clarification', 'new_regulation', 'repeal', 'update'] },
              title: { type: 'string' },
              description: { type: 'string' },
              detected_at: { type: 'string', format: 'date-time' },
              source_name: { type: 'string' },
              jurisdiction: { type: 'string' },
              urgency: { type: 'string', enum: ['high', 'medium', 'low'] }
            }
          }
        },
        total_updates: { type: 'number' },
        last_checked: { type: 'string', format: 'date-time' }
      }
    },
  })
  async getRegulationUpdates(@Param('regulation_id') regulationId: string) {
    // Mock response - would query actual updates from database
    return {
      regulation_id: regulationId,
      updates: [
        {
          id: 'update_1',
          update_type: 'amendment',
          title: 'Amendment to Article 5',
          description: 'Clarified data processing requirements and added new transparency obligations.',
          detected_at: '2024-01-15T10:30:00Z',
          source_name: 'EU Official Journal',
          jurisdiction: 'EU',
          urgency: 'high'
        },
        {
          id: 'update_2',
          update_type: 'clarification',
          title: 'Implementation Guidelines',
          description: 'Published detailed implementation guidelines for high-risk AI systems.',
          detected_at: '2024-01-10T14:20:00Z',
          source_name: 'European Commission',
          jurisdiction: 'EU',
          urgency: 'medium'
        }
      ],
      total_updates: 2,
      last_checked: new Date().toISOString()
    };
  }

  @Get('feed')
  @RequirePermission('update', 'read')
  @ApiOperation({
    summary: 'Get updates feed',
    description: 'Retrieve a feed of recent regulation updates across all monitored sources',
  })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  @ApiQuery({ name: 'jurisdiction', required: false })
  @ApiQuery({ name: 'update_type', required: false, enum: ['amendment', 'clarification', 'new_regulation', 'repeal', 'update'] })
  @ApiQuery({ name: 'urgency', required: false, enum: ['high', 'medium', 'low'] })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Updates feed retrieved successfully',
  })
  async getUpdatesFeed(
    @Query('limit') limit: number = 50,
    @Query('offset') offset: number = 0,
    @Query('jurisdiction') jurisdiction?: string,
    @Query('update_type') updateType?: string,
    @Query('urgency') urgency?: string
  ) {
    // Mock updates feed
    return {
      updates: [
        {
          id: 'update_1',
          update_type: 'amendment',
          title: 'EU AI Act Amendment',
          description: 'New requirements for foundation models added to EU AI Act.',
          detected_at: '2024-01-20T09:15:00Z',
          source_name: 'EU Official Journal',
          jurisdiction: 'EU',
          urgency: 'high',
          impact_assessment: {
            affected_stakeholders: 500,
            compliance_deadline: '2024-12-31',
            estimated_cost: 'high'
          }
        },
        {
          id: 'update_2',
          update_type: 'new_regulation',
          title: 'US Algorithmic Accountability Act',
          description: 'New federal law requiring algorithmic impact assessments.',
          detected_at: '2024-01-18T16:45:00Z',
          source_name: 'US Congress',
          jurisdiction: 'US',
          urgency: 'high',
          impact_assessment: {
            affected_stakeholders: 1000,
            compliance_deadline: '2025-01-01',
            estimated_cost: 'very_high'
          }
        },
        {
          id: 'update_3',
          update_type: 'clarification',
          title: 'GDPR Implementation Guidelines Update',
          description: 'Updated guidance on AI and automated decision making.',
          detected_at: '2024-01-16T11:30:00Z',
          source_name: 'EDPB',
          jurisdiction: 'EU',
          urgency: 'medium',
          impact_assessment: {
            affected_stakeholders: 200,
            compliance_deadline: '2024-06-30',
            estimated_cost: 'medium'
          }
        }
      ],
      total_count: 156,
      filtered_count: 3,
      filters_applied: {
        jurisdiction,
        update_type,
        urgency
      },
      last_updated: new Date().toISOString()
    };
  }

  @Post('check')
  @RequirePermission('update', 'write')
  @ApiOperation({
    summary: 'Trigger update check',
    description: 'Manually trigger a check for regulation updates across all sources',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Update check initiated successfully',
  })
  async triggerUpdateCheck() {
    // This would trigger the update worker to check all sources
    return {
      success: true,
      message: 'Update check initiated',
      check_id: `check_${Date.now()}`,
      estimated_completion: '10 minutes'
    };
  }

  @Get('sources')
  @RequirePermission('update', 'read')
  @ApiOperation({
    summary: 'Get monitored sources',
    description: 'Retrieve list of all sources being monitored for updates',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Sources retrieved successfully',
    schema: {
      type: 'object',
      properties: {
        sources: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              name: { type: 'string' },
              type: { type: 'string', enum: ['webpage', 'rss', 'api'] },
              jurisdiction: { type: 'string' },
              url: { type: 'string' },
              last_checked: { type: 'string', format: 'date-time' },
              status: { type: 'string', enum: ['active', 'inactive', 'error'] }
            }
          }
        },
        total_sources: { type: 'number' },
        active_sources: { type: 'number' }
      }
    },
  })
  async getMonitoredSources() {
    // Mock sources list
    return {
      sources: [
        {
          name: 'EU AI Act',
          type: 'webpage',
          jurisdiction: 'EU',
          url: 'https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689',
          last_checked: '2024-01-20T08:00:00Z',
          status: 'active'
        },
        {
          name: 'US AI Regulations',
          type: 'rss',
          jurisdiction: 'US',
          url: 'https://www.congress.gov/rss/most-viewed',
          last_checked: '2024-01-20T07:30:00Z',
          status: 'active'
        },
        {
          name: 'EDPB Guidelines',
          type: 'rss',
          jurisdiction: 'EU',
          url: 'https://edpb.europa.eu/news/news_en.rss',
          last_checked: '2024-01-20T06:45:00Z',
          status: 'active'
        }
      ],
      total_sources: 3,
      active_sources: 3
    };
  }

  @Post('sources')
  @RequirePermission('update', 'write')
  @ApiOperation({
    summary: 'Add new source to monitor',
    description: 'Add a new regulation source to monitor for updates',
  })
  @ApiResponse({
    status: HttpStatus.CREATED,
    description: 'Source added successfully',
  })
  async addSource() {
    // This would add a new source to monitor
    return {
      success: true,
      message: 'Source added for monitoring',
      source_id: `source_${Date.now()}`
    };
  }

  @Get('statistics')
  @RequirePermission('update', 'read')
  @ApiOperation({
    summary: 'Get update statistics',
    description: 'Retrieve statistics about detected updates and monitoring activity',
  })
  @ApiQuery({ name: 'timeframe', required: false, enum: ['day', 'week', 'month', 'year'] })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Statistics retrieved successfully',
  })
  async getUpdateStatistics(@Query('timeframe') timeframe: string = 'month') {
    // Mock statistics
    return {
      timeframe,
      total_updates_detected: 156,
      updates_by_type: {
        amendment: 45,
        clarification: 38,
        new_regulation: 23,
        repeal: 8,
        update: 42
      },
      updates_by_jurisdiction: {
        EU: 89,
        US: 34,
        UK: 18,
        CA: 15
      },
      updates_by_urgency: {
        high: 28,
        medium: 67,
        low: 61
      },
      sources_performance: {
        eu_official_journal: { updates_found: 45, last_success: '2024-01-20T08:00:00Z' },
        us_congress: { updates_found: 34, last_success: '2024-01-20T07:30:00Z' },
        edpb: { updates_found: 23, last_success: '2024-01-20T06:45:00Z' }
      },
      average_detection_time: '4.2 hours',
      false_positive_rate: 0.05
    };
  }

  @Get('alerts')
  @RequirePermission('update', 'read')
  @ApiOperation({
    summary: 'Get active alerts',
    description: 'Retrieve active alerts for important regulation updates',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Alerts retrieved successfully',
  })
  async getActiveAlerts() {
    // Mock alerts
    return {
      alerts: [
        {
          id: 'alert_1',
          type: 'high_urgency',
          title: 'Critical EU AI Act Amendment',
          description: 'Breaking changes to conformity assessment procedures',
          created_at: '2024-01-20T09:00:00Z',
          expires_at: '2024-02-20T09:00:00Z',
          affected_stakeholders: ['business', 'government'],
          action_required: true
        },
        {
          id: 'alert_2',
          type: 'compliance_deadline',
          title: 'GDPR Implementation Deadline Approaching',
          description: '30 days remaining to implement new AI provisions',
          created_at: '2024-01-19T10:00:00Z',
          expires_at: '2024-02-19T10:00:00Z',
          affected_stakeholders: ['business', 'developer'],
          action_required: true
        }
      ],
      total_alerts: 2,
      critical_alerts: 1
    };
  }
}
