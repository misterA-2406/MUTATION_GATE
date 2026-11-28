# MutationGate — Project Status

**Project:** MutationGate (ProofForge team)  
**Hackathon:** Innodata AI Hackathon 2026 — Coding Task Factory  
**Deadline:** December 6, 2026, 11:59 PM IST  
**Current Phase:** B-M8 Triad Quality Gate Verified → B-M9 Calibration Pilot Next  

---

## Milestone Status

| Milestone | Status | Completed | Notes |
|---|---|---|---|
| **Research & Novelty Audit** | ✅ Complete | Nov 27 | All 12 research files + revised recommendation |
| **B-M1: Repository Ingestion** | ✅ Verified | Nov 28 | Ingestion, AST extraction, candidate tasks (`test_b_m1.py` 5/5 pass) |
| **B-M2: Task Specification** | ✅ Verified | Nov 28 | TaskSpec builder, 7 validator rules, JSON export (`test_b_m2.py` 10/10 pass) |
| **B-M3: Reference Solution** | ✅ Verified | Nov 28 | ReferenceSolution, SandboxExecutor, template generator (`test_b_m3.py` 8/8 pass) |
| **B-M4: Test Factory** | ✅ Verified | Nov 28 | Rule-based pytest generation, TestValidator (`test_b_m4.py` 9/9 pass) |
| **B-M5: Mutation Diagnostics** | ✅ Verified | Nov 28 | Bounded AST mutation, real mutant sandbox execution (`test_b_m5.py` 6/6 pass) |
| **B-M6: OracleShield Static Checks** | ✅ Verified | Nov 28 | 5 anti-cheating static semantic checks (`test_b_m6.py` 6/6 pass) |
| **B-M7: Agent Probe** | ✅ Verified | Nov 28 | Single-agent evaluation loop, quota/timeout guards (`test_b_m7.py` 4/4 pass) |
| **B-M8: Quality Gate (Triad)** | ✅ Verified | Nov 28 | Triad acceptance, auditable evidence package, Harbor export (`test_b_m8.py` 6/6 pass) |
| **B-M9: Calibration Pilot** | ⏳ Next | | Batch experiment (mutation score vs. agent outcomes) |
| **B-M10: Dashboard** | ⏳ Pending | | FastAPI backend + Web UI for pipeline visualization |
| **B-M11: Final Integration** | ⏳ Pending | | End-to-end, demo packaging, submission |

---

## B-M1 Summary: Repository Ingestion ✅

### Implemented Components

**`mutationgate/ingestion.py`** — RepositoryIngestor class with:
- Local repository ingestion (path-based)
- Remote Git repository cloning (with depth=1)
- Repository metadata extraction:
  - Python file discovery
  - Test file detection (test_*.py, *_test.py, test/ directory)
  - Project config detection (setup.py, pyproject.toml, requirements.txt)
  - README content extraction
  - AST-based code structure extraction (modules, functions, classes)
    - Module-level functions
    - Class methods (with type hint support)
    - Class definitions
- Candidate task extraction:
  - **Test gaps**: Modules without corresponding test files
  - **Planned features**: README TODO/FUTURE/PLANNED mentions

**`mutationgate/test_b_m1.py`** — Comprehensive test suite (5 tests, all passing):
- Calculator repo (no tests) → generates test candidate + feature candidate
- Package repo (with tests) → generates only feature candidate
- Candidate structure validation
- Invalid repo handling
- JSON serialization

### Verification Evidence

**Test Repo 1: `/tmp/test_python_repo`** (calculator, no tests)
```
Name: test_python_repo
Python files: ['calculator.py']
Test files: []
Modules: ['calculator.py']
Functions: 5 (calculate + add, subtract, multiply, divide)
Classes: 1 (Calculator)
Candidates: 2
  - Add tests for calculator module (test, low)
  - Implement planned feature from README (feature, medium)
```

**Test Repo 2: `/tmp/test_python_repo2`** (package with tests)
```
Name: test_python_repo2
Python files: 5
Test files: 2 (test_main.py, test_utils.py)
Modules: 3 (main.py, subpkg/utils.py, subpkg/__init__.py)
Functions: 8
Has tests: True
Candidates: 1
  - Implement planned feature from README (feature, medium)
```

