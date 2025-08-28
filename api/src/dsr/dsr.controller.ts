import {
  Controller,
  Post,
  Get,
  Body,
  Param,
  Query,
  UseGuards,
  HttpStatus,
  HttpException,
} from '@nestjs/common';
import {
  ApiTags,
  ApiOperation,
  ApiResponse,
  ApiBody,
  ApiParam,
  ApiQuery,
} from '@nestjs/swagger';
import { DSRService, DSRRequest, DSROperationResult } from './dsr.service';
import { RbacGuard, RequirePermission } from '../auth/rbac.guard';

@ApiTags('dsr')
@Controller('dsr')
@UseGuards(RbacGuard)
export class DSRController {
  constructor(private readonly dsrService: DSRService) {}

  @Post('request')
  @RequirePermission('user', 'write')
  @ApiOperation({
    summary: 'Submit a Data Subject Rights request',
    description: 'Process GDPR and privacy regulation data subject rights requests',
  })
  @ApiBody({
    type: Object,
    schema: {
      type: 'object',
      properties: {
        requestType: {
          type: 'string',
          enum: ['access', 'rectification', 'erasure', 'portability', 'restriction'],
          description: 'Type of DSR request',
        },
        dataCategories: {
          type: 'array',
          items: { type: 'string' },
          description: 'Specific data categories to include (optional)',
        },
        reason: {
          type: 'string',
          description: 'Reason for the request (optional)',
        },
        retentionPeriodDays: {
          type: 'number',
          description: 'Retention period in days for erasure requests (optional)',
        },
      },
      required: ['requestType'],
    },
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'DSR request processed successfully',
    schema: {
      type: 'object',
      properties: {
        success: { type: 'boolean' },
        message: { type: 'string' },
        data: { type: 'object' },
        requestId: { type: 'string' },
      },
    },
  })
  @ApiResponse({
    status: HttpStatus.BAD_REQUEST,
    description: 'Invalid request data',
  })
  @ApiResponse({
    status: HttpStatus.UNAUTHORIZED,
    description: 'Authentication required',
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Insufficient permissions',
  })
  async submitDSRRequest(
    @Body() dsrRequest: Omit<DSRRequest, 'userId'>,
    // In a real implementation, user ID would come from authenticated context
  ): Promise<DSROperationResult> {
    try {
      // Mock user ID - in real implementation this would come from JWT token
      const userId = 'user-123';

      const request: DSRRequest = {
        ...dsrRequest,
        userId,
      };

      return await this.dsrService.processDSRRequest(request);
    } catch (error) {
      throw new HttpException(
        `Failed to process DSR request: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  @Get('status/:requestId')
  @RequirePermission('user', 'read')
  @ApiOperation({
    summary: 'Check DSR request status',
    description: 'Get the status of a previously submitted DSR request',
  })
  @ApiParam({
    name: 'requestId',
    description: 'DSR request ID',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Request status retrieved successfully',
    schema: {
      type: 'object',
      properties: {
        requestId: { type: 'string' },
        status: { type: 'string', enum: ['pending', 'processing', 'completed', 'failed'] },
        submittedAt: { type: 'string', format: 'date-time' },
        completedAt: { type: 'string', format: 'date-time' },
        result: { type: 'object' },
      },
    },
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'Request not found',
  })
  async getDSRStatus(@Param('requestId') requestId: string) {
    // Mock status response - in real implementation this would query a database
    return {
      requestId,
      status: 'completed',
      submittedAt: '2024-01-15T10:00:00Z',
      completedAt: '2024-01-15T10:30:00Z',
      result: {
        success: true,
        message: 'Request completed successfully',
        data_summary: {
          records_processed: 25,
          data_categories: ['personal_info', 'usage_data', 'audit_logs'],
        },
      },
    };
  }

  @Get('download/:token')
  @ApiOperation({
    summary: 'Download DSR data export',
    description: 'Download the data export generated for a portability request',
  })
  @ApiParam({
    name: 'token',
    description: 'Secure download token',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Data export file',
    content: {
      'application/json': {
        schema: {
          type: 'object',
          description: 'JSON export of user data',
        },
      },
    },
  })
  @ApiResponse({
    status: HttpStatus.UNAUTHORIZED,
    description: 'Invalid or expired token',
  })
  async downloadDSRData(@Param('token') token: string) {
    // Mock download response - in real implementation this would validate token and return data
    return {
      user_id: 'user-123',
      export_date: new Date().toISOString(),
      data_portability_format: 'GDPR Article 20 compliant',
      personal_data: {
        name: 'John Doe',
        email: 'john.doe@example.com',
        created_at: '2024-01-01T00:00:00Z',
      },
      usage_data: {
        total_regulations_viewed: 25,
        total_qa_questions: 15,
        total_exports: 3,
      },
      disclaimer: 'This data export is provided under GDPR Article 20 (Right to Data Portability).',
    };
  }

  @Post('retention/apply')
  @RequirePermission('admin', 'write')
  @ApiOperation({
    summary: 'Apply data retention policy',
    description: 'Apply retention policies to clean up old data (Admin only)',
  })
  @ApiBody({
    type: Object,
    schema: {
      type: 'object',
      properties: {
        dataType: {
          type: 'string',
          description: 'Type of data to apply retention to',
        },
        retentionDays: {
          type: 'number',
          description: 'Number of days to retain data',
        },
      },
      required: ['dataType', 'retentionDays'],
    },
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Retention policy applied successfully',
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Admin permissions required',
  })
  async applyRetentionPolicy(
    @Body() body: { dataType: string; retentionDays: number },
  ) {
    try {
      await this.dsrService.applyRetentionPolicy(body.dataType, body.retentionDays);
      return {
        success: true,
        message: `Retention policy applied to ${body.dataType} for ${body.retentionDays} days`,
      };
    } catch (error) {
      throw new HttpException(
        `Failed to apply retention policy: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  @Get('retention/status')
  @RequirePermission('admin', 'read')
  @ApiOperation({
    summary: 'Get retention policy status',
    description: 'Get current retention policies and cleanup status (Admin only)',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Retention status retrieved successfully',
    schema: {
      type: 'object',
      properties: {
        policies: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              data_type: { type: 'string' },
              retention_days: { type: 'number' },
            },
          },
        },
        last_cleanup: { type: 'string', format: 'date-time' },
      },
    },
  })
  async getRetentionStatus() {
    try {
      return await this.dsrService.getRetentionStatus();
    } catch (error) {
      throw new HttpException(
        `Failed to get retention status: ${error.message}`,
        HttpStatus.INTERNAL_SERVER_ERROR,
      );
    }
  }

