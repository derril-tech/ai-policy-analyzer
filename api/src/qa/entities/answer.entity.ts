import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, OneToOne, OneToMany, JoinColumn } from 'typeorm';
import { QaSession } from './qa-session.entity';
import { Citation } from './citation.entity';

@Entity('answers')
export class Answer {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  qa_session_id: string;

  @Column({ type: 'text' })
  content: string;

  @Column({ type: 'decimal', precision: 3, scale: 2, default: 0 })
  confidence_score: number;

  @Column({ length: 100, nullable: true })
  model_version: string;

  @CreateDateColumn()
  created_at: Date;

  @OneToOne(() => QaSession, qaSession => qaSession.answer)
  @JoinColumn({ name: 'qa_session_id' })
  qa_session: QaSession;

  @OneToMany(() => Citation, citation => citation.answer)
  citations: Citation[];
}