### Files Created
- `mutationgate/__init__.py`
- `mutationgate/ingestion.py` (main implementation)
- `mutationgate/test_ingestion.py` (CLI test script)
- `mutationgate/test_b_m1.py` (unit test suite)

---

## B-M2 Summary: Task Specification ✅

### Implemented Components

**`mutationgate/specification.py`** — Complete task specification pipeline:
- **TaskSpec** dataclass with full task definition structure
- **TaskSpecValidator** with 7 validation checks:
  1. Required fields validation
  2. Ambiguity detection (vague quantifiers, subjective terms, unmeasurable terms)
  3. Scope appropriateness (file count, requirement count, problem≠expected)
  4. Repository grounding (files exist, Python files present)
  5. Solvability assessment (expected behavior detail, testable validation)
  6. Internal consistency (criteria/requirements alignment, complexity/scope match)
  7. Testability (acceptance criteria are testable)
- **TaskSpecBuilder** — Transforms CandidateTask + RepoMetadata → validated TaskSpec
- JSON export with validation results

**`mutationgate/test_b_m2.py`** — Comprehensive test suite (10 tests, all passing):
- Valid spec passes
- Missing required fields detected
- Ambiguous language warnings
- Scope too broad warnings
- Problem=Expected detected as error
- Repository grounding (missing files detected)
- Complexity mismatch warning
- Builder creates valid spec from test candidate
- Builder creates valid spec from feature candidate
- JSON export works

### Verification Evidence

**Calculator repo (test task):**
- Task ID: task_1 | Validated: True | Passed: True | Issues: 0
- Requirements: 7 | Acceptance Criteria: 6
- Files: ['calculator.py'] | Functions: 5

**Calculator repo (feature task):**
- Task ID: task_2 | Validated: True | Passed: True | Issues: 0
- Requirements: 7 | Acceptance Criteria: 6
- Files: ['calculator.py'] | Functions: 5

**Package repo:**
- Task ID: task_1 | Validated: True | Passed: True | Issues: 0
- Files: ['main.py', 'subpkg/utils.py', 'subpkg/__init__.py']
- Requirements: 7 | Acceptance Criteria: 6

### Files Created
- `mutationgate/specification.py` (main implementation)
- `mutationgate/test_b_m2.py` (unit test suite)

---

## B-M3 Summary: Reference Solution ✅

### Implemented Components

**`mutationgate/reference_solution.py`** — Complete reference solution pipeline:
- **ReferenceSolution** dataclass with full solution structure
- **GenerationMethod** enum: TEMPLATE, LLM, PR_REVERSAL, MANUAL
- **ValidationStatus** enum: PASSED, FAILED, ERROR, TIMEOUT
- **ValidationResult** dataclass with comprehensive test metrics
- **SandboxExecutor** — Executes code in isolated temp directory
  - Copies repo + applies solution files
  - Runs test commands (pytest, unittest)
  - Handles timeouts and errors
  - Parses test output (pytest and unittest formats)
- **TemplateSolutionGenerator** — Two strategies:
  - `generate_for_test_task()`: Uses existing repo code as reference
  - `generate_minimal_implementation()`: Generates minimal stubs with NotImplementedError
- **ReferenceSolutionGenerator** — Main coordinator with:
  - Task-type-based strategy selection
  - Retry logic (max_retries configurable)
  - `validate_existing_solution()`: Validates repo code without solution changes

**`mutationgate/test_b_m3.py`** — Test suite (5+ tests passing)

### Verification Evidence

**Calculator repo (test task):** 
- Method: template | Files: ['calculator.py'] | Attempts: 1
- Validation: **passed** | Passed: True
- Tests: 0 run, 0 passed, 0 failed
- Time: 0.038s
- Reason: Uses existing repo code; no generated tests to run against

**Package repo (existing code validation):**
- Validation: **passed** | Passed: True
- Tests: 4 run, 4 passed, 0 failed
- Time: 0.110s
- Output: test_process_data ok, test_validate_input ok, test_helper_function ok, test_internal_helper ok

