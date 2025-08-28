import { IsString, IsOptional, IsArray, IsEnum, IsUUID, IsObject } from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export enum ExportFormat {
  PDF = 'pdf',
  DOCX = 'docx',
  CSV = 'csv',
  JSON = 'json'
}

export enum ExportType {
  COMPLIANCE = 'compliance',
  COMPARISON = 'comparison',
  BUNDLE = 'bundle'
}

export class ExportReportDto {
  @ApiProperty()
  @IsUUID()
  workspace_id: string;

  @ApiProperty({ enum: ExportType })
  @IsEnum(ExportType)
  type: ExportType;

  @ApiProperty({ enum: ExportFormat })
  @IsEnum(ExportFormat)
  format: ExportFormat;

  @ApiPropertyOptional()
  @IsOptional()
  @IsArray()
  @IsUUID('4', { each: true })
  regulation_ids?: string[];

  @ApiPropertyOptional()
  @IsOptional()
  @IsArray()
  @IsUUID('4', { each: true })
  comparison_ids?: string[];

  @ApiPropertyOptional()
  @IsOptional()
  @IsObject()
  options?: Record<string, any>;
}

export class ExportBundleDto {
  @ApiProperty()
  @IsUUID()
  workspace_id: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsArray()
  @IsUUID('4', { each: true })
  regulation_ids?: string[];

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  filename?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsObject()
  metadata?: Record<string, any>;
}

export class ExportResponseDto {
  @ApiProperty()
  request_id: string;

  @ApiProperty()
  status: string;

  @ApiPropertyOptional()
  download_url?: string;

  @ApiPropertyOptional()
  filename?: string;

  @ApiPropertyOptional()
  expires_at?: Date;
}

export class ExportStatusDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  workspace_id: string;

  @ApiProperty()
  type: string;

  @ApiProperty()
  format: string;

  @ApiProperty()
  status: string;

  @ApiPropertyOptional()
  download_url?: string;

  @ApiPropertyOptional()
  filename?: string;

  @ApiPropertyOptional()
  size_bytes?: number;

  @ApiProperty()
  created_at: Date;

  @ApiPropertyOptional()
  completed_at?: Date;
}
