import { ApiProperty, ApiPropertyOptional } from '@nestjs/swagger';

export class CitationDto {
  @ApiProperty()
  clause_id: string;

  @ApiProperty()
  regulation_id: string;

  @ApiProperty()
  snippets: string[];

  @ApiProperty()
  relevance_score: number;
}

export class QaAnswerResponseDto {
  @ApiProperty()
  session_id: string;

  @ApiProperty()
  question: string;

  @ApiProperty()
  answer: string;

  @ApiProperty()
  confidence: number;

  @ApiProperty()
  citations_count: number;

  @ApiProperty({ type: [CitationDto] })
  citations: CitationDto[];

  @ApiProperty()
  status: string;

  @ApiPropertyOptional()
  error?: string;
}

export class QaSessionResponseDto {
  @ApiProperty()
  id: string;

  @ApiProperty()
  workspace_id: string;

  @ApiPropertyOptional()
  user_id?: string;

  @ApiProperty()
  question: string;

  @ApiProperty()
  created_at: Date;

  @ApiProperty({ type: QaAnswerResponseDto, nullable: true })
  answer?: QaAnswerResponseDto;
}

export class StreamingTokenDto {
  @ApiProperty()
  token: string;

  @ApiProperty()
  finished: boolean;

  @ApiPropertyOptional()
  citations?: CitationDto[];
}
