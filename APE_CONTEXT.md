# APE (Autonomous Product Engineer) — Canonical System Context (v2)

**Last Updated**: 2026-10-29  
**Authoritative Git Commit**: `56976ff` (`main`)  
**Governance Standard**: `GEMINI.md` v2 (2026-10-29 — Direct Şef → Antigravity Hierarchy)  
**Target Audience**: Antigravity, Isolated Worker Subagents (`hermes.exe`), and Human Operators (Şef).  
**Purpose**: Single source of truth for the current architecture, capabilities, governance rules, revenue/lead pipelines, and roadmap of APE.

---

## 🏛️ 0. Governance & Operating Model (`GEMINI.md` v2)

As of **2026-10-29 (`GEMINI.md` v2)**, the intermediary ChatGPT orchestrator layer has been permanently retired:

* **ŞEF (User — Sole Decision Maker)**:
  - Project owner and final authority. Intervenes only on high-leverage decisions (merges/pushes to `main`, rewriting working kernel baselines, spending money/paid APIs, external outreach/publishing, real-money financial actions).
* **ANTIGRAVITY (Orchestrator + Implementer + Quality Guardian)**:
  - Directly receives 1-sentence goals from Şef, plans, executes in isolated branches/worktrees when needed, verifies (`pytest` + `ruff` + `path_containment_check`), and reports using the mandatory 4-part Turkish engineering format.
* **HERMES (`hermes.exe` — Optional Worker Agent)**:
  - Invoked by Antigravity only when parallel isolated worktree execution is advantageous; guarded by wrapper-level path containment (`tools/security/path_containment_check.py`).

---

## 🚀 1. What APE Is Today (Working & Verified Capabilities)

APE is an **Autonomous Digital Holding, Product Engineering Engine, and Agent Factory** (`APE Holding`, `VentureEngine`, `AgentFactoryEngine`, `Quality OS`, `LeadFinderEngine`) that transforms raw market signals into researched opportunities, constitutional build/no-build decisions, sandboxed software artifacts, verified B2B leads, and revenue-generating business units.

### Core Pipeline (`src/ape/`)
1. **Market Opportunity Scanner (`src/ape/intelligence/scanner/`)**
   - Multi-source signal ingestion from **GitHub**, **HackerNews**, and **Reddit** (`multi_source.py`).
   - Deterministic pain-signal filtering (`pain_filter.py` — `SPEC-0006` compliant).
   - Opportunity clustering and structural scoring (`clustering.py`, `opportunity_scorer.py`).
   - Strict adapter failure isolation (`SPEC-0012`: `ERROR != UNKNOWN`; network/adapter errors raise `AdapterError` or degrade explicitly without fabricating mock scores).
   - Scan persistence to `.build/scans/scan_<id>.json` with historical trend analytics (`src/ape/analytics/trend.py`).

2. **Autonomous Research Engine (`src/ape/intelligence/research/`)**
   - Generates structured research queries (`planner.py`).
   - Executes live public signals retrieval (`collector.py` — GitHub Repositories, GitHub Issues, HN Algolia, Reddit public JSON) with zero-fabrication guarantees.
   - Synthesizes competitor landscapes, pain points, and market gaps (`synthesizer.py`, `dossier.py`).
   - Evaluates evidence sufficiency, diversity, and counterfactual/ablation robustness (`src/ape/intelligence/evidence/`, `src/ape/intelligence/ablation/`, `src/ape/calibration/`).

3. **Constitutional Decision Engine (`src/ape/intelligence/decision/`)**
   - Multi-dimensional scoring across Demand, Competition, Build Complexity, Evidence Sufficiency, and Monetization (`scorer.py`).
   - Enforces hard constitutional gates (`constitution.py`):
     - **Demand Minimum Gate (`APE-POLICY-OBS-001` / TASK-016)**: Forces `VALIDATE_WITH_USERS` when `demand < 40.0` instead of permitting blind `BUILD_MVP` execution.
     - **Competition Saturation Gate (`SPEC-0013` / `RFC-013` / TASK-017)**: Forces `VALIDATE_WITH_USERS` when `competition < 30.0` (high incumbent saturation).
     - **Evidence Sufficiency & Integrity Gates (`ORION-158`)**: Rejects empty/malformed evidence items fail-closed (`ERROR_INSUFFICIENT_EVIDENCE`).
   - Emits deterministic decisions: `BUILD_MVP`, `VALIDATE_WITH_USERS`, `DEEPEN_RESEARCH`, or `KILL`, sealed with cryptographic provenance (`src/ape/provenance/signer.py`).

