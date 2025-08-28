import { Controller, Get, Post, Body, Param, Query, HttpStatus, Sse } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiParam, ApiQuery } from '@nestjs/swagger';
import { Observable, interval, map } from 'rxjs';
import { QaService } from './qa.service';
import { AskQuestionDto } from './dto/ask-question.dto';
import { QaSessionResponseDto, QaAnswerResponseDto, StreamingTokenDto } from './dto/qa-response.dto';

@ApiTags('qa')
@Controller('qa')
export class QaController {
  constructor(private readonly qaService: QaService) {}

  @Post()
  @ApiOperation({ summary: 'Ask a question about AI regulations' })
  @ApiResponse({
    status: HttpStatus.ACCEPTED,
    description: 'Question accepted for processing',
    schema: {
      type: 'object',
      properties: {
        session_id: { type: 'string' },
        status: { type: 'string', example: 'accepted' },
      },
    },
  })
  @ApiResponse({
    status: HttpStatus.BAD_REQUEST,
    description: 'Invalid input data',
  })
  async askQuestion(@Body() dto: AskQuestionDto): Promise<{ session_id: string; status: string }> {
    const sessionId = await this.qaService.askQuestion(dto);
    return {
      session_id: sessionId,
      status: 'accepted',
    };
  }

  @Sse('stream/:sessionId')
  @ApiOperation({ summary: 'Stream answer for a QA session' })
  @ApiParam({ name: 'sessionId', description: 'QA Session ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Streaming answer tokens',
    schema: {
      type: 'object',
      properties: {
        token: { type: 'string' },
        finished: { type: 'boolean' },
      },
    },
  })
  streamAnswer(@Param('sessionId') sessionId: string): Observable<StreamingTokenDto> {
    // This would integrate with the RAG worker's streaming response
    // For now, we'll simulate streaming with periodic checks

    return interval(1000).pipe(
      map(async (count) => {
        // Check if answer is ready
        try {
          const answer = await this.qaService.getAnswer(sessionId);

          if (answer.status === 'completed' && count === 0) {
            // Send the complete answer
            return {
              token: answer.answer,
              finished: true,
              citations: answer.citations,
            };
          } else if (answer.status === 'processing') {
            // Send processing indicator
            return {
              token: '...',
              finished: false,
            };
          }
        } catch (error) {
          return {
            token: '',
            finished: true,
          };
        }

        return {
          token: '',
          finished: false,
        };
      }),
    );
  }

  @Get('answers/:sessionId')
  @ApiOperation({ summary: 'Get answer for a QA session' })
  @ApiParam({ name: 'sessionId', description: 'QA Session ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'Answer retrieved successfully',
    type: QaAnswerResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'QA session not found',
  })
  async getAnswer(@Param('sessionId') sessionId: string): Promise<QaAnswerResponseDto> {
    return this.qaService.getAnswer(sessionId);
  }

  @Get('sessions/:sessionId')
  @ApiOperation({ summary: 'Get QA session details' })
  @ApiParam({ name: 'sessionId', description: 'QA Session ID' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'QA session retrieved successfully',
    type: QaSessionResponseDto,
  })
  @ApiResponse({
    status: HttpStatus.NOT_FOUND,
    description: 'QA session not found',
  })
  async getQaSession(@Param('sessionId') sessionId: string): Promise<QaSessionResponseDto> {
    return this.qaService.getQaSession(sessionId);
  }

  @Get('sessions')
  @ApiOperation({ summary: 'Get QA sessions with optional filtering' })
  @ApiResponse({
    status: HttpStatus.OK,
    description: 'QA sessions retrieved successfully',
    type: [QaSessionResponseDto],
  })
  @ApiQuery({ name: 'workspace_id', required: false })
  @ApiQuery({ name: 'user_id', required: false })
  @ApiQuery({ name: 'limit', required: false, type: Number })
  @ApiQuery({ name: 'offset', required: false, type: Number })
  async getQaSessions(
    @Query('workspace_id') workspaceId?: string,
    @Query('user_id') userId?: string,
    @Query('limit') limit?: number,
    @Query('offset') offset?: number,
  ): Promise<QaSessionResponseDto[]> {
    return this.qaService.getQaSessions({
      workspace_id: workspaceId,
      user_id: userId,
      limit,
      offset,
    });
  }
}
