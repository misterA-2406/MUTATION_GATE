# MutationGate — Frontend Architecture & Page-by-Page Design Specification

**Implementation:** [mutationgate/workbench_ui.py](mutationgate/workbench_ui.py)  
**Backend Integration:** [mutationgate/api.py](mutationgate/api.py)  
**Delivery Model:** Single-Page Application (SPA) served by FastAPI at `GET /` with zero build-step overhead, real-time REST integration, and responsive desktop/tablet/mobile layouts.

---

## 1. Core Product Identity & Visual Design System

MutationGate is designed as a **Developer Verification Workbench**—combining the hierarchy of a modern IDE, the signal clarity of an engineering observability platform, and the auditability of a software verification lab.

### Color & Surface Tokens (`:root[data-theme="dark" | "light"]`)
* **Canvas & Surfaces (Dark Mode Default):**
  * `--bg-canvas`: `#090B10` (Deep graphite background)
  * `--bg-surface`: `#11141C` (Layered charcoal cards/panels)
  * `--bg-elevated`: `#161B26` (Interactive controls & hover states)
  * `--bg-inset`: `#0C0F16` (Code blocks, metric tiles, timelines)
  * `--border-subtle`: `#232938` | `--border-strong`: `#323B4F`
* **Semantic Accents:**
  * Primary Action / Focus: `--accent-cyan` (`#22D3EE` dark / `#0891B2` light)
  * Secondary Tagging: `--accent-violet` (`#8B5CF6` dark / `#7C3AED` light)
  * Success (`ACCEPTED` / `PASS` / `killed`): `--status-emerald` (`#10B981`)
  * Failure (`REJECTED` / `FAIL` / `survived`): `--status-crimson` (`#F43F5E`)
  * Warning (`NEEDS RE-EVALUATION` / `timed_out` / `FLAGGED`): `--status-amber` (`#F59E0B`)
* **Typography & Geometry:**
  * UI Font: `Inter` (`sans-serif`)
  * Code / Telemetry Font: `JetBrains Mono` (`monospace`)
  * Corner Radius: `10px` (`.surface`), `8px` (`.surface-inset`, buttons, inputs), `6px` (`.badge`)
  * Theme persistence via `localStorage` (`mg_theme`).

---

## 2. Global Application Shell

### Top Bar
* **Brand & Identity:** `Ω MutationGate` + `Triad Quality Gate` badge.
* **Active Workspace Indicator:** `#topWorkspaceName` updates dynamically with the currently ingested repository name.
* **Live Backend Connectivity:** `#backendStatusBadge` polls `GET /api/health` and displays `Backend: Online` (emerald) or `Offline` (crimson).
* **OracleShield Indicator:** `#oracleStatusBadge` (`OracleShield: Active`).
* **Command Palette Trigger:** Opens the `Ctrl+K` modal (`#cmdPalette`).
* **Theme Toggle:** Switches `data-theme` between `dark` and `light`.

### Collapsible Navigation Sidebar (`#appSidebar` & `#mobileNavDrawer`)
* Desktop/Tablet: Collapsible sidebar (`224px` expanded → `64px` `.sidebar-collapsed`).
* Mobile (`< 768px`): Slide-over navigation drawer (`#mobileNavDrawer`).
* **9 Primary Views:**
  1. `01 Command Centre` (`#view-overview`)
  2. `02 Repo Intelligence` (`#view-repositories`)
  3. `03 Task Studio` (`#view-factory`)
  4. `04 Adaptive Triad` (`#view-gate`)
  5. `05 Harbor Centre` (`#view-harbor`)
  6. `06 Mutation Explorer` (`#view-mutations`)
  7. `07 Evidence Vault` (`#view-vault`)
  8. `08 Calibration Lab` (`#view-calibration`)
  9. `09 Settings` (`#view-settings`, includes optional `API Token` input for `X-MutationGate-Token`)

---

## 3. Page-by-Page Breakdown

