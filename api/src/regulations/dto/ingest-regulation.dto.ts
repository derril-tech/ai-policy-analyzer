import { IsString, IsOptional, IsUrl, IsEnum, IsUUID, IsObject } from 'class-validator';
import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import { RegulationStatus } from '../entities/regulation.entity';

export class IngestRegulationDto {
  @ApiProperty()
  @IsUUID()
  workspace_id: string;

  @ApiProperty()
  @IsString()
  title: string;

  @ApiProperty()
  @IsString()
  jurisdiction: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsString()
  body?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsEnum(RegulationStatus)
  status?: RegulationStatus;

  @ApiPropertyOptional()
  @IsOptional()
  @IsUrl()
  source_url?: string;

  @ApiPropertyOptional()
  @IsOptional()
  @IsObject()
  metadata?: Record<string, any>;
}
