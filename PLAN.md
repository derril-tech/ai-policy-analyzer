# AI Policy Analyzer — Delivery Plan (v0.1)
_Date: 2025-08-28 • Owner: PM/Tech Lead • Status: Draft_

## 0) One-liner
**“Track, compare, and analyze global AI regulations—summarized by impact and kept current with real-time updates.”**

## 1) Goals & Non-Goals (V1)
**Goals**
- Comparative analysis across global AI regulations (EU AI Act, US, China, OECD, etc.).
- Summaries of obligations, restrictions, rights by stakeholder group.
- Impact assessments with compliance costs, risks, deadlines.
- Update detection and alerts for new/amended clauses.
- Exports: PDF/Word compliance reports, CSV clause tables, JSON bundles.

**Non-Goals**
- Legal judgment or binding compliance certification (research support only).
- Enforcement/litigation workflows beyond reporting.

## 2) Scope
**In-scope**
- Ingest official regulations from multiple sources (EU, US, China, OECD, etc.).
- Clause extraction, ontology mapping, topic classification.
- Hybrid retrieval (BM25 + embeddings) for QA and comparisons.
- RAG answers with citations to clauses.
- Comparisons of clauses across jurisdictions.
- Impact summaries by stakeholder; risk scoring.
- Update detection & feeds; compliance dashboards.
- Exports in multiple formats.

**Out-of-scope**
- Proprietary legal databases requiring paid licenses.
- Advisory/legal opinion functions.

## 3) Workstreams & Success Criteria
1. **Ingest & Normalize**  
   ✅ Parse official sources, extract clauses, ontology mapping, classify by topic.  
2. **Retrieval & QA**  
   ✅ Hybrid retrieval with citations; RAG answers; citation precision ≥ 0.85.  
3. **Comparisons & Impact**  
   ✅ Align clauses across ≥3 jurisdictions; generate impact summaries & risk scoring.  
4. **Update Tracking**  
   ✅ Detect changes within 24h; semantic diffs surfaced to users.  
5. **Exports & Governance**  
   ✅ Reports generated < 5s p95; JSON bundles complete; RLS + audit logs enabled.

## 4) Milestones (~12 weeks)
- **Weeks 1–2**: Infra setup, DB schema, ingest pipelines.  
- **Weeks 3–4**: Clause normalization, embeddings, ontology mapping.  
- **Weeks 5–6**: QA with citations; comparison worker + UI.  
- **Weeks 7–9**: Impact summaries, dashboards, update tracking.  
- **Weeks 10–12**: Exports, governance, QA, beta launch.

## 5) Deliverables
- Dev/staging/prod environments.  
- OpenAPI 3.1 spec (/v1); TypeScript SDK; Postman collection.  
- Benchmark sets: clause alignment, retrieval precision, update detection.  
- Playwright E2E.  
- Dashboards + runbooks.

## 6) Risks & Mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| Source format changes (EU portal, US regs) | High | Resilient parsers; schema validation; fallbacks |
| Ontology divergence (terms vary per jurisdiction) | High | Ontology mapping table; manual overrides |
| Update latency | Medium | Daily/weekly polling; RSS/JSON where available |
| RAG hallucinations | High | Clause-citation requirement; “no clause found” fallback |
| Cross-language texts | Medium | Multilingual embeddings; translation fallback |

## 7) Acceptance Criteria
- Comparison coverage ≥ 90% across top 5 jurisdictions.  
- QA citation precision ≥ 0.85.  
- Update detection latency ≤ 24h.  
- Time-to-report < 15 min median.  
- SLOs achieved in staging burn-in.  

## 8) Rollout
- Pilot with compliance teams.  
- Beta with NGOs & academics.  
- GA with regulator dashboards.