### Page 1: Overview Command Centre (`#view-overview`)
* **Purpose:** Live operational snapshot aggregated strictly from backend session state (`GET /api/workspace/summary`). Zero fabricated metrics.
* **Components:**
  * **5 KPI Tiles:** `Repositories Analyzed` (`#ovRepos`), `Candidates Generated` (`#ovCandidates`), `Accepted Tasks` (`#ovAccepted`), `Rejected Tasks` (`#ovRejected`), `Flagged Tasks` (`#ovFlagged`).
  * **Recent Repositories (`#ovRecentRepos`):** Lists ingested repos with module count, function count, and candidate task count.
  * **Recent Evaluations & Attention Queue (`#ovRecentEvals`):** Lists recent `task_id (vN)` evaluations with mutation score and `ACCEPTED`/`REJECTED` badge.
  * **Quick Actions:** `Ingest Repository` → Repositories view; `Open Task Studio` → Task Factory view.

### Page 2: Repository Intelligence (`#view-repositories`)
* **Purpose:** AST-grounded repository analysis, test-gap discovery, and source-code inspection.
* **API Connections:** `POST /api/ingest`, `GET /api/repo/file`.
* **Components:**
  * **Ingestion Bar:** Preset selector (`preset_calculator`, `preset_package`) or custom local path / Git URL (`#customRepoPath`), plus `Parse Repo` button.
  * **AST Summary Strip (`#ingestStats`):** Modules, Functions, Candidates, and Test Coverage (`Present` vs `Test Gaps`).
  * **Files & AST Symbols (`#repoFileTree` + `#repoProvenance`):** Clickable list of Python files tagged `src` or `test`, plus repository path, class count, and function count.
  * **Candidate Tasks (`#candidateList`):** Shows extracted candidates with `task_type`, concrete description, `lifecycle_stage` (`generated`), and `files_involved`. Clicking a candidate loads its spec into Task Factory and previews its originating source file.
  * **Source Preview (`#repoSourcePreview`):** Safely fetches and displays real file contents via `GET /api/repo/file` (path-traversal protected on the backend).

### Page 3: Task Engineering Studio (`#view-factory`)
* **Purpose:** Multi-panel editor for authoring and repairing task specifications, reference solutions, and pytest suites.
* **API Connections:** `POST /api/quality-gate/evaluate`.
* **Components:**
  * **Specification Panel:**
    * Task Title / Problem Statement (`#taskTitle`)
    * Versioned Task ID (`#taskIdInput`) — keeps a stable ID across edits so re-evaluations increment `evaluation_version`
    * Min Mutation Score (`#minScore`) with tooltip explaining fault-detection threshold
    * Requirements (`#requirementsInput`), Acceptance Criteria (`#acceptanceCriteriaInput`), and read-only Repository Context (`#repoContextInput`)
  * **Split Code Editors (2-column on desktop, stacked on mobile):**
    * Reference Solution (`#solutionCode`, `solution.py`)
    * Synthesized Test Suite (`#testCode`, `test_solution.py`)
  * **Repair & Dirty-State Guard (`markTaskDirty`):** Any edit to title, requirements, acceptance criteria, solution, or tests marks `needsReevaluation = true`, sets the Gate badge to `NEEDS RE-EVALUATION`, and disables Harbor export until a new evaluation passes.
  * **Toolbar Actions:** `Load Sample Task`, `Copy Solution & Tests`, `Evaluate Triad Quality Gate`.

### Page 4: Triad Quality Gate & Diagnostics Lab (`#view-gate`)
* **Purpose:** Visual and analytical centerpiece displaying the 9-stage Verification Timeline, overall verdict, and three independently inspectable diagnostic panels.
* **Components:**
  * **Decision Banner (`#decisionBadge`):** Prominently shows `AWAITING EVALUATION`, `NEEDS RE-EVALUATION`, `ACCEPTED (vN)`, or `REJECTED (vN)`.
  * **Verification Pipeline Timeline (`#verificationTimeline`):** 9-stage status tracker (`01 Ingestion` → `02 Task Spec` → `03 Ref Solution` → `04 Test Synthesis` → `05 Mutation` → `06 OracleShield` → `07 Agent Probe` → `08 Decision` → `09 Export`) reflecting real pass/fail/pending status.
  * **Diagnostics Summary Banner (`#diagnosticsLog`):** Lists exact rejection reasons or acceptance confirmation.
  * **Panel A — Mutation Diagnostics (`#mutantDetailList`):**
    * Displays `mutation_score` and `mutants_killed / mutants_executed`.
    * Lists every individual mutant (`#mutant_id`, status `KILLED` / `SURVIVED` / `TIMED_OUT` / `ERROR`, line number, selector type, and `- original_line` / `+ mutated_line` diff).
  * **Panel B — OracleShield (`#oracleDetailList`):**
    * Displays `rules passed / 5`.
    * Lists each of the 5 static AST rules (`Hardcoded Expected Values`, `Test Monkeypatching`, `Skipped Assertions`, `Suspicious Test Behavior`, `Contradictions with Requirements`) with status, evidence, and AST findings (`category`, `file:line`, `ast_node`, `detail`, `snippet`).
  * **Panel C — Agent Probe (`#agentProbeLogs`):**
    * Displays `pass_fail` outcome, execution time, and estimated tokens.
    * Shows raw sandbox `pytest` output / error traceback.
  * **Export Bar:**
    * `Harbor Task JSON` (`#btnDownloadHarbor`) — strictly disabled unless `decision === "ACCEPTED"` and `harbor_validation.valid === true` and `!needsReevaluation`.
    * `Evidence Package` (`#btnDownloadEvidence`) — downloads the full `evidence_package_<task_id>_v<N>.json`.

