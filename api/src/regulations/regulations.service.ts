import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { Regulation, RegulationStatus } from './entities/regulation.entity';
import { Clause } from './entities/clause.entity';
import { IngestRegulationDto } from './dto/ingest-regulation.dto';
import { RegulationResponseDto, ClauseResponseDto, RegulationWithClausesResponseDto } from './dto/regulation-response.dto';

@Injectable()
export class RegulationsService {
  constructor(
    @InjectRepository(Regulation)
    private regulationRepository: Repository<Regulation>,
    @InjectRepository(Clause)
    private clauseRepository: Repository<Clause>,
  ) {}

  async ingestRegulation(dto: IngestRegulationDto): Promise<RegulationResponseDto> {
    const regulation = this.regulationRepository.create({
      ...dto,
      status: dto.status || RegulationStatus.DRAFT,
    });

    const savedRegulation = await this.regulationRepository.save(regulation);

    // Publish event to NATS for processing
    // This would typically be done through a message broker service
    await this.publishEvent('policy.normalize', {
      regulation_id: savedRegulation.id,
      workspace_id: dto.workspace_id,
    });

    return this.mapToRegulationResponse(savedRegulation);
  }

  async getRegulation(id: string): Promise<RegulationResponseDto> {
    const regulation = await this.regulationRepository.findOne({
      where: { id },
    });

    if (!regulation) {
      throw new NotFoundException(`Regulation with ID ${id} not found`);
    }

    return this.mapToRegulationResponse(regulation);
  }

  async getRegulationWithClauses(id: string): Promise<RegulationWithClausesResponseDto> {
    const regulation = await this.regulationRepository.findOne({
      where: { id },
      relations: ['clauses'],
    });

    if (!regulation) {
      throw new NotFoundException(`Regulation with ID ${id} not found`);
    }

    return {
      ...this.mapToRegulationResponse(regulation),
      clauses: regulation.clauses.map(clause => this.mapToClauseResponse(clause)),
    };
  }

  async getClausesByRegulation(regulationId: string): Promise<ClauseResponseDto[]> {
    const clauses = await this.clauseRepository.find({
      where: { regulation_id: regulationId },
      order: { section_number: 'ASC', created_at: 'ASC' },
    });

    return clauses.map(clause => this.mapToClauseResponse(clause));
  }

  async getClauses(query: {
    regulation_id?: string;
    topics?: string[];
    ontology_tags?: string[];
    limit?: number;
    offset?: number;
  }): Promise<ClauseResponseDto[]> {
    const qb = this.clauseRepository.createQueryBuilder('clause')
      .leftJoinAndSelect('clause.regulation', 'regulation');

    if (query.regulation_id) {
      qb.andWhere('clause.regulation_id = :regulationId', { regulationId: query.regulation_id });
    }

    if (query.topics && query.topics.length > 0) {
      qb.andWhere('clause.topics && :topics', { topics: query.topics });
    }

    if (query.ontology_tags && query.ontology_tags.length > 0) {
      qb.andWhere('clause.ontology_tags && :ontologyTags', { ontologyTags: query.ontology_tags });
    }

    qb.orderBy('clause.created_at', 'DESC')
       .limit(query.limit || 50)
       .offset(query.offset || 0);

    const clauses = await qb.getMany();
    return clauses.map(clause => this.mapToClauseResponse(clause));
  }

  async getRegulations(query: {
    workspace_id?: string;
    jurisdiction?: string;
    status?: RegulationStatus;
    limit?: number;
    offset?: number;
  }): Promise<RegulationResponseDto[]> {
    const qb = this.regulationRepository.createQueryBuilder('regulation');

    if (query.workspace_id) {
      qb.andWhere('regulation.workspace_id = :workspaceId', { workspaceId: query.workspace_id });
    }

    if (query.jurisdiction) {
      qb.andWhere('regulation.jurisdiction = :jurisdiction', { jurisdiction: query.jurisdiction });
    }

    if (query.status) {
      qb.andWhere('regulation.status = :status', { status: query.status });
    }

    qb.orderBy('regulation.created_at', 'DESC')
       .limit(query.limit || 50)
       .offset(query.offset || 0);

    const regulations = await qb.getMany();
    return regulations.map(regulation => this.mapToRegulationResponse(regulation));
  }

  private mapToRegulationResponse(regulation: Regulation): RegulationResponseDto {
    return {
      id: regulation.id,
      workspace_id: regulation.workspace_id,
      title: regulation.title,
      jurisdiction: regulation.jurisdiction,
      body: regulation.body,
      status: regulation.status,
      effective_date: regulation.effective_date,
      version: regulation.version,
      source_url: regulation.source_url,
      metadata: regulation.metadata,
      created_at: regulation.created_at,
      updated_at: regulation.updated_at,
    };
  }

  private mapToClauseResponse(clause: Clause): ClauseResponseDto {
    return {
      id: clause.id,
      regulation_id: clause.regulation_id,
      section_number: clause.section_number,
      title: clause.title,
      content: clause.content,
      topics: clause.topics,
      ontology_tags: clause.ontology_tags,
      metadata: clause.metadata,
      created_at: clause.created_at,
      updated_at: clause.updated_at,
    };
  }

  private async publishEvent(subject: string, data: any): Promise<void> {
    // This would integrate with NATS or another message broker
    // For now, we'll just log the event
    console.log(`Publishing event to ${subject}:`, data);

    // TODO: Implement actual NATS publishing
    // const nc = await connect({ servers: process.env.NATS_URL });
    // await nc.publish(subject, JSON.stringify(data));
    // await nc.close();
  }
}
