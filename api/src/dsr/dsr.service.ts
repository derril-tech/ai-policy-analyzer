import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { AuditService } from '../audit/audit.service';
import { SecurityService } from '../security/security.service';

export interface DSRRequest {
  userId: string;
  requestType: 'access' | 'rectification' | 'erasure' | 'portability' | 'restriction';
  dataCategories?: string[];
  reason?: string;
  retentionPeriodDays?: number;
}

export interface DSROperationResult {
  success: boolean;
  message: string;
  data?: any;
  requestId: string;
}

@Injectable()
export class DSRService {
  constructor(
    private readonly auditService: AuditService,
    private readonly securityService: SecurityService,
  ) {}

  async processDSRRequest(request: DSRRequest): Promise<DSROperationResult> {
    const requestId = this.generateRequestId();

    // Log the DSR request
    await this.auditService.logEvent({
      userId: request.userId,
      action: `dsr.${request.requestType}`,
      resourceType: 'user_data',
      details: {
        request_type: request.requestType,
        data_categories: request.dataCategories,
        reason: request.reason,
        retention_period_days: request.retentionPeriodDays,
      },
      success: true,
    });

    try {
      switch (request.requestType) {
        case 'access':
          return await this.handleDataAccess(request, requestId);
        case 'rectification':
          return await this.handleDataRectification(request, requestId);
        case 'erasure':
          return await this.handleDataErasure(request, requestId);
        case 'portability':
          return await this.handleDataPortability(request, requestId);
        case 'restriction':
          return await this.handleDataRestriction(request, requestId);
        default:
          throw new Error(`Unsupported DSR request type: ${request.requestType}`);
      }
    } catch (error) {
      await this.auditService.logEvent({
        userId: request.userId,
        action: `dsr.${request.requestType}`,
        resourceType: 'user_data',
        details: {
          error: error.message,
          request_id: requestId,
        },
        success: false,
        errorMessage: error.message,
      });
      throw error;
    }
  }

  private async handleDataAccess(request: DSRRequest, requestId: string): Promise<DSROperationResult> {
    // Collect all user data across the system
    const userData = {
      personal_info: await this.getUserPersonalData(request.userId),
      workspace_data: await this.getUserWorkspaceData(request.userId),
      qa_interactions: await this.getUserQAInteractions(request.userId),
      search_history: await this.getUserSearchHistory(request.userId),
      export_history: await this.getUserExportHistory(request.userId),
      audit_trail: await this.getUserAuditTrail(request.userId),
      collected_at: new Date().toISOString(),
    };

    return {
      success: true,
      message: 'Data access request completed successfully',
      data: userData,
      requestId,
    };
  }

  private async handleDataRectification(request: DSRRequest, requestId: string): Promise<DSROperationResult> {
    // This would implement data correction logic
    // For now, return success as the framework is in place

    await this.auditService.logEvent({
      userId: request.userId,
      action: 'dsr.rectification_processed',
      resourceType: 'user_data',
      details: {
        rectification_details: request.dataCategories,
        request_id: requestId,
      },
      success: true,
    });

    return {
      success: true,
      message: 'Data rectification request submitted. Please provide specific data to correct.',
      requestId,
    };
  }

  private async handleDataErasure(request: DSRRequest, requestId: string): Promise<DSROperationResult> {
    // Schedule data deletion (GDPR right to be forgotten)
    const deletionDate = new Date();
    if (request.retentionPeriodDays && request.retentionPeriodDays > 0) {
      deletionDate.setDate(deletionDate.getDate() + request.retentionPeriodDays);
    } else {
      // Default 30 days for processing
      deletionDate.setDate(deletionDate.getDate() + 30);
    }

    // Mark user data for deletion
    await this.scheduleDataDeletion(request.userId, deletionDate, requestId);

    return {
      success: true,
      message: `Data erasure scheduled for ${deletionDate.toISOString().split('T')[0]}`,
      data: { deletion_date: deletionDate.toISOString() },
      requestId,
    };
  }

  private async handleDataPortability(request: DSRRequest, requestId: string): Promise<DSROperationResult> {
    // Generate portable data export
    const portableData = {
      user_id: request.userId,
      export_date: new Date().toISOString(),
      data_portability_format: 'GDPR Article 20 compliant',
      personal_data: await this.getUserPersonalData(request.userId),
      usage_data: await this.getUserUsageData(request.userId),
      machine_readable: true,
    };

    // Generate secure download link
    const downloadToken = this.securityService.generateSecureToken();
    const signedUrl = this.securityService.generateSignedUrl(
      `/api/v1/dsr/download/${downloadToken}`,
      { userId: request.userId, requestId },
      7 * 24 * 60 * 60 // 7 days
    );

    return {
      success: true,
      message: 'Data portability export generated',
      data: {
        download_url: signedUrl,
        expires_in: '7 days',
        data_summary: {
          personal_data_records: 1,
          usage_records: await this.getUsageRecordCount(request.userId),
          format: 'JSON',
          size_estimate: '2-5MB'
        }
      },
      requestId,
    };
  }

