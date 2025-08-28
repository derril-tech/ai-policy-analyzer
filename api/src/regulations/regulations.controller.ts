import { Controller, Get, Post, Body, Param, Query, HttpStatus, UseGuards } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiQuery } from '@nestjs/swagger';
import { RegulationsService } from './regulations.service';
import { IngestRegulationDto } from './dto/ingest-regulation.dto';
import { RegulationResponseDto, ClauseResponseDto, RegulationWithClausesResponseDto } from './dto/regulation-response.dto';
import { RegulationStatus } from './entities/regulation.entity';
import { RbacGuard, RequireRegulationRead, RequireRegulationWrite } from '../auth/rbac.guard';

@ApiTags('regulations')
@Controller('regulations')
export class RegulationsController {
  constructor(private readonly regulationsService: RegulationsService) {}

  @Post('ingest')
  @UseGuards(RbacGuard)
  @RequireRegulationWrite()
  @ApiOperation({ summary: 'Ingest a new regulation' })
  @ApiResponse({
    status: HttpStatus.CREATED,
    description: 'Regulation ingested successfully',
    type: RegulationResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.BAD_REQUEST,
    description: 'Invalid input data',
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Insufficient permissions',
  })
  async ingestRegulation(@Body() dto: IngestRegulationDto): Promise<RegulationResponseDto> {
    return this.regulationsService.ingestRegulation(dto);
  }

  @Get()
  @UseGuards(RbacGuard)
  @RequireRegulationRead()
  @ApiOperation({ summary: 'Get regulations with optional filtering' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Regulations retrieved successfully',
    type: [RegulationResponseDto],
  })
  @ApiResponse({
    status: HttpStatus.FORBIDDEN,
    description: 'Insufficient permissions',
  })
  @ApiQuery({ name: 'workspace_id', required: false })
  @ApiQuery({ name: 'jurisdiction', required: false })
  @ApiQuery({ name: 'status', enum: RegulationStatus, required: false })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  async getRegulations(
    @Query('workspace_id') workspaceId?: string,
    @Query('jurisdiction') jurisdiction?: string,
    @Query('status') status?: RegulationStatus,
    @Query('limit') limit?: number,
    @Query('offset') offset?: number,
  ): Promise<RegulationResponseDto[]> {
    return this.regulationsService.getRegulations({
      workspace_id: workspaceId,
      jurisdiction,
      status,
      limit,
      offset,
    });
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get a specific regulation' })
  @ApiParam({ name: 'id', description: 'Regulation ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Regulation retrieved successfully',
    type: RegulationResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'Regulation not found',
  })
  async getRegulation(@Param('id') id: string): Promise<RegulationResponseDto> {
    return this.regulationsService.getRegulation(id);
  }

  @Get(':id/with-clauses')
  @ApiOperation({ summary: 'Get a regulation with all its clauses' })
  @ApiParam({ name: 'id', description: 'Regulation ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Regulation with clauses retrieved successfully',
    type: RegulationWithClausesResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'Regulation not found',
  })
  async getRegulationWithClauses(@Param('id') id: string): Promise<RegulationWithClausesResponseDto> {
    return this.regulationsService.getRegulationWithClauses(id);
  }

  @Get(':id/clauses')
  @ApiOperation({ summary: 'Get clauses for a specific regulation' })
  @ApiParam({ name: 'id', description: 'Regulation ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Clauses retrieved successfully',
    type: [ClauseResponseDto],
  })
  async getClausesByRegulation(@Param('id') id: string): Promise<ClauseResponseDto[]> {
    return this.regulationsService.getClausesByRegulation(id);
  }

  @Get('clauses/search')
  @ApiOperation({ summary: 'Search clauses with advanced filtering' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Clauses retrieved successfully',
    type: [ClauseResponseDto],
  })
  @ApiQuery({ name: 'regulation_id', required: false })
  @ApiQuery({ name: 'topics', required: false, type: [String] })
  @ApiQuery({ name: 'ontology_tags', required: false, type: [String] })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  async searchClauses(
    @Query('regulation_id') regulationId?: string,
    @Query('topics') topics?: string[],
    @Query('ontology_tags') ontologyTags?: string[],
    @Query('limit') limit?: number,
    @Query('offset') offset?: number,
  ): Promise<ClauseResponseDto[]> {
    return this.regulationsService.getClauses({
      regulation_id: regulationId,
      topics,
      ontology_tags,
      limit,
      offset,
    });
  }
}