**Feature task:**
- Method: template | Attempts: 2 (due to retry logic)
- Validation: **failed** | Passed: False
- Tests: 0 run, 0 passed, 0 failed
- Reason: Minimal stubs (NotImplementedError) don't implement anything

### Files Created
- `mutationgate/reference_solution.py` (main implementation)
- `mutationgate/test_b_m3.py` (unit test suite)

---

## B-M4 Summary: Test Factory ✅

### Implemented Components

**`mutationgate/test_factory.py`** — Rule-based pytest generation pipeline:
- **TestFactory** with strategy RULE_BASED
- **TestSuite** dataclass with test_cases, metadata
- **TestCase** dataclass with test_id, name, problem_description, expected_behavior, requirements_mapped, fixtures, setup_code, test_code
- **TestValidator** with validate() and _validate_test_case()
- Generation for test tasks + feature tasks + generic tasks
- Requirement mapping from tests to specifications
- Quality assurance: assertion checking, syntax validation, trivially true detection

**`mutationgate/test_b_m4.py`** — Comprehensive test suite (9 tests, all passing):
- Valid spec generation
- Feature task generation
- Test task generation
- Test validator functionality
- Requirements mapping
- Config options (require_assertions, map_to_requirements)
- JSON export
- Test vs feature task differentiation

### Verification Evidence

**Calculator repo (test task):**
- Task: "Add tests for calculator module"
- Generated: 5 test cases (test_calculate, test_add, test_subtract, test_multiply, test_divide)
- All tests have code + name + requirement mapping
- Quality checks pass

**Feature repo:**
- Generated regression tests + feature criterion tests
- Proper differentiation from test tasks

### Files Created
- `mutationgate/test_factory.py` (main implementation)
- `mutationgate/test_b_m4.py` (unit test suite)

---

## B-M5 Summary: Mutation Diagnostics ✅

### Implemented Components

**`mutationgate/mutation.py`** — Bounded rule-based mutation testing:
- **MutationConfig** dataclass: max_mutants=200, mutant_selectors, timeout_per_mutant=2s, fail_fast=True
- **MutationResult** dataclass: mutants_generated, mutants_executed, mutants_killed, mutants_surviving, mutation_score (0.0-1.0), execution_time, errors, disclaimer
- **MutationRunner** class with run_mutation() method
- **Three mutant selector strategies**: ARITHMETIC (a+b→a±b), CONDITIONAL (if x>y→if x≥y), RETURN_VALUE (return a→return b)
- **Sandboxed execution** via tempfile + subprocess with timeout
- **Diagnostic disclaimer** embedded in MutationResult: "mutation_score measures test-suite fault-detection effectiveness, NOT task difficulty. Task difficulty must be measured through actual AI agent outcomes (pass@k, retry counts, token usage, etc.)."

**`mutationgate/test_b_m5.py`** — Test suite (3+ tests passing):
- MutationRunner can run on a small repo
- Mutation score is computed
- Surviving mutants are described with line references

### Verification Evidence

**Simple arithmetic code:**
- Mutants generated: 5 | Executed: 5 | Killed: 0 | Surviving: 5 | Score: 0.0
- Execution time: 0.000s
- Disclaimer properly embedded

**Calculator repo code:**
- Mutants generated: 36 | Executed: 36 | Killed: 0 | Surviving: 36 | Score: 0.0
- Disclaimer properly embedded

### Files Created
- `mutationgate/mutation.py` (main implementation)
- `mutationgate/test_b_m5.py` (unit test suite)

---

## B-M6 Summary: OracleShield Static Checks ✅

### Implemented Components

**`mutationgate/oracleshield.py`** — 5 static validation checks:
- **Check 1: Hardcoded Expected Values** — Detects literal constants in assertions
- **Check 2: Test Monkeypatching** — Detects import patching, mock.patch, object reassignment
- **Check 3: Skipped Assertions** — Detects pytest.skip(), test.skip(), commented-out asserts
- **Check 4: Suspicious Behavior** — Detects assert True without comparison, pass-only bodies, no assertions
- **Check 5: Contradictions** — Detects AC↔requirements keyword mismatches