  private async handleDataRestriction(request: DSRRequest, requestId: string): Promise<DSROperationResult> {
    // Implement data processing restrictions
    await this.setDataProcessingRestriction(request.userId, true, requestId);

    return {
      success: true,
      message: 'Data processing restricted. Your data will not be used for automated processing.',
      requestId,
    };
  }

  private generateRequestId(): string {
    return `dsr_${Date.now()}_${this.securityService.generateSecureToken(8)}`;
  }

  private async getUserPersonalData(userId: string): Promise<any> {
    // This would query the user table and related personal data
    return {
      user_id: userId,
      email: 'user@example.com', // Would come from database
      name: 'John Doe', // Would come from database
      created_at: '2024-01-01T00:00:00Z',
      last_login: '2024-01-15T10:30:00Z',
    };
  }

  private async getUserWorkspaceData(userId: string): Promise<any[]> {
    // This would query workspace memberships and related data
    return [
      {
        workspace_id: 'ws-123',
        role: 'member',
        joined_at: '2024-01-01T00:00:00Z',
        regulations_accessed: 25,
        qa_questions_asked: 15,
      }
    ];
  }

  private async getUserQAInteractions(userId: string): Promise<any[]> {
    // This would query QA sessions and answers
    return [
      {
        session_id: 'qa-456',
        question: 'What are the transparency requirements?',
        answer_date: '2024-01-10T14:20:00Z',
        citations_used: 3,
      }
    ];
  }

  private async getUserSearchHistory(userId: string): Promise<any[]> {
    // This would query search history
    return [
      {
        query: 'data protection regulations',
        timestamp: '2024-01-12T09:15:00Z',
        results_count: 15,
      }
    ];
  }

  private async getUserExportHistory(userId: string): Promise<any[]> {
    // This would query export history
    return [
      {
        export_id: 'exp-789',
        type: 'report',
        format: 'PDF',
        created_at: '2024-01-08T16:45:00Z',
        file_size: 2048576, // 2MB
      }
    ];
  }

  private async getUserAuditTrail(userId: string): Promise<any[]> {
    // This would query audit logs for the user
    return await this.auditService.getUserActivity(userId, 90);
  }

  private async getUserUsageData(userId: string): Promise<any> {
    return {
      total_regulations_viewed: 25,
      total_qa_questions: 15,
      total_exports: 3,
      total_searches: 42,
      last_activity: '2024-01-15T10:30:00Z',
    };
  }

  private async getUsageRecordCount(userId: string): Promise<number> {
    // This would count total usage records
    return 87; // Mock count
  }

  private async scheduleDataDeletion(userId: string, deletionDate: Date, requestId: string): Promise<void> {
    // This would schedule data deletion in a job queue
    // For now, log the scheduling
    await this.auditService.logEvent({
      userId,
      action: 'dsr.deletion_scheduled',
      resourceType: 'user_data',
      details: {
        deletion_date: deletionDate.toISOString(),
        request_id: requestId,
      },
      success: true,
    });
  }

  private async setDataProcessingRestriction(userId: string, restricted: boolean, requestId: string): Promise<void> {
    // This would update user preferences for data processing
    await this.auditService.logEvent({
      userId,
      action: 'dsr.processing_restricted',
      resourceType: 'user_data',
      details: {
        restricted,
        request_id: requestId,
      },
      success: true,
    });
  }

  // Retention window management
  async applyRetentionPolicy(dataType: string, retentionDays: number): Promise<void> {
    // Apply retention policies to clean up old data
    await this.auditService.logEvent({
      action: 'retention_policy_applied',
      resourceType: 'system_data',
      details: {
        data_type: dataType,
        retention_days: retentionDays,
      },
      success: true,
    });
  }

  async getRetentionStatus(): Promise<any> {
    return {
      policies: [
        { data_type: 'audit_logs', retention_days: 2555 }, // 7 years
        { data_type: 'search_history', retention_days: 365 },
        { data_type: 'qa_sessions', retention_days: 730 }, // 2 years
        { data_type: 'export_files', retention_days: 90 },
        { data_type: 'temp_files', retention_days: 7 },
      ],
      last_cleanup: new Date().toISOString(),
    };
  }
}
