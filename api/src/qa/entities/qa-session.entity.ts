import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, OneToOne, JoinColumn } from 'typeorm';
import { Answer } from './answer.entity';

@Entity('qa_sessions')
export class QaSession {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  workspace_id: string;

  @Column('uuid', { nullable: true })
  user_id: string;

  @Column({ type: 'text' })
  question: string;

  @CreateDateColumn()
  created_at: Date;

  @OneToOne(() => Answer, answer => answer.qa_session)
  answer: Answer;
}