### Page 5: Empirical Calibration Lab (`#view-calibration`)
* **Purpose:** Research-oriented experiment interface for inspecting mutation score vs. agent outcome without statistical overclaiming.
* **API Connections:** `GET /api/calibration/summary`, `GET /api/calibration/chart`.
* **Components:**
  * **Statistical Status Badge (`#readoutPearson`):** Displays `n=5 | r = N/A (constant outcome)` when binary outcomes have zero variance, or `n=N | r = X.XX` when valid.
  * **Calibration Scatter Plot (`#calibrationImg`):** Live PNG rendered by Matplotlib from `CalibrationRunner`.
  * **Statistical Limitations Box (`#calibrationLimitations`):** Explicitly surfaces small sample size (`n=5`) and constant binary outcome (`y_variance=0.0`) warnings.
  * **Experiment Dataset Table (`#calibrationTableBody`):** Lists `task_id`, `domain`, `difficulty`, `mutation_score`, `agent_passed`, and `agent_time`.

### Page 6: Evidence Vault (`#view-vault`)
* **Purpose:** Auditable browser of all evaluation artifacts generated during the session.
* **API Connections:** `GET /api/evidence/vault`.
* **Components:**
  * Chronological list of every evaluation version (`task_id`, `vN`, `ACCEPTED`/`REJECTED` badge, mutation score, mutant count, OracleShield findings count, Agent Probe status).
  * One-click `Copy Evidence JSON` button (`copyJson`) linked directly to the generating evaluation payload.

### Page 7: Settings (`#view-settings`)
* **Purpose:** Configures Triad Quality Gate strictness and local workbench state.
* **Components:**
  * `Strict OracleShield Mode` (`#settingStrictOracle`) — passed as `strict_oracle` to `/api/quality-gate/evaluate`.
  * `Require Agent Probe Pass` (`#settingRequireAgent`) — passed as `require_agent_pass` to `/api/quality-gate/evaluate`.
  * `Reset Workbench` (`confirmResetState`) — requires explicit browser confirmation (`confirm(...)`) before resetting editor drafts and clearing active gate results.

---

## 4. Cross-Cutting UX & Keyboard Interactions

* **Command Palette (`Ctrl+K` / `Esc`):** Instant fuzzy-filtered navigation across all views (`Go to Overview`, `Repositories`, `Task Factory`, `Quality Gate`, `Calibration Lab`, `Evidence Vault`) and actions (`Evaluate Triad Quality Gate`, `Parse Selected Repository`, `Toggle Light/Dark Theme`).
* **Toast Notifications (`#toastContainer`):** Non-blocking status feedback for ingestion, evaluation, clipboard copy, and errors.
* **Copy-to-Clipboard:** Available for solution/test code in Task Studio and full evaluation JSON in Evidence Vault.
* **Responsive Breakpoints:**
  * **Desktop (`lg:`):** Persistent collapsible sidebar + multi-column split editors and 3-column Triad Diagnostics grid.
  * **Tablet (`md:`):** Collapsible sidebar + 2-column / adaptive grids.
  * **Mobile (`< 768px`):** Slide-over drawer navigation + stacked single-column cards and editors.
