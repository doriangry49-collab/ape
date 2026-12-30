# APE (Autonomous Product Engineer) — Canonical System Context (v3)

**Last Updated**: 2026-12-29  
**Authoritative Git Base**: `b184f9f` (`main`, 11 commits ahead of `origin/main` + working-tree updates for `rea_adapter` hardening, `APE_CONTEXT.md` v3 sync, and Venture #3 dossier)  
**Governance Standard**: `GEMINI.md` v3 (Direct Şef -> Antigravity CTO hierarchy, Proactive 6-Pillar CTO Audit, `editorial-brand-voice.md`, `payment-security-testing.md`)  
**Target Audience**: Antigravity, Isolated Worker Subagents (`hermes.exe`), and Human Operator (Şef).  
**Purpose**: Single source of truth for the current architecture, capabilities, governance rules, active holding ventures, revenue/outreach pipelines, and verification baseline of APE.

---

## 0. Governance & Operating Model (`GEMINI.md` v3)

* **ŞEF (User — Sole Decision Maker)**:
  - Project owner and final authority for `git push`, `main` merges, rewriting working kernel baselines, spending money/paid APIs, external outreach/publishing, and real-money financial actions.
* **ANTIGRAVITY (Orchestrator + CTO + Implementer + Quality Guardian)**:
  - Receives goals directly from Şef, plans, implements, runs `security-reviewer` / `silent-failure-hunter` / `verification-loop`, performs the Proactive 6-Pillar CTO Audit, and reports in the 4-part Turkish engineering format.
* **HERMES (`hermes.exe` — Optional Worker Agent)**:
  - Used only when isolated parallel worktree execution helps; guarded by `tools/security/path_containment_check.py`.

---

## 1. What APE Is Today (Working & Verified Capabilities)

APE is an **Autonomous Digital Holding, Product Engineering Engine, and Agent Factory** managing live holding ventures (`ArchFrame Studio`, `YachtFrame Studio`, and evaluated Venture #3 candidates) alongside a constitutional intelligence pipeline.

### Core Intelligence & Engineering Pipeline (`src/ape/`)
1. **Market Opportunity Scanner (`src/ape/intelligence/scanner/`)**
   - Multi-source signal ingestion from GitHub Trending and HackerNews (`OpportunityEngine`, `github.py`, `hackernews.py`) plus segment discovery (`orchestrator.py`, `web_search_adapter.py`).
   - Strict adapter failure isolation (`SPEC-0012`: `ERROR != UNKNOWN`; failures raise `AdapterError` rather than fabricating scores).
   - Scan persistence to `.build/scans/` with historical trend analytics (`src/ape/analytics/trend.py`).

2. **Autonomous Research Engine (`src/ape/intelligence/research/`)**
   - 7-stage `ConstitutionalPipelineRunner` (`ResearchPlanStage`, `SourceSelectionStage`, `AcquisitionExecutionStage`, `CapabilityValidationStage`, `EvidenceFusionStage`, `ExplainabilityStage`, `ResearchPersistStage`).
   - Evidence interpretation and claim provenance tracking (`src/ape/intelligence/evidence/interpreter.py`, `aggregator.py`).

3. **Constitutional Decision Engine (`src/ape/intelligence/decision/`)**
   - Frozen `Scorer v1` (`scorer.py`: Demand 0.30, Feasibility 0.30, Competition 0.20, Revenue 0.20).
   - Hard constitutional gates (`constitution.py` — `RFC-013` / `SPEC-0013` / `APE-POLICY-OBS-001` / `ORION-158`):
     - `demand < 40` -> `VALIDATE_WITH_USERS` (`RULE_DEMAND_MINIMUM_GATE`).
     - `competition < 30` -> `VALIDATE_WITH_USERS` (`RULE_COMPETITION_SATURATION_GATE`).
     - Missing `payment_signal` / `identifiable_customer` / `ai_solvability` -> `VALIDATE_WITH_USERS` or `WAIT_FOR_SIGNAL`.
     - `feasibility < 20` -> `IGNORE` (`RULE_FEASIBILITY_HARD_STOP`).

4. **Roadmap, Executive Brief & Lead Finder (`src/ape/intelligence/roadmap/`, `src/ape/business/brief_generator.py`, `src/ape/intelligence/leads/`)**
   - Deterministic `RoadmapGenerator` (`ape plan`), `BriefGenerator` (`deliverables/<slug>/EXECUTIVE_BRIEF.md`), and read-only `LeadFinderEngine` (`ape find-leads`).

5. **Governed Sandbox Execution & Quality OS (`src/ape/intelligence/execution/`, `src/ape/quality/`, `tools/security/`)**
   - HMAC-SHA256 `ExecutionAuthToken` boundary (`ORION-146`), `DockerSandboxExecutor` with WSL2 probe caching (`executor.py`), `DeliverableVerifier` (`RFC-022`), `QualityRunner`, and `path_containment_check.py`.

### Holding Growth, Agency & Capability Layers (New in v3)
6. **Multi-Venture Growth & Social Distribution Core (`src/ape/growth/` & `GrowthDistributionUnit`)**
   - Registry: `ventures_growth.yaml` via `VentureGrowthRegistry` (`src/ape/growth/registry.py`).
   - Per-venture isolated SQLite WAL queue (`social_queue.db` in `src/ape/growth/db.py`), draft-only agent ingestion, mandatory Chef approval state machine.
   - `EditorialBrandVoiceGate` (`src/ape/growth/brand_voice_gate.py`): fail-closed rejection of emojis, banned AI clichés, and missing `utm_source` / `utm_medium` parameters.
   - Fail-closed Telegram Chef Approval Gate (`src/ape/growth/telegram_gate.py`): strict `allowed_chat_id` verification before mutating approval state or releasing outreach batches.
   - Platform Adapters (`src/ape/growth/adapters/`): `instagram_graph.py`, `youtube_shorts.py`, `r2_storage.py`, `base.py`.
   - B2B Outreach & Weekly Holding Scorecard: `src/ape/growth/b2b_outreach.py` (deduplicated SQLite queue with `wa.me` / `mailto:` packets), `src/ape/growth/analytics.py` (read-only revenue/GA4/GSC snapshot reader, zero fabricated metrics), `src/ape/growth/holding_report.py`, CLI `ape growth ...` (`src/ape/growth/cli.py`), and `GrowthDistributionUnit` (`src/ape/business/units/growth.py`).

7. **Legacy Simulation Quarantine (`src/ape/business/units/quarantine.py`)**
   - `SimulationQuarantinedError` blocks legacy mock departments (`publishing_department`, `engineering_unit`, `marketing_department`, `qa_unit`, `research_department`, `execution_orchestrator`, `venture_launch_pipeline`) from silently returning hardcoded KPIs (`initial_revenue = 27.0`, etc.) unless called with explicit `allow_legacy_simulation=True`.

8. **Web Agency & R&D Units (`src/ape/business/units/web_agency.py`, `rd_unit.py`)**
   - `WebXRayScanner`, `DesignAuthenticityGate` (>= 85/100 anti-AI-slop scoring), `ClientOutreachPackager`, and `RDUnit` TechRadar.

9. **Isolated REA MCP Adapter (`src/ape/capabilities/rea_adapter.py` — `ReaMcpAdapter`, `ReaAdapterError`)**
   - Zero-JVM/Ghidra/JADX, zero-binary-execution static inspector exposing 4 MCP tools: `inspect_binary_layout` (`PE`, `ELF`, `Mach-O`, `DEX`), `analyze_javascript_application` (JS/TS/Electron IPC & security findings), `inspect_managed_members` (Python AST & binary ASCII symbol indexing), and `rea_doctor`.
   - Hardened per `SPEC-0012` and `security-reviewer`:
     - Fail-closed default (`allow_simulation_fallback=False`): missing targets raise `ReaAdapterError`; corrupt/unrecognized binaries and Python `SyntaxError`s return `status="ERROR"` with `is_simulated=False` and diagnostic `warnings`.
     - Explicit opt-in simulation (`allow_simulation_fallback=True`) for isolated dry-runs.
     - Mandatory sensitive-file blocklist (`.env`, `.env.*`, `.session_secret`, `id_rsa`, `id_ed25519`, `.pem`, `.key`, `.pfx`, `.p12`) and optional `allowed_root` path containment.
     - Bounded symlink-safe JS traversal (skips `node_modules`, `.git`, `.venv`, `__pycache__`, `dist`, `build`; 5 MB per-file and 50-file caps; safe non-dict `package.json` validation).
     - ReDoS-safe regex filter validation (max length 128, nested-quantifier rejection) and honest `rea_doctor` `DEGRADED` / `HOST_POLLUTION_DETECTED` reporting.

---

## 2. System Architecture & Module Classification

```
[GitHub / HackerNews Signals]           [Holding Venture Workspaces]
             |                                       |
             v                                       v
+------------------------------+        +------------------------------+
| 1. Intelligence Pipeline     |        | GrowthDistributionUnit       |
| Scanner -> Research (7-st)   |        | ventures_growth.yaml         |
| -> Scorer v1 + Constitution  |        | EditorialBrandVoiceGate      |
| -> Roadmap + BriefGenerator  |        | Telegram Chef Approval Gate  |
+--------------+---------------+        | IG / YT Shorts / R2 / B2B    |
               |                        +------------------------------+
               v
+------------------------------+        +------------------------------+
| 2. Governed Execution        |        | 3. Capabilities & Security   |
| ExecutionAuthToken + Docker  |        | ReaMcpAdapter (fail-closed)  |
| Sandbox + RFC-022 Verifier   |        | PathContainment + Quality OS |
+------------------------------+        +------------------------------+
```

### Module Status Matrix (`HEAD = b184f9f` + Working Tree)
* **WORKING & TESTED (Production Grade)**:
  - `src/ape/intelligence/*` (`scanner`, `research`, `decision`, `roadmap`, `execution`, `leads`, `evidence`, `ablation`, `report.py`)
  - `src/ape/growth/*` (`db.py`, `registry.py`, `brand_voice_gate.py`, `telegram_gate.py`, `b2b_outreach.py`, `analytics.py`, `holding_report.py`, `worker.py`, `cli.py`, `adapters/*`)
  - `src/ape/business/units/growth.py`, `quarantine.py`, `web_agency.py`, `rd_unit.py`, `src/ape/business/brief_generator.py`
  - `src/ape/capabilities/*` (including hardened `rea_adapter.py` + `ReaAdapterError` exports)
  - `src/ape/pipeline/*`, `src/ape/quality/*`, `src/ape/security/*`, `src/ape/governance/*`, `src/ape/provenance/*`, `src/ape/replay/*`, `src/ape/tools/*`, `src/ape/store/*`
  - `scripts/check_import_boundaries.py`, `tools/security/path_containment_check.py`
* **QUARANTINED LEGACY SIMULATION (`SPEC-0012` / `SPEC-0017`)**:
  - `publishing_department`, `engineering_unit`, `marketing_department`, `qa_unit`, `research_department`, `execution_orchestrator`, `venture_launch_pipeline` (raise `SimulationQuarantinedError` unless `allow_legacy_simulation=True`).
* **PARTIAL / SCAFFOLD**:
  - `src/ape/integrations/*` (dual-mode `REAL` / `SIMULATED`), `src/ape/server/app.py`, `src/ape/fabric/*`, `src/ape/distributed/*`, `src/ape/marketplace/*`, `src/ape/factory/*`.
* **ISOLATED R&D LAB (`lab/`)**:
  - Strictly isolated from `src/ape/` via `scripts/check_import_boundaries.py` (0 violations).

---

## 3. Holding Ventures & Active Pipelines

1. **Venture #1 — ArchFrame Studio (`archframe`)**:
   - Domain: `https://afstudio.com.tr` · Workspace: `../emlak-ai-operasyon` · GA4: `G-MTB2VW4MGY`
   - Registered in `ventures_growth.yaml` (`youtube_shorts`, `instagram_reels`).
2. **Venture #2 — YachtFrame Studio (`yat_vitrin`)**:
   - Domain: `https://yachtframe-studio-3qp8.onrender.com` · Workspace: `../yat-vitrin-studio`
   - Registered in `ventures_growth.yaml` (`youtube_shorts`, `instagram_reels`).
3. **Venture #3 — Constitutional Candidate Evaluation (`2026-12-29`)**:
   - Dossier: `docs/units/003-venture-dossier/VENTURE_003_OPPORTUNITY_DOSSIER.md`
   - Live Evidence: `.build/research/venture_003_live_evidence.json`
   - Candidates evaluated:
     - **CatalogFrame Studio** (`dec_fd761dbb`, 56/100) — `VALIDATE_WITH_USERS` (**Selected Venture #3 candidate**; 7-day zero-capital validation required before full MVP build). Brief: `deliverables/ecommerce_product_photo_staging_studio/EXECUTIVE_BRIEF.md`.
     - **GeoFrame Watchdog** (`dec_bc033591`, 54/100) — `VALIDATE_WITH_USERS` (Secondary candidate). Brief: `deliverables/ai_search_visibility_and_technical_geo_monitor/EXECUTIVE_BRIEF.md`.
     - **SignLite** (`dec_df96bcd3`, 56/100) — Engine `VALIDATE_WITH_USERS`, Holding **`KILL`** (heavy OSS saturation + e-signature regulatory burden + zero core synergy). Brief: `deliverables/docusign_alternative_lightweight_e-signature/EXECUTIVE_BRIEF.md`.
4. **Legacy Revenue & Lead Assets**:
   - `ai-db-seeder` Lead #1 (`TASK-022` — `docs/leads/TASK-022_status.md`).
   - Revenue Unit 001 Gebze/Kocaeli real-estate inbound flow (`TASK-023` — `docs/units/001-emlak/`).
   - Social Ops Phase 0 research (`docs/social-ops/SMO-R1..R8`).

---

## 4. Verification Baseline (`2026-12-29`)

* **Linter (`ruff`)**: `.\.venv\Scripts\ruff.exe check src tests scripts tools lab scratch/evaluate_venture_003.py` -> **0 errors (`All checks passed!`)**.
* **Import Boundary Check (`scripts/check_import_boundaries.py`)**: **PASS (0 violations)**.
* **Test Suite (`pytest -m "not integration"`)**: **796 passed, 0 failed, 8 skipped, 15 deselected** (819 collected tests, `141.58s`). Includes the 3 `allow_legacy_simulation=True` opt-in updates in `tests/unit/runtime/test_runtime_replay_engine.py` matching commit `b184f9f` quarantine policy.
* **REA Adapter Tests (`tests/unit/capabilities/test_rea_adapter*.py`)**: **60 passed, 0 failed** (fail-closed `SPEC-0012`, path containment, secret blocklist, ReDoS guard, host-pollution detection).

---

## 5. Non-Negotiable Constitutional Guardrails

1. **`ERROR != UNKNOWN` (`SPEC-0012`)**: Network, parser, or adapter failures must never be silently converted into mock/fabricated signals or `status="SUCCESS"`.
2. **Fail-Closed Governance (`ORION-158`, `ORION-146`, `quarantine.py`)**: Unauthenticated execution, malformed evidence, unauthorized Telegram callbacks, and legacy mock KPI calls fail closed.
3. **Editorial Brand Voice (`editorial-brand-voice.md`)**: Zero emojis and zero AI clichés across brand copy, UI headings, social queues, and external outreach.
4. **Strict Path Containment & Secret Hygiene**: Never read/commit `.env`, `.session_secret`, `*.key`, `*.pem`; keep edits strictly within target repo boundaries.
5. **No Unauthorized External Actions (`GEMINI.md` Madde 2)**: Never run `git push`, publish external posts/messages, or spend funds without explicit Şef approval.
