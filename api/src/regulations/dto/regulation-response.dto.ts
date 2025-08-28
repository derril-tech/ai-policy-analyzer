import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';
import { RegulationStatus } from '../entities/regulation.entity';

export class RegulationResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  workspace_id: string;

  @ApiProperty()
  title: string;

  @ApiProperty()
  jurisdiction: string;

  @ApiPropertyOptional()
  body?: string;

  @ApiProperty()
  status: RegulationStatus;

  @ApiPropertyOptional()
  effective_date?: Date;

  @ApiProperty()
  version: number;

  @ApiPropertyOptional()
  source_url?: string;

  @ApiPropertyOptional()
  metadata?: Record<string, any>;

  @ApiProperty()
  created_at: Date;

  @ApiProperty()
  updated_at: Date;
}

export class ClauseResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  regulation_id: string;

  @ApiPropertyOptional()
  section_number?: string;

  @ApiPropertyOptional()
  title?: string;

  @ApiProperty()
  content: string;

  @ApiPropertyOptional()
  topics?: string[];

  @ApiPropertyOptional()
  ontology_tags?: string[];

  @ApiPropertyOptional()
  metadata?: Record<string, any>;

  @ApiProperty()
  created_at: Date;

  @ApiProperty()
  updated_at: Date;
}

export class RegulationWithClausesResponseDto extends RegulationResponseDto {
  @ApiProperty({ type: [ClauseResponseDto] })
  clauses: ClauseResponseDto[];
}
