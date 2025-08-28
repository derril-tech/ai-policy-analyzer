import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, OneToMany, Index } from 'typeorm';
import { Clause } from './clause.entity';

export enum RegulationStatus {
  DRAFT = 'draft',
  PUBLISHED = 'published',
  ARCHIVED = 'archived',
}

@Entity('regulations')
@Index(['jurisdiction', 'status'])
@Index(['workspace_id'])
export class Regulation {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  workspace_id: string;

  @Column({ length: 500 })
  title: string;

  @Column({ length: 100 })
  jurisdiction: string;

  @Column({ type: 'text', nullable: true })
  body: string;

  @Column({
    type: 'enum',
    enum: RegulationStatus,
    default: RegulationStatus.DRAFT,
  })
  status: RegulationStatus;

  @Column({ type: 'date', nullable: true })
  effective_date: Date;

  @Column({ default: 1 })
  version: number;

  @Column({ type: 'text', nullable: true })
  source_url: string;

  @Column({ length: 500, nullable: true })
  s3_text_key: string;

  @Column({ length: 500, nullable: true })
  s3_pdf_key: string;

  @Column({ type: 'jsonb', nullable: true })
  metadata: Record<string, any>;

  @CreateDateColumn()
  created_at: Date;

  @UpdateDateColumn()
  updated_at: Date;

  @OneToMany(() => Clause, clause => clause.regulation)
  clauses: Clause[];
}
