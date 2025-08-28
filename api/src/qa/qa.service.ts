import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { QaSession } from './entities/qa-session.entity';
import { Answer } from './entities/answer.entity';
import { Citation } from './entities/citation.entity';
import { AskQuestionDto } from './dto/ask-question.dto';
import { QaSessionResponseDto, QaAnswerResponseDto, CitationDto } from './dto/qa-response.dto';

@Injectable()
export class QaService {
  constructor(
    @InjectRepository(QaSession)
    private qaSessionRepository: Repository<QaSession>,
    @InjectRepository(Answer)
    private answerRepository: Repository<Answer>,
    @InjectRepository(Citation)
    private citationRepository: Repository<Citation>,
  ) {}

  async askQuestion(dto: AskQuestionDto): Promise<string> {
    // Create QA session
    const session = this.qaSessionRepository.create({
      workspace_id: dto.workspace_id,
      user_id: dto.user_id || 'anonymous',
      question: dto.question,
    });

    const savedSession = await this.qaSessionRepository.save(session);

    // Publish event to RAG worker
    await this.publishQaEvent(savedSession.id, dto);

    return savedSession.id;
  }

  async getAnswer(sessionId: string): Promise<QaAnswerResponseDto> {
    const session = await this.qaSessionRepository.findOne({
      where: { id: sessionId },
      relations: ['answer', 'answer.citations'],
    });

    if (!session) {
      throw new NotFoundException(`QA session with ID ${sessionId} not found`);
    }

    if (!session.answer) {
      return {
        session_id: sessionId,
        question: session.question,
        answer: '',
        confidence: 0,
        citations_count: 0,
        citations: [],
        status: 'processing',
      };
    }

    return {
      session_id: sessionId,
      question: session.question,
      answer: session.answer.content,
      confidence: session.answer.confidence_score,
      citations_count: session.answer.citations?.length || 0,
      citations: session.answer.citations?.map(c => this.mapToCitationDto(c)) || [],
      status: 'completed',
    };
  }

  async getQaSession(sessionId: string): Promise<QaSessionResponseDto> {
    const session = await this.qaSessionRepository.findOne({
      where: { id: sessionId },
      relations: ['answer', 'answer.citations'],
    });

    if (!session) {
      throw new NotFoundException(`QA session with ID ${sessionId} not found`);
    }

    const response: QaSessionResponseDto = {
      id: session.id,
      workspace_id: session.workspace_id,
      user_id: session.user_id,
      question: session.question,
      created_at: session.created_at,
    };

    if (session.answer) {
      response.answer = {
        session_id: session.id,
        question: session.question,
        answer: session.answer.content,
        confidence: session.answer.confidence_score,
        citations_count: session.answer.citations?.length || 0,
        citations: session.answer.citations?.map(c => this.mapToCitationDto(c)) || [],
        status: 'completed',
      };
    }

    return response;
  }

  async getQaSessions(query: {
    workspace_id?: string;
    user_id?: string;
    limit?: number;
    offset?: number;
  }): Promise<QaSessionResponseDto[]> {
    const qb = this.qaSessionRepository.createQueryBuilder('session')
      .leftJoinAndSelect('session.answer', 'answer')
      .leftJoinAndSelect('answer.citations', 'citations');

    if (query.workspace_id) {
      qb.andWhere('session.workspace_id = :workspaceId', { workspaceId: query.workspace_id });
    }

    if (query.user_id) {
      qb.andWhere('session.user_id = :userId', { userId: query.user_id });
    }

    qb.orderBy('session.created_at', 'DESC')
       .limit(query.limit || 50)
       .offset(query.offset || 0);

    const sessions = await qb.getMany();
    return sessions.map(session => this.mapToQaSessionResponse(session));
  }

  private mapToCitationDto(citation: Citation): CitationDto {
    return {
      clause_id: citation.clause_id,
      regulation_id: citation.regulation_id,
      snippets: citation.snippet ? [citation.snippet] : [],
      relevance_score: citation.relevance_score,
    };
  }

  private mapToQaSessionResponse(session: QaSession): QaSessionResponseDto {
    const response: QaSessionResponseDto = {
      id: session.id,
      workspace_id: session.workspace_id,
      user_id: session.user_id,
      question: session.question,
      created_at: session.created_at,
    };

    if (session.answer) {
      response.answer = {
        session_id: session.id,
        question: session.question,
        answer: session.answer.content,
        confidence: session.answer.confidence_score,
        citations_count: session.answer.citations?.length || 0,
        citations: session.answer.citations?.map(c => this.mapToCitationDto(c)) || [],
        status: 'completed',
      };
    }

    return response;
  }

  private async publishQaEvent(sessionId: string, dto: AskQuestionDto): Promise<void> {
    // This would integrate with NATS or another message broker
    // For now, we'll just log the event
    const eventData = {
      session_id: sessionId,
      question: dto.question,
      workspace_id: dto.workspace_id,
      user_id: dto.user_id,
      request_id: `req_${Date.now()}`,
    };

    console.log(`Publishing QA event:`, eventData);

    // TODO: Implement actual NATS publishing
    // const nc = await connect({ servers: process.env.NATS_URL });
    // await nc.publish('qa.ask', JSON.stringify(eventData));
    // await nc.close();
  }

  // Method to handle streaming responses (would be called by the worker)
  async updateAnswer(sessionId: string, answer: string, confidence: number, citations: CitationDto[]): Promise<void> {
    // Find or create answer
    let answerEntity = await this.answerRepository.findOne({
      where: { qa_session_id: sessionId },
    });

    if (!answerEntity) {
      answerEntity = this.answerRepository.create({
        qa_session_id: sessionId,
        content: answer,
        confidence_score: confidence,
        model_version: 'gpt-4',
      });
    } else {
      answerEntity.content = answer;
      answerEntity.confidence_score = confidence;
    }

    const savedAnswer = await this.answerRepository.save(answerEntity);

    // Save citations
    if (citations && citations.length > 0) {
      const citationEntities = citations.map(citation =>
        this.citationRepository.create({
          answer_id: savedAnswer.id,
          clause_id: citation.clause_id,
          regulation_id: citation.regulation_id,
          snippet: citation.snippets[0] || '',
          relevance_score: citation.relevance_score,
        })
      );

      await this.citationRepository.save(citationEntities);
    }
  }
}
