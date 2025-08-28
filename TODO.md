# AI Policy Analyzer — TODO (V1, Phased)

> Owner tags: **[FE]**, **[BE]**, **[MLE]**, **[DE]**, **[SRE]**, **[QA]**, **[PM]**  
> Max 5 phases; grouped logically; all tasks included.

---

## Phase 1: Foundations & Ingest
- [x] [PM][SRE] Setup monorepo (`/frontend`, `/api`, `/workers`, `/infra`, `/docs`).
- [x] [SRE] CI/CD via GitHub Actions (lint, test, typecheck, Docker, deploy).
- [x] [SRE] Infra: Postgres + pgvector, Redis, NATS, S3/R2, optional Neo4j.
- [x] [BE] Schema migrations (orgs, users, workspaces, regulations, clauses, comparisons, impacts, updates, qa_sessions, answers, citations, audit_log).
- [x] [BE][DE] policy-ingest worker: fetch/parse HTML/PDF/XML; versioning; diff lineage.
- [x] [DE] normalize-worker: clause split, ontology mapping, topic classification.
## Indexing & Retrieval
- [x] [MLE] embed-worker: embeddings for clauses.
- [x] [MLE][BE] Index to pgvector (HNSW) + BM25 keyword search.
- [x] [MLE] rag-worker: hybrid retrieval + rerank; citations required.
- [x] [BE] API: `POST /regulations/ingest`, `GET /regulations/:id`, `GET /clauses`.
- [x] [BE] API: `POST /qa` (SSE answers with citations), `GET /answers/:id`.
- [x] [QA] Retrieval eval: recall@k, precision vs expert labels.

---

## Phase 2: Comparisons & QA Frontend
- [x] [MLE] compare-worker: cross-regulation clause alignment; compute similarity + differences.
- [x] [FE] ComparisonView UI (side-by-side aligned clauses).
- [x] [FE] RegulationViewer & ClauseTable components.
- [x] [FE] QAAnswerPanel: stream answers with clause citations; hover previews.
- [x] [QA] Comparison precision vs benchmarks; QA citation precision.
##Impacts & Updates
- [x] [MLE] impact-worker: stakeholder summaries; risk scoring.
- [x] [FE] ImpactCard component; compliance dashboards (heatmaps).
- [x] [MLE] update-worker: poll sources, detect amendments; semantic diffs.
- [x] [FE] UpdateFeed component with timeline view.
- [x] [BE] API: `POST /impacts/:clause_id`, `GET /updates/:regulation_id`.
- [x] [QA] Benchmarks: update detection latency; risk scoring calibration.

---

## Phase 3: Exports, Observability, Security & QA
### Exports
- [x] [BE] report-worker: PDF/DOCX/CSV/JSON exports.
- [x] [BE] API: `POST /exports/report`, `POST /exports/bundle`.
- [x] [FE] ReportComposer component.
### Observability & SRE
- [x] [SRE] OTel spans: policy.parse, clause.split, rag.retrieve, compare.run, update.check.
- [x] [SRE] Prometheus/Grafana dashboards; Sentry integration.
- [x] [SRE] Load/chaos: multiple jurisdictions, source outages.
### Security & Governance
- [x] [BE] RLS enforcement; RBAC (Casbin).
- [x] [BE] TLS/HSTS/CSP; signed URLs; KMS-wrapped secrets.
- [x] [BE] Audit logs of searches, updates, exports.
- [x] [BE] DSR endpoints; retention windows.
- [x] [PM] Disclaimers in UI/exports ("Not legal advice").
### Testing
- [x] [QA] Unit: clause extraction, ontology mapping, diff detection.
- [x] [QA][MLE] Retrieval & comparison precision tests.
- [x] [QA] Integration: ingest → normalize → compare → QA → update → export.
- [x] [QA] E2E: upload regulation → compare clauses → generate report.
- [x] [QA] Security: RLS coverage; signed URL scope.

---

## Definition of Done
- [x] Feature delivered with API spec + tests, FE states (loading/empty/error), SLOs met in staging, accessibility pass, disclaimers present, reproducible exports.