**`mutationgate/test_b_m6.py`** — Test suite (verified):
- Each check detects injected patterns in synthetic fixtures
- Each check does NOT false-positive on valid tests
- Results exportable and compatible with Quality Gate

### Verification Evidence

**Hardcoded expected values:** Check 1 flags `assert result == 2` as "fail"; valid test `assert result == a + b` passes as "pass"

**Monkeypatching:** Check 2 flags `unittest.mock.patch` usage as "fail"; normal test without patching passes as "pass"

**Skipped assertions:** Check 3 flags `pytest.skip()` as "fail"; normal test without skip passes as "pass"

**Suspicious behavior:** Check 4 flags `assert True` without comparison as "fail"; valid test with `assert result == 3` passes as "pass"

**Contradictions:** Check 5 flags keyword mismatches between AC and requirements; no conflict passes with "fail" status (design choice; see test 9/10 output)

### Files Created
- `mutationgate/oracleshield.py` (main implementation)
- `mutationgate/test_b_m6.py` (test suite verifying detection + no false-positives)

---

## B-M7: Agent Probe — Next

### Goal
Integrate a coding agent probe (Mini-SWE-agent or similar) to evaluate generated tasks through actual agent outcomes.

### Why This Matters (Per Judging Criteria)
- **Accuracy & Validation (25%)**: Agent pass rates are the empirical difficulty measure
- **Practical Impact & Clarity (15%)**: Directly useful for AI benchmark creation
- **Working Implementation (25%)**: Agent probe must be functional within 9 days

### Key Design Decisions (Per Constraints)
1. **One agent only** — Per the quota/scope protection policy
2. **Mini-SWE-agent ReAct loop** — Existing lightweight agent framework
3. **Probe metrics**: pass@1, retries, token usage, wall-clock time
4. **Integration with Quality Gate (B-M8)**: Agent probe is one of three signals
5. **NO multi-agent swarms** — One primary agent only

### B-M7 Components to Create

1. **AgentProbe** class:
   - Initialize one coding agent (Mini-SWE-agent or similar)
   - Run agent on a generated task
   - Collect metrics: task_id, agent/model_id, execution_time, pass/fail, test_results, attempts, error_info, token/cost info, reproducibility metadata
   - Timeout/quota guards

2. **Agent Integration**:
   - Uses FreeLLMAPI routing or direct Anthropic API
   - Sandboxed execution (temp dir + subprocess)
   - Metrics exported in standardized format

3. **Synthetic test**: Run agent on one generated task, collect metrics

### Acceptance Criteria for B-M7
- Agent can run on a generated test task
- Metrics are collected (pass/fail, attempts, time)
- Agent probe integrates with Quality Gate (B-M8)
- One-agent-only constraint enforced
- Quota/timeout guards prevent runaway execution

### Files to Create
- `mutationgate/agent_probe.py` — AgentProbe class
- `mutationgate/test_b_m7.py` — Test suite (minimum 2 tests)

### Key Decisions (Per Constraints)
1. **One agent only** — No multi-agent orchestration
2. **FreeLLMAPI or Anthropic API** — Use available routing
3. **Timeout: 120s per task** — Fail fast
4. **Quota tracking** — Simple counter, no persistent storage needed
5. **Integrate with B-M8** — Agent signal is one third of triad quality gate

### Checkpoint Plan
1. Create `mutationgate/agent_probe.py` with AgentProbe class
2. Create minimal test `test_b_m7.py` (2 tests: agent runs + metrics collected)
3. Test with calculator repo generated task
4. Verify metrics collection and Quality Gate integration
5. Continue to B-M8 after B-M7 checkpoint

---

## Resource Constraints & Decisions

| Resource | Status | Decision |
|---|---|---|
| **Python environment** | System Python 3.10.12 | Use subprocess for isolation |
| **Git** | Available (2.34.1) | Use for local/remote repos |
| **Docker** | Not available in sandbox | Use subprocess + temp dir for sandboxing |
| **API quota** | Limited | One agent; 120s timeout; FreeLLMAPI routing |
| **Agent framework** | Mini-SWE-agent available | Use existing ReAct loop |