  @Get('gdpr-info')
  @ApiOperation({
    summary: 'Get GDPR compliance information',
    description: 'Information about data processing and user rights under GDPR',
  })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'GDPR information retrieved successfully',
    schema: {
      type: 'object',
      properties: {
        data_controller: {
          type: 'object',
          properties: {
            name: { type: 'string' },
            contact: { type: 'string' },
            dpo: { type: 'string' },
          },
        },
        data_processing: {
          type: 'object',
          properties: {
            purpose: { type: 'string' },
            legal_basis: { type: 'string' },
            data_categories: { type: 'array', items: { type: 'string' } },
            retention_periods: { type: 'object' },
          },
        },
        user_rights: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              right: { type: 'string' },
              description: { type: 'string' },
              gdpr_article: { type: 'string' },
            },
          },
        },
      },
    },
  })
  async getGDPRInfo() {
    return {
      data_controller: {
        name: 'AI Policy Analyzer Inc.',
        contact: 'privacy@ai-policy-analyzer.com',
        dpo: 'dpo@ai-policy-analyzer.com',
      },
      data_processing: {
        purpose: 'AI policy analysis and compliance assistance',
        legal_basis: 'Legitimate interest (Article 6(1)(f) GDPR)',
        data_categories: [
          'Personal identification information',
          'Professional information',
          'Usage data and analytics',
          'Search queries and interactions',
          'Audit logs and security events',
        ],
        retention_periods: {
          personal_data: 'Account active + 3 years',
          usage_data: '2 years',
          audit_logs: '7 years',
          search_history: '1 year',
        },
      },
      user_rights: [
        {
          right: 'Right to Access',
          description: 'Request access to all your personal data',
          gdpr_article: 'Article 15',
        },
        {
          right: 'Right to Rectification',
          description: 'Request correction of inaccurate personal data',
          gdpr_article: 'Article 16',
        },
        {
          right: 'Right to Erasure',
          description: 'Request deletion of your personal data',
          gdpr_article: 'Article 17',
        },
        {
          right: 'Right to Data Portability',
          description: 'Request your data in a portable format',
          gdpr_article: 'Article 20',
        },
        {
          right: 'Right to Restriction',
          description: 'Request limitation of data processing',
          gdpr_article: 'Article 18',
        },
      ],
    };
  }
}
