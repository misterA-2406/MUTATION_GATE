# MutationGate — Design System & Product Experience Specification

**Product:** MutationGate  
**Team:** ProofForge  
**Category:** AI Coding Task Factory & Adaptive Triad Verification Platform  
**Core Message:** *"Don't just generate coding tasks. Prove they are worth solving."*  
**Demo Tagline:** *"From real repositories to independently verifiable coding challenges."*

---

## 1. Product Identity & Design Philosophy

MutationGate is an **AI engineering verification workbench** — not a generic SaaS dashboard. Its interface combines:
- **IDE precision** (split-pane code/patch/test inspection, monospace line numbers, unified/side-by-side diffs)
- **Observability clarity** (pipeline dependency graph, live job telemetry, structured logs)
- **Security analysis rigor** (AST rule findings, SHA-256 provenance, explicit Evidence vs. Live mode separation)
- **Research honesty** (statistical sample size disclosures, explicit limitations on naive baseline vs. live LLM evaluation)

Every UI element must serve a concrete engineering or verification task. Decorative gradients, neon glow overload, generic glassmorphism, giant empty KPI cards, and fake "AI thinking" animations are strictly prohibited.

---

## 2. Color Palette & Semantic Tokens

MutationGate defaults to **Deep Graphite Dark** and supports a **High-Contrast Light** theme via `:root[data-theme="dark" | "light"]`.

### Dark Theme (Primary)
| Token | Hex / Value | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#090B10` | App canvas with subtle 20px dot grid (`rgba(148,163,184,0.05)`) |
| `--bg-surface` | `#11141C` | Primary cards, sidebar, panels |
| `--bg-elevated` | `#161B26` | Interactive controls, hover surfaces, table headers |
| `--bg-inset` | `#0C0F16` | Code editors, log consoles, nested wells |
| `--bg-glass` | `rgba(17, 20, 28, 0.88)` | Sticky topbar (`backdrop-filter: blur(10px)`) |
| `--border-subtle` | `#222836` | Default 1px hairline borders |
| `--border-strong` | `#323B4F` | Focused containers, hero cards, modals |
| `--text-primary` | `#F1F5F9` | Headings, primary code, key metrics |
| `--text-secondary` | `#94A3B8` | Descriptions, metadata labels |
| `--text-muted` | `#64748B` | Line numbers, timestamps, secondary hints |

### Light Theme
| Token | Hex / Value | Usage |
| :--- | :--- | :--- |
| `--bg-canvas` | `#F4F6FA` | App canvas |
| `--bg-surface` | `#FFFFFF` | Primary cards & sidebar |
| `--bg-elevated` | `#F8FAFC` | Interactive controls & headers |
| `--bg-inset` | `#F1F5F9` | Code wells & console logs |
| `--border-subtle` | `#E2E8F0` | Hairline borders |
| `--border-strong` | `#CBD5E1` | Elevated borders |
| `--text-primary` | `#0F172A` | Primary text |
| `--text-secondary` | `#475569` | Secondary text |
| `--text-muted` | `#64748B` | Muted metadata |

### Accent & Verification Status Tokens
| Role | Dark | Light | Meaning |
| :--- | :--- | :--- | :--- |
| **Cyan** (`--accent-cyan`) | `#22D3EE` | `#0891B2` | Primary actions, active navigation, Live Mode, Signal 1 |
| **Violet** (`--accent-violet`) | `#8B5CF6` | `#7C3AED` | Adaptive Triad identity, Signal 2/3 accents, Evidence Mode |
| **Emerald** (`--status-emerald`) | `#10B981` | `#059669` | `ACCEPTED`, `KILLED` mutant, Oracle `1.0`, `PASS` |
| **Crimson** (`--status-crimson`) | `#F43F5E` | `#E11D48` | `REJECTED`, `SURVIVED` mutant, Hard fail, `ERROR` |
| **Amber** (`--status-amber`) | `#F59E0B` | `#D97706` | `FLAGGED`, `TIMEOUT`, `NEEDS RE-EVALUATION`, statistical caveats |

---

## 3. Typography

- **UI Sans:** `'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif`
- **Code & Telemetry Mono:** `'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`
- **Numeric Discipline:** All counters, scores, timestamps, hashes, and table metrics use `font-variant-numeric: tabular-nums`.

| Scale | Size | Weight | Usage |
| :--- | :--- | :--- | :--- |
| Page Title (`h1`) | `18px` | `700` | View header title |
| Section Title (`h2`) | `13px–14px` | `600` | Card/panel headers |
| KPI Value | `22px–24px` | `700` | Command Centre summary numbers |
| Body / Nav | `13px` | `400–500` | Standard UI copy and sidebar items |
| Dense Control / Code | `12px` | `400–500` | Editors, tables, buttons, diffs |
| Micro Label / Badge | `11px` | `600` | Status pills, field labels, timestamps |

---

## 4. Spacing, Layout & Grid Rules

