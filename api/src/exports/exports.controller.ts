import { Controller, Post, Get, Delete, Body, Param, Query, HttpStatus } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiQuery } from '@nestjs/swagger';
import { ExportsService } from './exports.service';
import { ExportReportDto, ExportBundleDto, ExportResponseDto, ExportStatusDto } from './dto/export-request.dto';

@ApiTags('exports')
@Controller('exports')
export class ExportsController {
  constructor(private readonly exportsService: ExportsService) {}

  @Post('report')
  @ApiOperation({ summary: 'Generate a compliance or comparison report' })
  @ApiResponse({
    status: HttpStatus.ACCEPTED,
    description: 'Report generation started successfully',
    type: ExportResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.BAD_REQUEST,
    description: 'Invalid request data',
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Access denied to workspace',
  })
  async exportReport(@Body() dto: ExportReportDto): Promise<ExportResponseDto> {
    return this.exportsService.exportReport(dto);
  }

  @Post('bundle')
  @ApiOperation({ summary: 'Export regulations as JSON bundle' })
  @ApiResponse({
    status: HttpStatus.ACCEPTED,
    description: 'Bundle export started successfully',
    type: ExportResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.BAD_REQUEST,
    description: 'Invalid request data',
  })
  async exportBundle(@Body() dto: ExportBundleDto): Promise<ExportResponseDto> {
    return this.exportsService.exportBundle(dto);
  }

  @Get('status/:requestId')
  @ApiOperation({ summary: 'Get export status and download URL' })
  @ApiParam({ name: 'requestId', description: 'Export request ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Export status retrieved successfully',
    type: ExportStatusDto,
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'Export request not found',
  })
  async getExportStatus(@Param('requestId') requestId: string): Promise<ExportStatusDto> {
    return this.exportsService.getExportStatus(requestId);
  }

  @Get('workspace/:workspaceId')
  @ApiOperation({ summary: 'Get all exports for a workspace' })
  @ApiParam({ name: 'workspaceId', description: 'Workspace ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Exports retrieved successfully',
    type: [ExportStatusDto],
  })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  async getWorkspaceExports(
    @Param('workspaceId') workspaceId: string,
    @Query('limit') limit?: number,
    @Query('offset') offset?: number,
  ): Promise<ExportStatusDto[]> {
    const exports = await this.exportsService.getWorkspaceExports(workspaceId);

    // Apply pagination (simple implementation)
    const startIndex = offset || 0;
    const endIndex = startIndex + (limit || 50);

    return exports.slice(startIndex, endIndex);
  }

  @Delete('workspace/:workspaceId/export/:exportId')
  @ApiOperation({ summary: 'Delete an export' })
  @ApiParam({ name: 'workspaceId', description: 'Workspace ID' })
  @ApiParam({ name: 'exportId', description: 'Export ID' })
  @ApiResponse({
    status: HttpStatus.NO_CONTENT,
    description: 'Export deleted successfully',
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'Export not found',
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Access denied to workspace',
  })
  async deleteExport(
    @Param('workspaceId') workspaceId: string,
    @Param('exportId') exportId: string,
  ): Promise<void> {
    await this.exportsService.deleteExport(workspaceId, exportId);
  }

  @Post('cleanup')
  @ApiOperation({ summary: 'Clean up expired exports (admin only)' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Cleanup completed',
    schema: {
      type: 'object',
      properties: {
        cleaned_count: { type: 'number' },
        message: { type: 'string' }
      }
    }
  })
  async cleanupExpiredExports(): Promise<{ cleaned_count: number; message: string }> {
    const cleanedCount = await this.exportsService.cleanupExpiredExports();
    return {
      cleaned_count: cleanedCount,
      message: `Cleaned up ${cleanedCount} expired exports`
    };
  }
}
