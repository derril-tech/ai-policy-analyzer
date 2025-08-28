# AI Policy Analyzer — Architecture (V1)

## 1) System Overview
**Frontend/BFF:** Next.js 14 (Vercel).  
**API Gateway:** NestJS (Node 20) REST /v1 with OpenAPI 3.1, Zod validation, Problem+JSON, Casbin RBAC, RLS.  
**Workers (Python 3.11 + FastAPI):**
- policy-ingest (fetch/parse HTML/PDF/XML)
- normalize-worker (clause split, ontology mapping)
- embed-worker (clause embeddings)
- rag-worker (retrieval + grounded answers)
- compare-worker (clause alignment across jurisdictions)
- impact-worker (summaries + risk scoring)
- update-worker (diff detection + polling)
- report-worker (PDF/CSV/JSON exports)

**Event Bus:** NATS (`policy.ingest`, `policy.normalize`, `index.upsert`, `qa.ask`, `compare.run`, `impact.run`, `update.check`, `report.make`) + Redis Streams DLQ.  
**Datastores:** Postgres 16 + pgvector, S3/R2 (documents/exports), Redis (cache), optional Neo4j (cross-reference graph).  
**Observability:** OTel + Prometheus/Grafana; Sentry.  
**Security:** TLS/HSTS/CSP, RLS, Cloud KMS, signed URLs, audit logs.

## 2) Data Model (summary)
- **Tenancy:** orgs, users, workspaces, memberships.  
- **Regulations:** title, jurisdiction, body, status, effective_date, version, s3_text/pdf.  
- **Clauses:** per article/section; embeddings; topics; ontology mapping; versions.  
- **Comparisons:** clause alignments with similarity + differences.  
- **Impacts:** stakeholder → impact + risk score.  
- **Updates:** diffs across versions; timestamps.  
- **QA:** qa_sessions, answers, citations (with jurisdiction + snippet).  
- **Audit:** audit_log.

**Invariants**
- RLS per workspace.  
- Every answer/report cites at least one clause.  
- Versions tracked with diffs.  

## 3) Key Flows

### 3.1 Ingest & Normalize
- Sources fetched (EU portal, US Register, OECD, etc.).  
- policy-ingest parses; normalize-worker splits clauses + maps ontology.  
- Store in Postgres; embeddings via embed-worker; indexes updated.

### 3.2 QA & Retrieval
- API `POST /qa`: rag-worker retrieves clauses (BM25 + HNSW), reranks, generates grounded answer.  
- Inline citations required.  
- FE QAAnswerPanel streams tokens; citations hover preview.

### 3.3 Comparisons & Impacts
- compare-worker aligns clauses across jurisdictions by topic.  
- FE ComparisonView shows side-by-side clauses with differences.  
- impact-worker generates stakeholder summaries with risk scores.  
- FE ImpactCard displays obligations by stakeholder.

### 3.4 Updates & Exports
- update-worker polls sources; computes semantic diffs; surfaces changes.  
- FE UpdateFeed shows timelines + diffs.  
- report-worker exports compliance reports (PDF/DOCX/CSV) and JSON bundles.

## 4) API Surface (/v1)
- **Auth:** login, me.  
- **Regulations:** ingest, detail, list, clauses.  
- **QA:** `POST /qa`, `GET /answers/:id`.  
- **Compare:** `POST /compare`.  
- **Impacts:** `POST /impacts/:clause_id`.  
- **Updates:** `GET /updates/:regulation_id`.  
- **Exports:** `POST /exports/report`, `POST /exports/bundle`.  

Conventions: Idempotency-Key; Problem+JSON errors; SSE for QA, updates.

## 5) Observability & SLOs
- OTel spans: policy.parse, clause.split, rag.retrieve, compare.run, update.check.  
- Metrics: ingest latency, clause alignment accuracy, update detection delay, export p95.  
- SLOs: ingest <10s p95; QA <8s p95; comparisons <4s p95; update detection ≤24h.

## 6) Security & Governance
- RLS isolation; RBAC (Casbin).  
- Signed URLs for reports.  
- Audit logs of searches, comparisons, updates, exports.  
- DSR endpoints; retention configs.  
- Disclaimers: “Policy summaries are not legal advice.”

## 7) Performance & Scaling
- pgvector HNSW tuned for clauses.  
- Redis caches for queries/comparisons.  
- Precompute similarities across top jurisdictions.  
- Horizontal scaling of workers; DLQ for retries.  
- Incremental update diffs.

## 8) Accessibility & i18n
- Screen-reader friendly clause tables.  
- Keyboard navigation in comparison/update feeds.  
- next-intl for localized legal terms + dates.