4. **Roadmap, Specification & Executive Brief Synthesis (`src/ape/intelligence/roadmap/`, `src/ape/business/brief_generator.py`)**
   - Generates structured product specifications (`ProductSpec`), milestones, and sprint tasks (`generator.py`).
   - Synthesizes deterministic, Turkish/English markdown Executive Briefs (`BriefGenerator`, CLI: `ape brief`, `ape run`) with full provenance and zero fabricated metrics.

5. **Governed Sandbox Execution & Deliverable Verifier (`src/ape/intelligence/execution/`, `src/ape/pipeline/stages/verification_stage.py`)**
   - **Human Authorization Boundary (`ORION-GOV-DEV-002` / `ORION-146`)**: Execution requires an HMAC-SHA256 signed `ExecutionAuthToken` (`src/ape/security/auth_token.py`).
   - **Docker Sandbox (`executor.py`, `ORION-148`)**: Executes untrusted generated code inside an isolated container (`--network none`, `--read-only`, `--memory 512m`, `--cpus 1.0`, `--pids-limit 64`) supporting both native Docker and WSL2 Debian Docker CE.
   - **Deliverable Verifier (`verifier.py`, `RFC-022` / TASK-014 / TASK-015)**: Enforces path traversal protection, file existence, non-zero byte size (`> 0 bytes`), JSON syntax validity (`json.loads`), and custom validation hooks (`VerificationStage` reports granular failure diagnostics).

6. **Lead Finder Engine (`src/ape/intelligence/leads/`)**
   - Discovers high-intent B2B/developer leads from live GitHub Issues (`finder.py`, CLI: `ape find-leads <deliverable.json>`).
   - Filters out official/organization self-accounts (`_is_official_account`, TASK-010), supports round-trip deliverable serialization (`from_dict`/`load_deliverable`, TASK-011), and generates problem-specific outreach drafts (`PERSONALIZATION_TEMPLATES`, TASK-012).

7. **Quality OS & Security Containment (`src/ape/quality/`, `tools/security/`)**
   - Automated quality gate runner (`QualityRunner`) executing `RuffValidator`, `PytestValidator`, `SecurityValidator`, `ArchitectureValidator`, and `PathContainmentValidator` (`src/ape/quality/validators/path_containment_validator.py`).
   - Standalone Git worktree containment guard (`tools/security/path_containment_check.py`) ensuring worker agents never modify files outside their designated `--allowed-prefix`.
   - Resource budget enforcement (`SPEC-0019` / `ORION-159`: `src/ape/pipeline/resource_budget.py`) capping stage wall-clock time, API calls, and token usage.

---

## 🏗️ 2. System Architecture & Module Classification

```
[GitHub / HN / Reddit Signals]
       │
       ▼
┌──────────────────────────────┐
│ 1. Opportunity Scanner       │ (multi_source, pain_filter, clustering)
└──────────────┬───────────────┘
               │ OpportunityCandidate (.build/scans/)
               ▼
┌──────────────────────────────┐
│ 2. Research Engine           │ (planner, collector, synthesizer, evidence)
└──────────────┬───────────────┘
               │ ResearchDossier
               ▼
┌──────────────────────────────┐
│ 3. Decision Engine           │ (scorer, constitution: Demand>=40, Comp>=30)
└──────────────┬───────────────┘
               │ DecisionReport (BUILD_MVP | VALIDATE_WITH_USERS | KILL)
               ▼
┌──────────────────────────────┐
│ 4. Roadmap & Brief Generator │ (ProductSpec, BriefGenerator -> EXECUTIVE_BRIEF.md)
└──────────────┬───────────────┘
               │
       ┌───────┴───────────────────────────┐
       ▼                                   ▼
┌──────────────────────────────┐    ┌──────────────────────────────┐
│ 5A. Governed Execution       │    │ 5B. LeadFinder & Revenue Ops │
│ (ExecutionAuthToken + Docker │    │ (ape find-leads, Outreach    │
│  Sandbox + RFC-022 Verifier) │    │  Proofs, Revenue Units 001+) │
└──────────────────────────────┘    └──────────────────────────────┘
```

### Module Status Matrix (`HEAD = 56976ff`)
* **WORKING & TESTED (Production Grade)**:
  - `src/ape/intelligence/*` (`scanner`, `research`, `decision`, `roadmap`, `execution`, `leads`, `evidence`, `ablation`, `report.py`)
  - `src/ape/pipeline/*` (`runner.py`, `resource_budget.py`, all 16 stages in `stages/`)
  - `src/ape/quality/*` (`runner.py`, `ruff`, `pytest`, `security`, `architecture`, `path_containment_validator`)
  - `src/ape/security/*`, `src/ape/governance/*`, `src/ape/provenance/*`, `src/ape/replay/*`
  - `src/ape/capabilities/*`, `src/ape/tools/*`, `src/ape/store/*` (SQLite WAL state/artifact store)
  - `src/ape/business/brief_generator.py`, `scripts/check_import_boundaries.py`, `tools/security/path_containment_check.py`