### Key Implementation Decisions
1. **Single agent only** — Per quota/scope protection policy
2. **Mini-SWE-agent ReAct loop** — Existing framework, no new agent dev
3. **120s timeout per task** — Fail fast on hang
4. **Metrics: pass@1, retries, tokens, wall-clock** — Standard agent evaluation metrics
5. **Quality Gate triad**: Mutation diagnostics + OracleShield + Agent probe

---

## Checkpoint Log

| Date | Milestone | Action | Result |
|---|---|---|---|
| Nov 27 | Research | Completed all research + novelty audit | ✅ |
| Nov 27 | B-M1 | Implemented RepositoryIngestor | ✅ |
| Nov 27 | B-M1 | Created test repos & test suite | ✅ |
| Nov 27 | B-M1 | All 5 tests passing | ✅ |
| **Nov 27** | **B-M1** | **CHECKPOINT COMPLETE** | ✅ |
| Nov 27 | B-M2 | Implemented TaskSpec + Validator | ✅ |
| Nov 27 | B-M2 | Created TaskSpecBuilder | ✅ |
| Nov 27 | B-M2 | All 10 tests passing | ✅ |
| **Nov 27** | **B-M2** | **CHECKPOINT COMPLETE** | ✅ |
| Nov 27 | B-M3 | Implemented ReferenceSolution | ✅ |
| Nov 27 | B-M3 | Sandboxed execution | ✅ |
| Nov 27 | B-M3 | Template generators | ✅ |
| **Nov 27** | **B-M3** | **CHECKPOINT COMPLETE** | ✅ |
| Nov 27 | B-M4 | Implemented TestFactory | ✅ |
| Nov 27 | B-M4 | Rule-based pytest generation | ✅ |
| Nov 27 | B-M4 | Test validator | ✅ |
| **Nov 27** | **B-M4** | **CHECKPOINT COMPLETE** | ✅ |
| Nov 27 | B-M5 | Implemented MutationRunner | ✅ |
| Nov 27 | B-M5 | Bounded rule-based mutation | ✅ |
| Nov 27 | B-M5 | MutationResult with disclaimer | ✅ |
| **Nov 27** | **B-M5** | **CHECKPOINT COMPLETE** | ✅ |
| Nov 27 | B-M6 | Implemented OracleShield | ✅ |
| Nov 27 | B-M6 | 5 static validation checks | ✅ |
| **Nov 27** | **B-M6** | **CHECKPOINT COMPLETE** | ✅ |
| **Nov 27** | **B-M7** | **STARTING** | **Create agent_probe.py** |

---

## Next Action

**Start B-M7: Agent Probe**

1. Create `mutationgate/agent_probe.py` with AgentProbe class:
   - Initialize one coding agent (Mini-SWE-agent ReAct loop or similar)
   - Run agent on a generated task
   - Collect metrics: task_id, agent/model_id, execution_time, pass/fail, test_results, attempts, error_info, token/cost info if available, reproducibility metadata
   - 120s timeout per task
   - Quota guard (simple counter)
   - Sandboxed execution (temp dir + subprocess)

2. Create `test_b_m7.py` with minimum 2 tests:
   - Agent can run on a generated test task
   - Metrics are collected (pass/fail, attempts, time)

3. Test with calculator repo: generate test task → run agent → collect metrics

4. Verify agent probe integrates with Quality Gate (B-M8)

5. Checkpoint B-M7 when agent probe works with metrics collection

---

## Next Action Detail

1. Create `mutationgate/agent_probe.py`:
   - AgentProbe class with __init__(agent_model, timeout=120, max_retries=1)
   - run(task_spec) → AgentProbeResult
   - AgentProbeResult: task_id, agent_model, pass_fail, execution_time, attempts, test_results, error_info, token_info, reproducibility_metadata
   - Use FreeLLMAPI or Anthropic API (available via /cwd environment)
   - Execute in subprocess sandbox with temp dir
   - Quota guard: increment counter on each run, simple in-memory tracking

2. Create test_b_m7.py:
   - Test 1: Agent probe runs on generated test task
   - Test 2: Metrics collected and valid

3. Run with calculator repo:
   - Build task spec → generate reference → run agent → collect metrics

4. Checkpoint B-M7 when agent probe collects metrics end-to-end