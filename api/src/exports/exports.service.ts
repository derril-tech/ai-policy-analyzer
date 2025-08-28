import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ExportReportDto, ExportBundleDto, ExportResponseDto, ExportStatusDto } from './dto/export-request.dto';
import { v4 as uuidv4 } from 'uuid';

@Injectable()
export class ExportsService {
  constructor(
    // Add repository if we create an Export entity
    // @InjectRepository(Export)
    // private exportRepository: Repository<Export>,
  ) {}

  async exportReport(dto: ExportReportDto): Promise<ExportResponseDto> {
    const requestId = uuidv4();

    // Validate workspace access (would implement proper authorization)
    await this.validateWorkspaceAccess(dto.workspace_id);

    // Validate regulation/comparison IDs if provided
    if (dto.regulation_ids) {
      await this.validateRegulationIds(dto.workspace_id, dto.regulation_ids);
    }

    if (dto.comparison_ids) {
      await this.validateComparisonIds(dto.workspace_id, dto.comparison_ids);
    }

    // Prepare export request data
    const exportData = {
      request_id: requestId,
      workspace_id: dto.workspace_id,
      type: dto.type,
      format: dto.format,
      regulation_ids: dto.regulation_ids || [],
      comparison_ids: dto.comparison_ids || [],
      options: dto.options || {},
      timestamp: new Date().toISOString()
    };

    // Publish to report worker via NATS (would implement message broker integration)
    await this.publishToReportWorker('report.generate', exportData);

    return {
      request_id: requestId,
      status: 'processing',
      expires_at: new Date(Date.now() + 24 * 60 * 60 * 1000) // 24 hours
    };
  }

  async exportBundle(dto: ExportBundleDto): Promise<ExportResponseDto> {
    const requestId = uuidv4();

    // Validate workspace access
    await this.validateWorkspaceAccess(dto.workspace_id);

    // If no regulation IDs specified, export all regulations in workspace
    let regulationIds = dto.regulation_ids;
    if (!regulationIds) {
      regulationIds = await this.getWorkspaceRegulationIds(dto.workspace_id);
    } else {
      await this.validateRegulationIds(dto.workspace_id, regulationIds);
    }

    // Prepare bundle export data
    const exportData = {
      request_id: requestId,
      workspace_id: dto.workspace_id,
      type: 'bundle',
      format: 'json',
      regulation_ids: regulationIds,
      filename: dto.filename || `bundle_${dto.workspace_id}_${Date.now()}.json`,
      metadata: dto.metadata || {},
      timestamp: new Date().toISOString()
    };

    // Publish to report worker
    await this.publishToReportWorker('report.generate', exportData);

    return {
      request_id: requestId,
      status: 'processing',
      expires_at: new Date(Date.now() + 24 * 60 * 60 * 1000)
    };
  }

  async getExportStatus(requestId: string): Promise<ExportStatusDto> {
    // This would query a database table or cache for export status
    // For now, return a mock response
    const mockStatus: ExportStatusDto = {
      id: requestId,
      workspace_id: 'mock-workspace',
      type: 'compliance',
      format: 'pdf',
      status: 'completed',
      download_url: `https://example.com/downloads/${requestId}/report.pdf`,
      filename: 'compliance_report.pdf',
      size_bytes: 1024000,
      created_at: new Date(),
      completed_at: new Date()
    };

    return mockStatus;
  }

  async getWorkspaceExports(workspaceId: string): Promise<ExportStatusDto[]> {
    // This would query the database for all exports in a workspace
    // For now, return mock data
    return [
      {
        id: 'export-1',
        workspace_id: workspaceId,
        type: 'compliance',
        format: 'pdf',
        status: 'completed',
        download_url: 'https://example.com/downloads/export-1/report.pdf',
        filename: 'compliance_report.pdf',
        size_bytes: 2048000,
        created_at: new Date(Date.now() - 86400000), // 1 day ago
        completed_at: new Date(Date.now() - 86400000)
      },
      {
        id: 'export-2',
        workspace_id: workspaceId,
        type: 'bundle',
        format: 'json',
        status: 'completed',
        download_url: 'https://example.com/downloads/export-2/bundle.json',
        filename: 'regulations_bundle.json',
        size_bytes: 5120000,
        created_at: new Date(Date.now() - 172800000), // 2 days ago
        completed_at: new Date(Date.now() - 172800000)
      }
    ];
  }

  async deleteExport(workspaceId: string, exportId: string): Promise<void> {
    // Validate workspace access
    await this.validateWorkspaceAccess(workspaceId);

    // This would delete the export from database and S3
    // For now, just log the operation
    console.log(`Deleting export ${exportId} from workspace ${workspaceId}`);

    // Would implement actual deletion logic here
  }

  private async validateWorkspaceAccess(workspaceId: string): Promise<void> {
    // This would check if the current user has access to the workspace
    // Would integrate with authorization system
    console.log(`Validating access to workspace ${workspaceId}`);

    // Mock validation - in real implementation would check user permissions
    if (!workspaceId) {
      throw new NotFoundException('Workspace not found');
    }
  }

  private async validateRegulationIds(workspaceId: string, regulationIds: string[]): Promise<void> {
    // This would check if all regulation IDs exist and belong to the workspace
    console.log(`Validating regulation IDs for workspace ${workspaceId}:`, regulationIds);

    // Mock validation
    for (const regId of regulationIds) {
      if (!regId) {
        throw new NotFoundException(`Regulation ${regId} not found`);
      }
    }
  }

  private async validateComparisonIds(workspaceId: string, comparisonIds: string[]): Promise<void> {
    // This would check if all comparison IDs exist and belong to the workspace
    console.log(`Validating comparison IDs for workspace ${workspaceId}:`, comparisonIds);

    // Mock validation
    for (const compId of comparisonIds) {
      if (!compId) {
        throw new NotFoundException(`Comparison ${compId} not found`);
      }
    }
  }

  private async getWorkspaceRegulationIds(workspaceId: string): Promise<string[]> {
    // This would query all regulation IDs for a workspace
    console.log(`Getting regulation IDs for workspace ${workspaceId}`);

    // Mock response - would query database in real implementation
    return ['reg-1', 'reg-2', 'reg-3'];
  }

  private async publishToReportWorker(subject: string, data: any): Promise<void> {
    // This would publish the export request to the report worker via NATS
    console.log(`Publishing to ${subject}:`, data);

    // Mock implementation - would integrate with actual message broker
    // const nc = await connect({ servers: process.env.NATS_URL });
    // await nc.publish(subject, JSON.stringify(data));
    // await nc.close();
  }

  // Utility method for cleanup (called by scheduled job)
  async cleanupExpiredExports(): Promise<number> {
    // This would clean up expired exports from database and S3
    console.log('Cleaning up expired exports');

    // Mock implementation
    return 5; // Number of exports cleaned up
  }
}