* **PARTIAL / ARCHITECTURAL SCAFFOLD (Simulation-Backed)**:
  - `src/ape/business/orchestrator.py` & `src/ape/business/units/*` (`EngineeringDepartment`, `PublishingDepartment`, etc. generate deterministic simulation bundles; `PublishingDepartment` simulates `initial_revenue = 27.0` unless wired to live payment/deployment providers).
  - `src/ape/integrations/*` (`github.py`, `jira.py`, `slack.py` run in dual mode: `REAL` when credentials exist, `SIMULATED` dry-run otherwise).
  - `src/ape/fabric/*`, `src/ape/distributed/*`, `src/ape/marketplace/*`, `src/ape/factory/*`, `src/ape/server/*` (functional local scaffolds with partially simulated telemetry endpoints in `server/app.py`).
* **ISOLATED R&D LAB (`lab/`)**:
  - Strictly separated from `src/ape/` via `scripts/check_import_boundaries.py` (0 violations). Contains calibration evaluation suites (`lab/calibration/`) and user demand validation experiments (`lab/validation/`).

---

## 💼 3. Active Revenue & Outreach Pipelines (As of `56976ff`)

1. **Developer Tooling Lead Outreach (`TASK-021` & `TASK-022` — `ai-db-seeder`)**:
   - **Asset**: `deliverables/leads_ai_db_seeder.json` & `docs/leads/leads_ai_db_seeder_20260921.json` (18 leads analyzed; 90-day freshness audit completed in `docs/leads/TASK-022_status.md`).
   - **Ready Action**: **Lead #1 (`ONEARMY/community-platform#4889`)** has a verified open question asking for Snaplet alternatives (`mariojsnunes`, Aug 22, 2026) and a complete proof package (`docs/leads/proof/01/`). Ready for Şef's manual 1-click GitHub comment submission.

2. **Revenue Unit 001 — Gebze/Kocaeli Real Estate Inbound Engine (`TASK-023`)**:
   - **Asset**: `docs/units/001-emlak/` (`portfoy_akisi.md`, `emsal_tablosu_sablonu.md`, `olcum_tablosu.md`, and static web app `docs/units/001-emlak/web/index.html`, `style.css`, `app.js`) + `deliverables/gebze_kocaeli_emlak_ai_sanal_staging/EXECUTIVE_BRIEF.md`.
   - **Ready Action**: Configure 3 operational variables (`[Şef Yetki Belge No]`, `window.CONFIG.WEBHOOK_URL`, and 5–10 real Gebze land registry comparables) and deploy static landing page.

3. **Social Media Operations Phase 0 (`docs/social-ops/SMO-R1..R8`)**:
   - **Asset**: Untracked research & live PoC in `docs/social-ops/` and `scratch/`.
   - **Finding**: Buffer Free GraphQL API (`https://api.buffer.com`) verified live with real mutation (`createIdea`); X/Twitter write access blocked on Free API tier; Postiz MCP evaluated as top self-hosted multi-platform alternative (`SMO-R7_postiz_mcp.md`).

---

## 🧪 4. Verification Baseline & Known Host Caveats

* **Linter (`ruff`)**:
  - `.\.venv\Scripts\ruff.exe check src tests scripts tools lab` → **0 errors (`All checks passed!`)**.
* **Import Boundary Check**:
  - `.\.venv\Scripts\python.exe scripts\check_import_boundaries.py` → **PASS (0 violations)**.
* **Test Suite (`pytest`)**:
  - Offline suite (`pytest -m "not integration"`) passes with **0 failures** (**714 passed, 8 skipped, 15 deselected** out of 737 collected tests).
  - **Host Environment Note (WSL2 / Docker Desktop)**: If the Windows host's WSL2 service (`wslservice`) or Docker Desktop daemon is hung, `DockerSandboxExecutor.get_docker_prefix()` (`src/ape/intelligence/execution/executor.py`) will hit 5–10s subprocess timeouts per call unless WSL is restarted (`wsl --shutdown`) or mocked in unit tests.

---

## 🛡️ 5. Non-Negotiable Constitutional Guardrails

1. **`ERROR != UNKNOWN` (`SPEC-0012`)**: Network or API failures must never be silently converted into mock/fabricated market signals or fake LLM outputs.
2. **Fail-Closed Governance (`ORION-158`, `ORION-146`)**: Unauthenticated execution requests or malformed evidence payloads must immediately halt pipeline progression.
3. **Strict Path Containment**: Worker agents must never touch files outside their assigned target directories.
4. **No Unauthorized External Actions (`GEMINI.md` Madde 2)**: Never run `git push`, send external messages/comments, or spend funds without explicit approval from Şef.
