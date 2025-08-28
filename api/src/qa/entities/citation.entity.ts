import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, ManyToOne, JoinColumn } from 'typeorm';
import { Answer } from './answer.entity';

@Entity('citations')
export class Citation {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  answer_id: string;

  @Column('uuid')
  clause_id: string;

  @Column('uuid')
  regulation_id: string;

  @Column({ type: 'text', nullable: true })
  snippet: string;

  @Column({ type: 'decimal', precision: 3, scale: 2, default: 0 })
  relevance_score: number;

  @CreateDateColumn()
  created_at: Date;

  @ManyToOne(() => Answer, answer => answer.citations)
  @JoinColumn({ name: 'answer_id' })
  answer: Answer;
}
