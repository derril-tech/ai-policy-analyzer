import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, UpdateDateColumn, ManyToOne, JoinColumn, Index } from 'typeorm';
import { Regulation } from './regulation.entity';

@Entity('clauses')
@Index(['regulation_id'])
export class Clause {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column('uuid')
  @Index()
  regulation_id: string;

  @Column({ length: 100, nullable: true })
  section_number: string;

  @Column({ length: 500, nullable: true })
  title: string;

  @Column({ type: 'text' })
  content: string;

  @Column({ type: 'text', array: true, nullable: true })
  topics: string[];

  @Column({ type: 'text', array: true, nullable: true })
  ontology_tags: string[];

  @Column({ type: 'jsonb', nullable: true })
  metadata: Record<string, any>;

  @CreateDateColumn()
  created_at: Date;

  @UpdateDateColumn()
  updated_at: Date;

  @ManyToOne(() => Regulation, regulation => regulation.clauses)
  @JoinColumn({ name: 'regulation_id' })
  regulation: Regulation;
}