- **Base Unit:** `4px` (`4, 8, 12, 16, 20, 24px`).
- **App Shell:**
  - Sticky Topbar (`56px` height) with brand, active repo/commit pill, **Live vs. Evidence Mode switcher**, **"Start Judge Demo"** button, `Ctrl+K` Command Palette, Health/Docker/Harbor status, and Theme toggle.
  - Persistent Left Sidebar (`228px` expanded, `64px` collapsed) with 9 numbered views (`01`–`09`) and `Harbor 0.25.0` format metadata.
  - Fluid Main Workspace (`max-width: 1600px`, `20px 24px` padding on desktop, `14px` on mobile).
- **Split-Pane IDE Layout (Task Engineering Studio):** Left file/task selector rail + center specification & patch/source viewer + right feature/regression test & execution output pane.

---

## 5. Border, Radius & Elevation System

- **Borders:** `1px solid var(--border-subtle)` for standard surfaces; `1px solid var(--border-strong)` for hero/active cards and modals.
- **Radii:**
  - `6px` — Badges, `<kbd>` chips, mutant cells, inline code tags
  - `8px` — Buttons, inputs, inset code wells, timeline nodes
  - `10px` — Standard cards and panels (`.surface`)
  - `12px` — Hero banners, modals, Judge Demo spotlight (`.surface-hero`)
- **Shadows:** Subtle 3-tier elevation (`--elev-1`, `--elev-2`, `--elev-3`) paired with a `1px` top inner highlight (`inset 0 1px 0 rgba(255,255,255,0.04)`).

---

## 6. Icon System

- Crisp inline **1.5px stroke SVG icons** (Lucide-compatible `16x16` / `14x14` viewBox `0 0 24 24`, `stroke="currentColor"`, `stroke-linecap="round"`, `stroke-linejoin="round"`) for zero external CDN failure risk in offline/airgapped judge environments.
- Used purposefully in navigation items, Triad signal headers, Harbor package tree files/folders, diff status indicators, and copy/download actions.

---

## 7. Core Component Patterns

1. **Mode Banner & Switcher (`Evidence Mode` vs `Live Mode`):**
   - Clearly distinguishes read-only inspection of archived validated artifacts (`artifacts/task_variation_report.json`, `artifacts/triad/*.json`, `artifacts/harbor_validation/summary.json`, `engineering/FINAL_VERIFICATION_MANIFEST.json`) from live backend execution (`/api/ingest`, `/api/track1/run`, `/api/quality-gate/evaluate`, `/api/track1/tasks/{id}/validate-harbor`).
   - Never silently falls back from Live Mode to Archived Mode.
2. **Interactive Verification Graph (9-Node SVG Pipeline):**
   - Nodes: `Repository Ingestion` → `Repository Intelligence` → `Task Generation` → `Specification Validation` → `Reference Solution & Tests` → `Adaptive Triad` → `Harbor Export` → `NOP & Oracle Validation` → `Evidence Vault`.
   - Directed SVG edges, status coloring (`pending`, `running`, `completed`, `failed`), execution timestamps, and click-to-inspect detail drawer/panel.
3. **Adaptive Triad Three-Signal Card Grid:**
   - **Signal 1 (Mutation Diagnostics):** Radial SVG gauge, killed/executed ratio, operator mix breakdown, link to Mutation Explorer.
   - **Signal 2 (OracleShield):** 5 AST/static checks, hard-fail vs. warning vs. info badges, file/line evidence.
   - **Signal 3 (AgentProbe):** Explicit runner mode (`naive_baseline` / `template-only` / `llm`), pass/fail, execution time, token count (when available), and honest limitation notice.
4. **Mutation Diff Viewer:**
   - Unified/split diff highlighting original (`-` crimson) vs. mutated (`+` emerald/amber) lines, operator selector, affected function/line, and killed/survived status.
5. **Harbor Package Tree & Log Inspector:**
   - Lists only files that actually exist in `artifacts/generated_tasks/{task_id}` (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/fix.patch`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`, `tests/test_feature_*.py`).
6. **Judge Demo Spotlight:**
   - Floating bottom/docked 10-scene guided walkthrough (`30s Overview` / `Full 10-Scene Walkthrough`) with progress bar, Back/Next/Skip/Exit, and automatic view/task synchronization.

---

## 8. Interactive States, Motion & Accessibility

- **States:** Explicit `:hover`, `:focus-visible` (`2px solid var(--accent-cyan)`), `:disabled` (`opacity: 0.45`), loading skeletons (`.skeleton`), and `NEEDS RE-EVALUATION` dirty state when a task is edited.
- **Motion:** Restrained `140ms–180ms ease-out` transitions for view switches and drawer/modal entrances. Full `@media (prefers-reduced-motion: reduce)` support disabling all animations/transitions.
- **Accessibility:** Semantic `<header>`, `<aside>`, `<main>`, `<nav>`, `<section>`, skip-to-workspace link, `aria-live="polite"` status/toast regions, `role="dialog"` modals, keyboard shortcuts (`Ctrl+K`, `Ctrl+Enter`, `G` + key, `?`, `Esc`), and `44px` minimum touch targets on mobile (`<= 767px`).
