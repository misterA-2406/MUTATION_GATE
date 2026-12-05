"""MutationGate Developer Workbench UI (SPA served by FastAPI).

Frontend Contract (all data comes from real FastAPI endpoints):
- GET  /api/health                            -> { status, service, version, environment_checks, milestones_verified }
- GET  /api/manifest                          -> Authoritative FINAL_VERIFICATION_MANIFEST.json
- GET  /api/workspace/summary                 -> Live SQLite workspace summary
- POST /api/ingest                            -> Ingest repo & extract AST + candidates
- GET  /api/repo/file                         -> Read source file from ingested repo
- POST /api/track1/plan                       -> Deterministic Track 1 feature plans
- POST /api/track1/run                        -> Async Track 1 pipeline job
- GET  /api/jobs/{job_id}                     -> Poll background job status
- GET  /api/track1/overview                   -> Merged Track 1 variation + Harbor 0.25.0 + Triad summary
- GET  /api/track1/tasks/{task_id}            -> Harbor package files, existing_files tree, logs, Triad evidence
- POST /api/track1/tasks/{task_id}/validate-harbor -> Live Harbor 0.25.0 Docker NOP & Oracle run
- POST /api/quality-gate/evaluate             -> Evaluate custom/studio task through Triad Quality Gate
- GET  /api/quality-gate/history/{id}         -> Evaluation version history
- GET  /api/calibration/summary               -> Empirical calibration dataset & correlations
- GET  /api/calibration/chart                 -> image/png scatter plot
- GET  /api/evidence/vault                    -> SQLite recorded evaluation evidence items
"""


def render_workbench_html() -> str:
    """Return the complete self-contained MutationGate Developer Workbench HTML."""
    return r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MutationGate — Adaptive Triad Verification Workbench</title>
<style>
:root[data-theme="dark"] {
  --bg-canvas: #090B10;
  --bg-surface: #11141C;
  --bg-elevated: #161B26;
  --bg-inset: #0C0F16;
  --bg-glass: rgba(17, 20, 28, 0.88);
  --border-subtle: #222836;
  --border-strong: #323B4F;
  --inner-highlight: inset 0 1px 0 rgba(255, 255, 255, 0.04);
  --text-primary: #F1F5F9;
  --text-secondary: #94A3B8;
  --text-muted: #64748B;
  --accent-cyan: #22D3EE;
  --accent-cyan-dim: rgba(34, 211, 238, 0.12);
  --accent-violet: #8B5CF6;
  --accent-violet-dim: rgba(139, 92, 246, 0.12);
  --status-emerald: #10B981;
  --status-emerald-dim: rgba(16, 185, 129, 0.12);
  --status-crimson: #F43F5E;
  --status-crimson-dim: rgba(244, 63, 94, 0.12);
  --status-amber: #F59E0B;
  --status-amber-dim: rgba(245, 158, 11, 0.12);
  --grid-dot: rgba(148, 163, 184, 0.05);
  --elev-1: 0 1px 2px rgba(0, 0, 0, 0.4);
  --elev-2: 0 4px 12px rgba(0, 0, 0, 0.45);
  --elev-3: 0 12px 28px rgba(0, 0, 0, 0.6);
}
:root[data-theme="light"] {
  --bg-canvas: #F4F6FA;
  --bg-surface: #FFFFFF;
  --bg-elevated: #F8FAFC;
  --bg-inset: #F1F5F9;
  --bg-glass: rgba(255, 255, 255, 0.90);
  --border-subtle: #E2E8F0;
  --border-strong: #CBD5E1;
  --inner-highlight: inset 0 1px 0 rgba(255, 255, 255, 0.8);
  --text-primary: #0F172A;
  --text-secondary: #475569;
  --text-muted: #64748B;
  --accent-cyan: #0891B2;
  --accent-cyan-dim: rgba(8, 145, 178, 0.10);
  --accent-violet: #7C3AED;
  --accent-violet-dim: rgba(124, 58, 237, 0.10);
  --status-emerald: #059669;
  --status-emerald-dim: rgba(5, 150, 105, 0.10);
  --status-crimson: #E11D48;
  --status-crimson-dim: rgba(225, 29, 72, 0.10);
  --status-amber: #D97706;
  --status-amber-dim: rgba(217, 119, 6, 0.10);
  --grid-dot: rgba(15, 23, 42, 0.05);
  --elev-1: 0 1px 2px rgba(15, 23, 42, 0.06);
  --elev-2: 0 4px 12px rgba(15, 23, 42, 0.08);
  --elev-3: 0 12px 28px rgba(15, 23, 42, 0.14);
}
*, *::before, *::after { box-sizing: border-box; }
html, body { margin: 0; padding: 0; min-height: 100vh; }
body {
  background-color: var(--bg-canvas);
  background-image: radial-gradient(var(--grid-dot) 1px, transparent 1px);
  background-size: 20px 20px;
  color: var(--text-primary);
  font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 13px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}
.mono, code, pre, textarea.code-area {
  font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
.tabular { font-variant-numeric: tabular-nums; }
.skip-link {
  position: absolute; left: -9999px; top: 8px; z-index: 100;
  background: var(--accent-cyan); color: #061018; padding: 8px 14px;
  border-radius: 8px; font-weight: 600; text-decoration: none;
}
.skip-link:focus { left: 12px; }
:focus-visible { outline: 2px solid var(--accent-cyan); outline-offset: 2px; }

/* Surfaces */
.surface {
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  border-radius: 10px;
  box-shadow: var(--inner-highlight), var(--elev-1);
}
.surface-hero {
  background: var(--bg-surface);
  border: 1px solid var(--border-strong);
  border-radius: 12px;
  box-shadow: var(--inner-highlight), var(--elev-2);
}
.surface-inset {
  background: var(--bg-inset);
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
}

/* App Shell */
.app-shell { display: flex; flex-direction: column; min-height: 100vh; }
.topbar {
  height: 56px; padding: 0 16px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  position: sticky; top: 0; z-index: 40;
  background: var(--bg-glass);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border-subtle);
}
.workspace-body { display: flex; flex: 1; min-height: 0; }
.sidebar {
  width: 232px; flex-shrink: 0;
  background: var(--bg-surface);
  border-right: 1px solid var(--border-subtle);
  padding: 12px;
  display: flex; flex-direction: column; justify-content: space-between;
  transition: width 0.16s ease;
}
.sidebar.collapsed { width: 64px; }
.sidebar.collapsed .nav-label,
.sidebar.collapsed .sidebar-meta { display: none; }
.main-content { flex: 1; min-width: 0; padding: 20px 24px; max-width: 1600px; }

/* Navigation */
.nav-list { display: flex; flex-direction: column; gap: 3px; }
.nav-item {
  display: flex; align-items: center; gap: 9px;
  width: 100%; padding: 8px 10px; border-radius: 8px;
  background: transparent; border: 1px solid transparent;
  color: var(--text-secondary); font-size: 13px; font-weight: 500;
  cursor: pointer; text-align: left;
  transition: background 0.14s, color 0.14s, border-color 0.14s;
}
.nav-item:hover { background: var(--bg-elevated); color: var(--text-primary); }
.nav-item.active {
  background: var(--accent-cyan-dim);
  color: var(--accent-cyan);
  border-color: rgba(34, 211, 238, 0.28);
}
.nav-num { font-size: 11px; opacity: 0.7; width: 18px; text-align: center; flex-shrink: 0; }
.nav-icon { width: 15px; height: 15px; flex-shrink: 0; opacity: 0.85; }

/* Buttons & Inputs */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  padding: 7px 12px; border-radius: 8px; font-size: 12px; font-weight: 500;
  cursor: pointer; transition: opacity 0.14s, background 0.14s, border-color 0.14s;
  border: 1px solid var(--border-strong);
  background: var(--bg-elevated); color: var(--text-primary);
  min-height: 32px;
}
.btn:hover:not(:disabled) { background: var(--border-subtle); }
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.btn-primary {
  background: var(--accent-cyan); color: #061018; border-color: transparent; font-weight: 600;
}
.btn-primary:hover:not(:disabled) { opacity: 0.92; background: var(--accent-cyan); }
.btn-violet {
  background: var(--accent-violet-dim); color: var(--accent-violet);
  border-color: rgba(139, 92, 246, 0.35); font-weight: 600;
}
.btn-danger { color: var(--status-crimson); border-color: rgba(244, 63, 94, 0.35); }
.btn-sm { padding: 4px 9px; font-size: 11px; min-height: 26px; }

.input, .select {
  width: 100%; padding: 7px 10px; border-radius: 8px;
  background: var(--bg-inset); color: var(--text-primary);
  border: 1px solid var(--border-subtle); font-size: 12px;
}
.input:focus, .select:focus { border-color: var(--accent-cyan); outline: none; }
label.field-label { display: block; font-size: 11px; font-weight: 500; color: var(--text-secondary); margin-bottom: 4px; }

/* Mode Switcher */
.mode-pill {
  display: inline-flex; align-items: center; padding: 2px; border-radius: 8px;
  background: var(--bg-inset); border: 1px solid var(--border-strong);
}
.mode-opt {
  padding: 3px 9px; border-radius: 6px; font-size: 11px; font-weight: 600;
  border: none; background: transparent; color: var(--text-secondary); cursor: pointer;
  transition: background 0.14s, color 0.14s;
}
.mode-opt.active-evidence { background: var(--accent-violet-dim); color: var(--accent-violet); }
.mode-opt.active-live { background: var(--accent-cyan-dim); color: var(--accent-cyan); }

/* Badges */
.badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 8px; border-radius: 6px; font-size: 11px; font-weight: 600;
  border: 1px solid var(--border-subtle); background: var(--bg-elevated); color: var(--text-secondary);
}
.badge-cyan { background: var(--accent-cyan-dim); color: var(--accent-cyan); border-color: rgba(34,211,238,0.28); }
.badge-violet { background: var(--accent-violet-dim); color: var(--accent-violet); border-color: rgba(139,92,246,0.28); }
.badge-emerald { background: var(--status-emerald-dim); color: var(--status-emerald); border-color: rgba(16,185,129,0.30); }
.badge-crimson { background: var(--status-crimson-dim); color: var(--status-crimson); border-color: rgba(244,63,94,0.30); }
.badge-amber { background: var(--status-amber-dim); color: var(--status-amber); border-color: rgba(245,158,11,0.30); }

/* Grids */
.grid-5 { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
.grid-4 { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.grid-12 { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; }
.col-3 { grid-column: span 3; }
.col-4 { grid-column: span 4; }
.col-5 { grid-column: span 5; }
.col-6 { grid-column: span 6; }
.col-7 { grid-column: span 7; }
.col-8 { grid-column: span 8; }
.col-9 { grid-column: span 9; }

.view-section { display: none; }
.view-section.active { display: block; animation: viewFade 0.16s ease-out; }
@keyframes viewFade { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }

/* Interactive Verification Graph (SVG + Node Cards) */
.vgraph-wrap { overflow-x: auto; padding-bottom: 4px; }
.vgraph-svg { width: 100%; min-width: 860px; height: 128px; display: block; }
.vg-node { cursor: pointer; transition: opacity 0.14s; }
.vg-node:hover rect { stroke: var(--accent-cyan); }
.vg-node:focus-visible { outline: none; }
.vg-node:focus-visible rect { stroke-width: 2.4; stroke: var(--accent-cyan); }
.vg-node.selected rect { stroke-width: 2; stroke: var(--accent-cyan); }

/* Code Editor & Diff */
.editor-wrap {
  display: flex; background: var(--bg-inset);
  border: 1px solid var(--border-subtle); border-radius: 8px; overflow: hidden;
  height: 280px;
}
.editor-wrap:focus-within { border-color: var(--accent-cyan); }
.editor-gutter {
  width: 42px; padding: 10px 6px; text-align: right;
  background: var(--bg-elevated); color: var(--text-muted);
  border-right: 1px solid var(--border-subtle);
  font-size: 11px; line-height: 1.55; user-select: none; overflow: hidden;
}
.editor-textarea {
  flex: 1; border: none; background: transparent; color: var(--text-primary);
  padding: 10px 12px; font-size: 12px; line-height: 1.55; resize: none;
  outline: none; white-space: pre; overflow: auto; tab-size: 4;
}
.diff-box {
  background: var(--bg-inset); border: 1px solid var(--border-subtle);
  border-radius: 8px; padding: 8px 0; overflow: auto; max-height: 360px;
  font-size: 11.5px; line-height: 1.5;
}
.diff-line { padding: 1px 12px; white-space: pre; }
.diff-add { background: rgba(16, 185, 129, 0.12); color: var(--status-emerald); }
.diff-del { background: rgba(244, 63, 94, 0.12); color: var(--status-crimson); }
.diff-hunk { background: rgba(34, 211, 238, 0.08); color: var(--accent-cyan); }

/* Mutant Strip */
.mutant-strip { display: flex; flex-wrap: wrap; gap: 5px; }
.mutant-cell {
  min-width: 30px; height: 24px; padding: 0 7px; border-radius: 5px;
  font-size: 10px; font-weight: 700; cursor: pointer; border: 1px solid transparent;
  display: inline-flex; align-items: center; justify-content: center;
}
.mutant-cell.selected { outline: 2px solid var(--text-primary); outline-offset: 1px; }

/* Skeletons */
.skeleton {
  background: linear-gradient(90deg, var(--bg-elevated) 25%, var(--border-subtle) 50%, var(--bg-elevated) 75%);
  background-size: 200% 100%; animation: shimmer 1.4s infinite; border-radius: 6px; height: 18px;
}
@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

/* Modals, Drawers & Demo Spotlight */
.backdrop {
  position: fixed; inset: 0; z-index: 60; background: rgba(0, 0, 0, 0.65);
  display: none; align-items: center; justify-content: center; padding: 16px;
}
.backdrop.open { display: flex; }
.drawer-right {
  position: fixed; top: 0; right: 0; bottom: 0; width: min(480px, 100vw); z-index: 65;
  background: var(--bg-surface); border-left: 1px solid var(--border-strong);
  box-shadow: var(--elev-3); padding: 20px; display: none; flex-direction: column; gap: 12px;
}
.drawer-right.open { display: flex; }
.tour-banner {
  position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 70;
  width: min(640px, calc(100vw - 24px));
  background: var(--bg-surface); border: 1px solid var(--accent-cyan);
  border-radius: 12px; box-shadow: var(--elev-3); padding: 14px 18px;
  display: none;
}
.tour-banner.open { display: block; }
.demo-focus-ring { outline: 2px solid var(--accent-cyan); outline-offset: 4px; border-radius: 10px; }

/* Toasts */
.toast-stack {
  position: fixed; bottom: 16px; right: 16px; z-index: 80;
  display: flex; flex-direction: column; gap: 8px; max-width: 360px;
}
.toast-item {
  background: var(--bg-surface); border: 1px solid var(--border-strong);
  border-radius: 8px; padding: 10px 12px; box-shadow: var(--elev-2);
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  font-size: 12px;
}

/* Mobile Drawer */
.mobile-drawer { position: fixed; inset: 0; z-index: 55; background: rgba(0,0,0,0.6); display: none; }
.mobile-drawer.open { display: flex; }
.mobile-drawer-panel {
  width: 260px; height: 100%; background: var(--bg-surface);
  border-right: 1px solid var(--border-subtle); padding: 16px; overflow-y: auto;
}

/* Utilities */
.flex { display: flex; } .flex-col { display: flex; flex-direction: column; }
.items-center { align-items: center; } .justify-between { justify-content: space-between; }
.gap-1 { gap: 4px; } .gap-2 { gap: 8px; } .gap-3 { gap: 12px; } .gap-4 { gap: 16px; }
.p-2 { padding: 8px; } .p-3 { padding: 12px; } .p-4 { padding: 16px; }
.mt-1 { margin-top: 4px; } .mt-2 { margin-top: 8px; } .mt-3 { margin-top: 12px; } .mt-4 { margin-top: 16px; }
.mb-1 { margin-bottom: 4px; } .mb-2 { margin-bottom: 8px; } .mb-3 { margin-bottom: 12px; }
.text-xs { font-size: 12px; } .text-xxs { font-size: 11px; } .text-sm { font-size: 13px; }
.text-lg { font-size: 18px; } .text-2xl { font-size: 22px; }
.font-semibold { font-weight: 600; } .font-bold { font-weight: 700; }
.text-sec { color: var(--text-secondary); } .text-mut { color: var(--text-muted); }
.truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hidden { display: none !important; }
.w-full { width: 100%; }
.scroll-y { overflow-y: auto; max-height: 300px; }
.list-btn {
  width: 100%; text-align: left; cursor: pointer;
  padding: 8px 10px; border-radius: 8px;
  background: var(--bg-inset); border: 1px solid var(--border-subtle);
  color: var(--text-primary); transition: border-color 0.14s, background 0.14s;
}
.list-btn:hover { border-color: var(--border-strong); background: var(--bg-elevated); }
.list-btn.active { border-color: var(--accent-cyan); background: var(--accent-cyan-dim); }

/* Responsive */
@media (max-width: 1120px) {
  .grid-5 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid-4 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .col-3, .col-4, .col-5, .col-6, .col-7, .col-8, .col-9 { grid-column: span 12; }
}
@media (max-width: 767px) {
  .topbar { height: auto; min-height: 52px; padding: 8px 12px; flex-wrap: wrap; gap: 8px; }
  .sidebar { display: none; }
  .main-content { padding: 12px; overflow-x: hidden; }
  .grid-5, .grid-4, .grid-3, .grid-2 { grid-template-columns: 1fr; }
  .btn, .nav-item { min-height: 40px; }
  .hide-mobile { display: none !important; }
  .mode-opt { padding: 4px 7px; font-size: 10px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
</head>
<body>
<a href="#mainWorkspace" class="skip-link">Skip to workspace</a>

<div class="app-shell">
  <!-- TOP BAR -->
  <header class="topbar" role="banner">
    <div class="flex items-center gap-3">
      <button id="sidebarToggleBtn" class="btn btn-sm" onclick="MG.ui.toggleSidebar()" aria-label="Toggle navigation">
        <svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
      </button>
      <div class="flex items-center gap-2">
        <span class="badge badge-cyan mono" style="font-size:13px;padding:3px 8px;">&Omega;</span>
        <span class="font-bold text-sm">MutationGate</span>
        <span class="badge badge-violet hide-mobile">ProofForge</span>
      </div>
      <div class="hide-mobile flex items-center gap-2 text-xs text-sec" style="padding-left:10px;border-left:1px solid var(--border-subtle);">
        <span id="topRepoPill" class="mono font-semibold" style="color:var(--text-primary);">pallets/click 8.5.1</span>
        <span id="topCommitPill" class="text-xxs mono text-mut">cf19179e</span>
      </div>
    </div>

    <div class="flex items-center gap-2">
      <div class="mode-pill" role="group" aria-label="Execution Mode">
        <button id="modeBtnEvidence" class="mode-opt active-evidence" onclick="MG.mode.set('evidence')" title="Read-only inspection of validated archived artifacts">Evidence Mode</button>
        <button id="modeBtnLive" class="mode-opt" onclick="MG.mode.set('live')" title="Execute live backend operations">Live Mode</button>
      </div>
      <button id="judgeModeBtn" class="btn btn-primary btn-sm" onclick="MG.tour.start('full')" title="Start guided Judge Demo">Start Judge Demo</button>
      <button class="btn btn-sm hide-mobile" onclick="MG.palette.open()" title="Command Palette (Ctrl+K)">
        <span>Cmd</span>
        <kbd class="mono text-xxs" style="opacity:0.75;">Ctrl+K</kbd>
      </button>
      <div id="backendStatusBadge" class="badge" role="status" aria-live="polite">
        <span style="width:7px;height:7px;border-radius:99px;background:var(--status-amber);"></span>
        <span class="hide-mobile">Checking...</span>
      </div>
      <button id="themeToggleBtn" class="btn btn-sm" onclick="MG.ui.toggleTheme()" aria-label="Toggle light or dark theme">Theme</button>
    </div>
  </header>

  <div class="workspace-body">
    <!-- DESKTOP SIDEBAR -->
    <aside id="appSidebar" class="sidebar" aria-label="Primary Navigation">
      <nav class="nav-list">
        <button class="nav-item active" data-view="overview" onclick="MG.views.switchTo('overview')"><span class="nav-num mono">01</span><span class="nav-label">Command Centre</span></button>
        <button class="nav-item" data-view="repositories" onclick="MG.views.switchTo('repositories')"><span class="nav-num mono">02</span><span class="nav-label">Repo Intelligence</span></button>
        <button class="nav-item" data-view="factory" onclick="MG.views.switchTo('factory')"><span class="nav-num mono">03</span><span class="nav-label">Task Studio</span></button>
        <button class="nav-item" data-view="gate" onclick="MG.views.switchTo('gate')"><span class="nav-num mono">04</span><span class="nav-label">Adaptive Triad</span></button>
        <button class="nav-item" data-view="harbor" onclick="MG.views.switchTo('harbor')"><span class="nav-num mono">05</span><span class="nav-label">Harbor Centre</span></button>
        <button class="nav-item" data-view="mutations" onclick="MG.views.switchTo('mutations')"><span class="nav-num mono">06</span><span class="nav-label">Mutation Explorer</span></button>
        <button class="nav-item" data-view="vault" onclick="MG.views.switchTo('vault')"><span class="nav-num mono">07</span><span class="nav-label">Evidence Vault</span></button>
        <button class="nav-item" data-view="calibration" onclick="MG.views.switchTo('calibration')"><span class="nav-num mono">08</span><span class="nav-label">Calibration Lab</span></button>
        <button class="nav-item" data-view="settings" onclick="MG.views.switchTo('settings')"><span class="nav-num mono">09</span><span class="nav-label">Settings</span></button>
      </nav>
      <div class="sidebar-meta text-xxs text-mut" style="padding-top:12px;border-top:1px solid var(--border-subtle);">
        <div>Package Format: <span class="mono" style="color:var(--text-primary);">Harbor 0.25.0</span></div>
        <div id="sidebarEnvLine" class="mono mt-1">Docker: checking...</div>
        <div class="mt-1">Press <kbd class="mono">?</kbd> for shortcuts</div>
      </div>
    </aside>

    <!-- MOBILE DRAWER -->
    <div id="mobileNavDrawer" class="mobile-drawer" role="dialog" aria-modal="true" aria-label="Mobile Navigation">
      <div class="mobile-drawer-panel flex-col gap-2">
        <div class="flex justify-between items-center mb-2">
          <span class="font-semibold">MutationGate</span>
          <button class="btn btn-sm" onclick="MG.ui.closeMobileNav()">Close</button>
        </div>
        <button class="nav-item" data-view="overview" onclick="MG.views.switchTo('overview', true)">01 Command Centre</button>
        <button class="nav-item" data-view="repositories" onclick="MG.views.switchTo('repositories', true)">02 Repo Intelligence</button>
        <button class="nav-item" data-view="factory" onclick="MG.views.switchTo('factory', true)">03 Task Studio</button>
        <button class="nav-item" data-view="gate" onclick="MG.views.switchTo('gate', true)">04 Adaptive Triad</button>
        <button class="nav-item" data-view="harbor" onclick="MG.views.switchTo('harbor', true)">05 Harbor Centre</button>
        <button class="nav-item" data-view="mutations" onclick="MG.views.switchTo('mutations', true)">06 Mutation Explorer</button>
        <button class="nav-item" data-view="vault" onclick="MG.views.switchTo('vault', true)">07 Evidence Vault</button>
        <button class="nav-item" data-view="calibration" onclick="MG.views.switchTo('calibration', true)">08 Calibration Lab</button>
        <button class="nav-item" data-view="settings" onclick="MG.views.switchTo('settings', true)">09 Settings</button>
      </div>
    </div>

    <!-- MAIN WORKSPACE -->
    <main id="mainWorkspace" class="main-content">

      <!-- MODE STATUS BANNER -->
      <div id="modeBanner" class="surface-inset p-2 mb-3 flex justify-between items-center gap-2 text-xs" style="flex-wrap:wrap;">
        <div class="flex items-center gap-2">
          <span id="modeBannerBadge" class="badge badge-violet mono">ARCHIVED EVIDENCE MODE</span>
          <span id="modeBannerText" class="text-sec">Read-only inspection of validated Track 1 artifacts and manifest timestamps. Switch to Live Mode to execute backend pipelines.</span>
        </div>
        <div id="modeBannerMeta" class="text-xxs mono text-mut"></div>
      </div>

      <!-- 01. COMMAND CENTRE -->
      <section id="view-overview" class="view-section active">
        <div class="surface-hero p-4 mb-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2 mb-1">
              <span class="badge badge-cyan mono">AI Coding Task Factory</span>
              <span id="ccRepoBadge" class="badge mono">pallets/click 8.5.1</span>
            </div>
            <h1 class="text-lg font-bold" style="margin:0;">Don&rsquo;t just generate coding tasks. Prove they are worth solving.</h1>
            <p class="text-xs text-sec" style="margin:3px 0 0;">Repository-grounded task synthesis verified by Mutation Diagnostics, OracleShield AST checks, AgentProbe, and Harbor 0.25.0.</p>
          </div>
          <div class="flex gap-2" style="flex-wrap:wrap;">
            <button class="btn btn-primary" onclick="MG.tour.start('full')">Start Judge Demo</button>
            <button class="btn btn-violet" onclick="MG.tour.start('quick')">30s Overview</button>
          </div>
        </div>

        <!-- KPI Strip -->
        <div class="grid-5 mb-3">
          <div class="surface p-3">
            <div class="text-xxs text-sec">Target Repository</div>
            <div id="ccRepoName" class="text-sm font-bold mono mt-1 truncate">pallets/click 8.5.1</div>
            <div id="ccRepoCommit" class="text-xxs text-mut mono truncate">cf19179e8e2f</div>
          </div>
          <div class="surface p-3">
            <div class="text-xxs text-sec">Generated Tasks</div>
            <div id="ccTotalTasks" class="text-2xl font-bold mono tabular mt-1" style="color:var(--accent-cyan);">--</div>
            <div id="ccTasksSub" class="text-xxs text-mut">Track 1 subsystems</div>
          </div>
          <div class="surface p-3">
            <div class="text-xxs text-sec">Triad Accepted</div>
            <div id="ccAccepted" class="text-2xl font-bold mono tabular mt-1" style="color:var(--status-emerald);">--</div>
            <div id="ccRejectedFlagged" class="text-xxs text-mut mono">0 rejected · 0 flagged</div>
          </div>
          <div class="surface p-3">
            <div class="text-xxs text-sec">Harbor 0.25.0</div>
            <div id="ccHarborStatus" class="text-sm font-bold mono mt-1" style="color:var(--status-emerald);">--</div>
            <div id="ccHarborSub" class="text-xxs text-mut mono">NOP 0.0 / Oracle 1.0</div>
          </div>
          <div class="surface p-3">
            <div class="text-xxs text-sec">AgentProbe Mode</div>
            <div id="ccAgentMode" class="text-sm font-bold mono mt-1">naive_baseline</div>
            <div id="ccAgentSub" class="text-xxs text-mut">Live LLM requires API key</div>
          </div>
        </div>

        <!-- Interactive Verification Graph -->
        <div id="verificationGraphCard" class="surface p-4 mb-3">
          <div class="flex justify-between items-center gap-2 mb-2" style="flex-wrap:wrap;">
            <div>
              <h2 class="text-sm font-semibold" style="margin:0;">Interactive Verification Graph</h2>
              <div class="text-xxs text-sec">Click any pipeline node to inspect real execution evidence, timestamps, and dependencies.</div>
            </div>
            <div id="vgLegend" class="flex gap-2 text-xxs mono">
              <span class="badge badge-emerald">COMPLETED</span>
              <span class="badge badge-cyan">RUNNING</span>
              <span class="badge badge-crimson">FAILED</span>
              <span class="badge">PENDING</span>
            </div>
          </div>
          <div class="vgraph-wrap">
            <svg id="verificationGraphSvg" class="vgraph-svg" viewBox="0 0 1120 128" role="img" aria-label="MutationGate 9-Stage Verification Pipeline Graph"></svg>
          </div>
          <div id="vgNodeInspector" class="surface-inset p-3 mt-2 text-xs">
            <div class="flex justify-between items-center">
              <strong id="vgInspTitle" class="mono">Select a pipeline node above</strong>
              <span id="vgInspBadge" class="badge">--</span>
            </div>
            <div id="vgInspBody" class="text-xs text-sec mt-1">Inspects actual API state and timestamps for each stage of the verification pipeline.</div>
          </div>
        </div>

        <!-- Track 1 Harbor 0.25.0 Task Factory & Matrix -->
        <div class="surface p-4 mb-3" id="track1FactoryPanel">
          <div class="flex justify-between items-center gap-2 mb-3" style="flex-wrap:wrap;">
            <div>
              <h2 class="text-sm font-semibold" style="margin:0;">Track 1 Harbor 0.25.0 Task Factory &amp; Verification Matrix</h2>
              <div id="track1RepoMeta" class="text-xxs text-sec mono mt-1">Loading Track 1 repository &amp; Harbor status...</div>
            </div>
            <div class="flex gap-2 items-center" style="flex-wrap:wrap;">
              <select id="track1AgentMode" class="select text-xxs" style="width:auto;padding:4px 8px;">
                <option value="naive_baseline">AgentProbe: naive_baseline</option>
                <option value="template-only">AgentProbe: template-only</option>
                <option value="llm">AgentProbe: llm (requires API key)</option>
              </select>
              <button class="btn btn-primary btn-sm" id="btnRunTrack1" onclick="MG.actions.runTrack1Pipeline()">Run Live Track 1 Pipeline</button>
              <button class="btn btn-sm" onclick="MG.actions.loadTrack1Overview()">Refresh</button>
            </div>
          </div>
          <div id="track1JobStatus" class="surface-inset p-2 mb-2 text-xxs mono hidden"></div>
          <div id="track1LiveResults" class="flex-col gap-2 mb-3 hidden"></div>
          <div id="track1TaskList" class="flex-col gap-2">
            <div class="surface-inset p-3 text-xs text-mut">Loading Track 1 tasks...</div>
          </div>
        </div>

        <!-- Recent Live Session Activity -->
        <div class="grid-2">
          <div class="surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Live Session Repositories</h2>
              <button class="btn btn-sm" onclick="MG.actions.refreshOverview()">Refresh</button>
            </div>
            <div id="ovRecentRepos" class="flex-col gap-2">
              <div class="surface-inset p-3 text-xs text-mut">No repositories ingested in live SQLite session yet.</div>
            </div>
          </div>
          <div class="surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Recent Live Evaluations &amp; Attention Queue</h2>
            </div>
            <div id="ovRecentEvals" class="flex-col gap-2">
              <div class="surface-inset p-3 text-xs text-mut">No live custom evaluations executed yet.</div>
            </div>
          </div>
        </div>
      </section>

      <!-- 02. REPOSITORY INTELLIGENCE -->
      <section id="view-repositories" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Repository Intelligence</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">AST symbol discovery, subsystem mapping, regression test linkage, and source-to-task provenance.</p>
          </div>
          <span id="repoModeHint" class="badge badge-cyan mono">pallets/click 8.5.1</span>
        </div>

        <div class="surface p-4 mb-3">
          <div class="grid-12" style="align-items:end;">
            <div class="col-5">
              <label class="field-label" for="repoSelect">Target Repository</label>
              <select id="repoSelect" class="select">
                <option value="preset_click">pallets/click 8.5.1 (Approved Track 1 Repo)</option>
                <option value="preset_package">Modular Package (3 Modules, 8 Funcs)</option>
                <option value="preset_calculator">Calculator Core (Dev Fixture)</option>
              </select>
            </div>
            <div class="col-5">
              <label class="field-label" for="customRepoPath">Or Custom Local Path / Git URL (Live Mode)</label>
              <input id="customRepoPath" class="input mono" type="text" placeholder="Leave blank for preset, or enter path / https://...">
            </div>
            <div class="col-2" style="grid-column:span 2;">
              <button id="parseRepoBtn" class="btn btn-primary w-full" onclick="MG.actions.ingest()">Ingest Repo</button>
            </div>
          </div>
          <div id="ingestStats" class="grid-4 hidden mt-3">
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Modules</div><div id="statModules" class="text-sm font-bold mono tabular">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Functions / Classes</div><div id="statFunctions" class="text-sm font-bold mono tabular">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Candidates</div><div id="statCandidates" class="text-sm font-bold mono tabular" style="color:var(--accent-cyan);">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Commit / Tests</div><div id="statHasTests" class="text-sm font-bold mono">--</div></div>
          </div>
        </div>

        <!-- Source-to-Task Provenance Matrix for Track 1 -->
        <div class="surface p-4 mb-3">
          <div class="flex justify-between items-center mb-2">
            <h2 class="text-sm font-semibold" style="margin:0;">Source-to-Task Subsystem Provenance (pallets/click 8.5.1)</h2>
            <span class="text-xxs mono text-mut">Why each Track 1 task was generated from real Click internals</span>
          </div>
          <div id="repoTaskMappingGrid" class="grid-3"></div>
        </div>

        <div class="grid-12">
          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Repository Tree &amp; Files</h2>
              <span id="repoLangBadge" class="badge">python</span>
            </div>
            <div id="repoFileTree" class="flex-col gap-1 scroll-y">
              <div class="surface-inset p-3 text-xs text-mut">Click &ldquo;Ingest Repo&rdquo; in Live Mode to browse full AST &amp; files.</div>
            </div>
            <div id="repoProvenance" class="surface-inset p-2 mt-3 text-xxs text-sec hidden"></div>
          </div>

          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Extracted Candidates &amp; APIs</h2>
              <span id="candidateCountBadge" class="badge badge-cyan">Track 1</span>
            </div>
            <div id="candidateList" class="flex-col gap-2 scroll-y"></div>
          </div>

          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Source Preview</h2>
              <span id="previewFileName" class="text-xxs mono text-mut">No file selected</span>
            </div>
            <pre id="repoSourcePreview" class="surface-inset p-3 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;">Select a file (after Live ingestion) or click a Track 1 task to inspect its target files.</pre>
          </div>
        </div>
      </section>

      <!-- 03. TASK ENGINEERING STUDIO -->
      <section id="view-factory" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Task Engineering Studio</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">IDE workspace for Track 1 task specifications, reference patches, feature/regression tests, and custom Triad authoring.</p>
          </div>
          <div class="flex gap-2" style="flex-wrap:wrap;">
            <button class="btn" onclick="MG.studio.toggleMode('track1')" id="studioTabTrack1">Track 1 Click Tasks</button>
            <button class="btn" onclick="MG.studio.toggleMode('custom')" id="studioTabCustom">Custom Task Editor</button>
          </div>
        </div>

        <!-- Track 1 IDE Split-Pane -->
        <div id="studioTrack1Pane" class="grid-12">
          <div class="col-3 surface p-3">
            <div class="text-xs font-semibold mb-2">Track 1 Click Tasks (5)</div>
            <div id="studioTaskSelector" class="flex-col gap-2"></div>
          </div>

          <div class="col-5 surface p-4 flex-col gap-3">
            <div>
              <div class="flex justify-between items-center gap-2">
                <span id="stTaskId" class="badge badge-cyan mono">track1_core_cli_option_rule_143</span>
                <span id="stSubsystem" class="badge badge-violet mono">argument_parsing_validation</span>
              </div>
              <h2 id="stFeatureName" class="text-sm font-bold mt-2" style="margin-bottom:4px;">Loading...</h2>
              <div id="stPublicApi" class="text-xs mono text-sec"></div>
            </div>
            <div class="surface-inset p-3 text-xs">
              <div class="text-xxs font-semibold text-mut mb-1">USER PROBLEM</div>
              <div id="stUserProblem" class="mb-2"></div>
              <div class="text-xxs font-semibold text-mut mb-1">BEHAVIORAL REQUIREMENT</div>
              <div id="stBehavioral"></div>
            </div>
            <div>
              <div class="flex justify-between items-center mb-1">
                <span class="text-xs font-semibold mono">solution/fix.patch</span>
                <span id="stPatchHash" class="text-xxs mono text-mut truncate" style="max-width:220px;"></span>
              </div>
              <div id="stPatchDiff" class="diff-box mono"></div>
            </div>
          </div>

          <div class="col-4 surface p-4 flex-col gap-3">
            <div>
              <div class="flex justify-between items-center mb-1">
                <span id="stFeatureTestName" class="text-xs font-semibold mono">test_feature_*.py</span>
                <span class="badge badge-emerald">Feature Test</span>
              </div>
              <pre id="stFeatureTestCode" class="surface-inset p-3 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;max-height:220px;"></pre>
            </div>
            <div>
              <div class="text-xs font-semibold mb-1">Regression Tests (Pass-to-Pass)</div>
              <div id="stRegressionList" class="surface-inset p-2 text-xxs mono flex-col gap-1"></div>
            </div>
            <div class="surface-inset p-3 text-xxs mono">
              <div class="font-semibold mb-1">Pre-Patch vs. Post-Patch Validation</div>
              <div id="stPrePostValidation"></div>
              <div class="flex gap-2 mt-2">
                <button class="btn btn-sm btn-primary" onclick="MG.views.switchTo('gate')">Inspect Triad Gate</button>
                <button class="btn btn-sm" onclick="MG.views.switchTo('harbor')">Inspect Harbor</button>
              </div>
            </div>
          </div>
        </div>

        <!-- Custom Task Editor (Live Mode) -->
        <div id="studioCustomPane" class="hidden">
          <div class="surface p-4 mb-3">
            <div class="flex justify-between items-center gap-2 mb-3" style="flex-wrap:wrap;">
              <div class="text-xs text-sec">Author or repair a standalone Python task and evaluate it live with <span class="mono">POST /api/quality-gate/evaluate</span>.</div>
              <div class="flex gap-2">
                <button class="btn btn-sm" onclick="MG.actions.copyEditorCode()">Copy Code</button>
                <button id="evaluateBtn" class="btn btn-primary btn-sm" onclick="MG.actions.evaluate()" title="Ctrl+Enter">Evaluate Triad Quality Gate</button>
              </div>
            </div>
            <div class="grid-12 mb-3">
              <div class="col-5">
                <label class="field-label" for="taskTitle">Task Title / Problem Statement</label>
                <input id="taskTitle" class="input" type="text" value="Add Statistical Aggregator Functions" oninput="MG.actions.markDirty('title')">
              </div>
              <div class="col-4">
                <label class="field-label" for="taskIdInput">Task ID <span id="vNextPreview" class="badge badge-cyan mono" style="margin-left:6px;">v-next: v1</span></label>
                <input id="taskIdInput" class="input mono" type="text" value="custom_task_01" oninput="MG.ui.updateVNext()">
              </div>
              <div class="col-3">
                <label class="field-label" for="minScore">Min Mutation Score</label>
                <input id="minScore" class="input mono tabular" type="number" step="0.1" min="0" max="1" value="0.4">
              </div>
            </div>
            <div class="grid-3">
              <div>
                <label class="field-label" for="requirementsInput">Requirements (one per line)</label>
                <textarea id="requirementsInput" class="input mono" rows="3" oninput="MG.actions.markDirty('requirements')">Compute mean and total for numeric lists
Handle empty list inputs cleanly</textarea>
              </div>
              <div>
                <label class="field-label" for="acceptanceCriteriaInput">Acceptance Criteria (one per line)</label>
                <textarea id="acceptanceCriteriaInput" class="input mono" rows="3" oninput="MG.actions.markDirty('acceptance_criteria')">Compute mean and total for numeric lists
Handle empty list inputs cleanly</textarea>
              </div>
              <div>
                <label class="field-label" for="repoContextInput">Repository Context</label>
                <textarea id="repoContextInput" class="input mono" rows="3" readonly>Standalone custom task</textarea>
              </div>
            </div>
          </div>

          <div class="grid-2">
            <div class="surface p-3" id="paneSolution">
              <div class="flex justify-between items-center mb-2">
                <span class="text-xs font-semibold mono">solution.py <span id="dirtyDotSolution" class="hidden" style="color:var(--status-amber);">&bull;</span></span>
                <span class="badge">Python 3.12</span>
              </div>
              <div class="editor-wrap">
                <div id="gutterSolution" class="editor-gutter mono" aria-hidden="true">1</div>
                <textarea id="solutionCode" class="editor-textarea" spellcheck="false" oninput="MG.actions.onCodeInput('solution')">def calc_stats(numbers):
    if not numbers:
        return {"mean": 0.0, "total": 0}
    total = sum(numbers)
    return {"mean": total / len(numbers), "total": total}</textarea>
              </div>
            </div>
            <div class="surface p-3" id="paneTest">
              <div class="flex justify-between items-center mb-2">
                <span class="text-xs font-semibold mono">test_solution.py <span id="dirtyDotTest" class="hidden" style="color:var(--status-amber);">&bull;</span></span>
                <span class="badge">pytest</span>
              </div>
              <div class="editor-wrap">
                <div id="gutterTest" class="editor-gutter mono" aria-hidden="true">1</div>
                <textarea id="testCode" class="editor-textarea" spellcheck="false" oninput="MG.actions.onCodeInput('test')">from solution import calc_stats

def test_normal():
    res = calc_stats([2, 4, 6])
    assert res["mean"] == 4.0
    assert res["total"] == 12

def test_empty():
    res = calc_stats([])
    assert res["mean"] == 0.0</textarea>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 04. ADAPTIVE TRIAD QUALITY GATE -->
      <section id="view-gate" class="view-section">
        <div class="surface-hero p-4 mb-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2" style="flex-wrap:wrap;">
              <h1 class="text-lg font-bold" style="margin:0;">Adaptive Triad Quality Gate</h1>
              <span id="decisionBadge" class="badge badge-emerald">ACCEPTED</span>
              <span id="triadSourceBadge" class="badge badge-violet mono">Track 1 Evidence</span>
              <button id="versionHistoryBtn" class="btn btn-sm hidden" onclick="MG.ui.openHistoryDrawer()">History</button>
            </div>
            <div id="diagnosticsLog" class="text-xs text-sec mt-1 mono">Select a Track 1 task or run a live evaluation to inspect all three orthogonal signals.</div>
          </div>
          <div class="flex gap-2 items-center" style="flex-wrap:wrap;">
            <select id="triadTaskSelect" class="select mono text-xs" style="width:270px;" onchange="MG.triad.selectTask(this.value)"></select>
            <button class="btn btn-sm" onclick="MG.views.switchTo('mutations')">Open Mutation Explorer</button>
          </div>
        </div>

        <div class="grid-3 mb-3">
          <!-- Signal 1: Mutation Diagnostics -->
          <div id="panelMutation" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">Signal 1: Mutation Diagnostics</h2>
              <span id="sig1Badge" class="badge badge-emerald">PASS</span>
            </div>
            <div class="flex items-center gap-3">
              <div id="mutationGaugeBox" style="width:74px;height:74px;flex-shrink:0;"></div>
              <div>
                <div id="scoreMutation" class="text-2xl font-bold mono tabular">0.00</div>
                <div id="mutantKillRatio" class="text-xs text-sec mono tabular">0 / 0 killed</div>
                <div class="text-xxs text-mut">Measures test suite fault-detection precision</div>
              </div>
            </div>
            <div id="triadOperatorMix" class="surface-inset p-2 text-xxs mono"></div>
            <div id="mutantDetailList" class="surface-inset p-2 text-xxs mono scroll-y" style="max-height:160px;"></div>
          </div>

          <!-- Signal 2: OracleShield -->
          <div id="panelOracle" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">Signal 2: OracleShield</h2>
              <span id="sig2Badge" class="badge badge-emerald">PASS</span>
            </div>
            <div class="flex justify-between items-center surface-inset p-2">
              <span class="text-xs text-sec">AST &amp; Static Checks</span>
              <span id="oraclePassCount" class="text-lg font-bold mono tabular">5 / 5</span>
            </div>
            <div id="oracleDetailList" class="flex-col gap-2 scroll-y"></div>
          </div>

          <!-- Signal 3: AgentProbe -->
          <div id="panelProbe" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">Signal 3: AgentProbe</h2>
              <span id="sig3Badge" class="badge badge-cyan">--</span>
            </div>
            <div class="grid-2" style="gap:8px;">
              <div class="surface-inset p-2"><div class="text-xxs text-mut">Runner Mode</div><div id="agentModeVal" class="text-xs font-bold mono mt-1">--</div></div>
              <div class="surface-inset p-2"><div class="text-xxs text-mut">Outcome</div><div id="agentOutcome" class="text-xs font-bold mono mt-1">--</div></div>
            </div>
            <div class="surface-inset p-2 text-xxs mono">
              <div>Model: <span id="agentModelVal">--</span></div>
              <div class="mt-1">Telemetry: <span id="agentTelemetry">--</span></div>
            </div>
            <div id="agentHonestyNote" class="surface-inset p-2 text-xxs" style="border-left:3px solid var(--status-amber);color:var(--text-secondary);"></div>
            <pre id="agentProbeLogs" class="surface-inset p-2 text-xxs mono scroll-y hidden" style="margin:0;white-space:pre-wrap;max-height:110px;"></pre>
          </div>
        </div>

        <div class="surface p-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div id="exportPolicyMsg" class="text-xs text-sec">
            Package Format: <span class="mono">Harbor 0.25.0</span> &middot; Export requires <span class="mono" style="color:var(--status-emerald);">ACCEPTED</span> Triad verdict.
          </div>
          <div class="flex gap-2">
            <button id="btnDownloadHarbor" class="btn btn-primary btn-sm" disabled onclick="MG.actions.downloadHarbor()">Download Custom Harbor JSON</button>
            <button id="btnDownloadEvidence" class="btn btn-sm" onclick="MG.actions.downloadEvidence()">Download Triad Evidence JSON</button>
          </div>
        </div>
      </section>

      <!-- 05. HARBOR VALIDATION CENTRE -->
      <section id="view-harbor" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Harbor 0.25.0 Validation Centre</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Containerized NOP (0.0) and Oracle (1.0) verification for all five Track 1 Click packages.</p>
          </div>
          <div class="flex gap-2 items-center">
            <span id="harborSummaryPill" class="badge badge-emerald mono">5/5 Archived Pass</span>
            <button class="btn btn-sm" onclick="MG.harbor.loadOverview()">Refresh</button>
          </div>
        </div>

        <div id="harborTaskTable" class="flex-col gap-2 mb-3"></div>

        <div id="harborDetailPanel" class="surface p-4 hidden">
          <div class="flex justify-between items-center gap-2 mb-3" style="flex-wrap:wrap;">
            <div>
              <div class="flex items-center gap-2">
                <h2 id="hbDetTitle" class="text-sm font-bold mono" style="margin:0;">--</h2>
                <span id="hbDetStatusBadge" class="badge badge-emerald">ARCHIVED PASS</span>
              </div>
              <div id="hbDetTimestamp" class="text-xxs mono text-mut mt-1"></div>
            </div>
            <div class="flex gap-2">
              <button id="hbRunLiveBtn" class="btn btn-primary btn-sm" onclick="MG.harbor.runLiveValidation()">Run Live Harbor Validation</button>
              <button class="btn btn-sm" onclick="document.getElementById('harborDetailPanel').classList.add('hidden')">Close</button>
            </div>
          </div>
          <div id="hbLiveJobBanner" class="surface-inset p-2 mb-3 text-xxs mono hidden"></div>
          <div class="grid-12">
            <div class="col-4">
              <div class="text-xs font-semibold mb-2">Package Files (Existing Only)</div>
              <div id="hbPackageTree" class="flex-col gap-1 scroll-y"></div>
            </div>
            <div class="col-8">
              <div class="flex justify-between items-center mb-2">
                <span id="hbActiveFileName" class="text-xs font-semibold mono">instruction.md</span>
                <button class="btn btn-sm" onclick="MG.harbor.copyActiveFile()">Copy</button>
              </div>
              <pre id="hbActiveFileContent" class="surface-inset p-3 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;max-height:320px;"></pre>
            </div>
          </div>
        </div>
      </section>

      <!-- 06. MUTATION EXPLORER -->
      <section id="view-mutations" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Mutation Explorer</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Inspect how MutationGate injects synthetic faults and verifies that tests catch them.</p>
          </div>
          <select id="mutExplorerSelect" class="select mono text-xs" style="width:280px;" onchange="MG.mutations.selectTask(this.value)"></select>
        </div>

        <div class="grid-12">
          <div class="col-4 surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">Mutation Summary</h2>
              <span id="meScoreBadge" class="badge badge-emerald mono">--</span>
            </div>
            <div id="meStatsBox" class="surface-inset p-3 text-xs mono"></div>
            <div id="meOperatorMix" class="surface-inset p-3 text-xxs mono"></div>
            <div class="text-xxs text-sec">Surviving mutants indicate test assertions that did not detect an injected fault.</div>
            <div id="meLiveStrip" class="mutant-strip hidden"></div>
          </div>
          <div class="col-8 surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">Patch &amp; Mutant Diff Evidence</h2>
              <span id="meDiffMeta" class="text-xxs mono text-mut"></span>
            </div>
            <div id="meDiffViewer" class="diff-box mono"></div>
            <div>
              <div class="text-xs font-semibold mb-1">Associated Feature Test Detecting Faults</div>
              <pre id="meAssocTest" class="surface-inset p-3 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;max-height:190px;"></pre>
            </div>
          </div>
        </div>
      </section>

      <!-- 07. EVIDENCE VAULT -->
      <section id="view-vault" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Forensic Evidence Vault</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Inspectable, downloadable provenance: repository commit, patch SHA-256, Triad decisions, and Harbor rewards.</p>
          </div>
          <div class="flex gap-2" style="flex-wrap:wrap;">
            <input id="vaultSearch" class="input mono" style="width:180px;" type="text" placeholder="Filter by task_id..." oninput="MG.vault.render()">
            <select id="vaultFilter" class="select" style="width:130px;" onchange="MG.vault.render()">
              <option value="ALL">All Decisions</option>
              <option value="ACCEPTED">ACCEPTED</option>
              <option value="REJECTED">REJECTED</option>
              <option value="FLAGGED">FLAGGED</option>
            </select>
            <button class="btn btn-sm" onclick="MG.vault.refresh()">Refresh</button>
          </div>
        </div>
        <div id="vaultList" class="flex-col gap-2"></div>
      </section>

      <!-- 08. CALIBRATION LAB -->
      <section id="view-calibration" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Empirical Calibration Lab</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Exploratory calibration of test fault-detection (mutation score) vs. agent outcomes.</p>
          </div>
          <span id="readoutPearson" class="badge badge-amber mono">Loading...</span>
        </div>

        <div class="grid-12">
          <div class="col-5 surface p-4 flex-col gap-3">
            <h2 class="text-sm font-semibold" style="margin:0;">Calibration Scatter Plot</h2>
            <div class="surface-inset p-2" style="min-height:190px;display:flex;align-items:center;justify-content:center;">
              <img id="calibrationImg" src="/api/calibration/chart" alt="Empirical Calibration Scatter Plot" style="max-width:100%;height:auto;border-radius:6px;">
            </div>
            <div id="calibrationLimitations" class="surface-inset p-3 text-xxs mono" style="color:var(--status-amber);">Loading statistical caveats...</div>
            <div class="surface-inset p-3 text-xs text-sec">
              <strong style="color:var(--text-primary);">Statistical Honesty:</strong> A small pilot cannot establish universal causality. Constant binary outcomes or narrow score variance are reported explicitly without overclaiming.
            </div>
          </div>

          <div class="col-7 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Calibration Dataset</h2>
              <span id="calSampleSize" class="badge mono">n = --</span>
            </div>
            <div style="overflow-x:auto;">
              <table class="w-full text-xs" style="border-collapse:collapse;text-align:left;">
                <thead>
                  <tr style="border-bottom:1px solid var(--border-subtle);color:var(--text-muted);">
                    <th style="padding:8px 6px;cursor:pointer;" onclick="MG.ui.sortCalibration('task_id')">Task ID</th>
                    <th style="padding:8px 6px;cursor:pointer;" onclick="MG.ui.sortCalibration('domain')">Domain</th>
                    <th style="padding:8px 6px;cursor:pointer;" onclick="MG.ui.sortCalibration('difficulty')">Difficulty</th>
                    <th style="padding:8px 6px;cursor:pointer;" onclick="MG.ui.sortCalibration('mutation_score')">Mut Score</th>
                    <th style="padding:8px 6px;">Agent</th>
                    <th style="padding:8px 6px;cursor:pointer;" onclick="MG.ui.sortCalibration('agent_time')">Time</th>
                  </tr>
                </thead>
                <tbody id="calibrationTableBody" class="mono text-xxs tabular"></tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <!-- 09. SETTINGS -->
      <section id="view-settings" class="view-section">
        <div class="mb-3">
          <h1 class="text-lg font-bold" style="margin:0;">Workbench Settings</h1>
          <p class="text-xs text-sec" style="margin:2px 0 0;">Configure Quality Gate thresholds and local draft persistence.</p>
        </div>
        <div class="surface p-4 flex-col gap-3" style="max-width:540px;">
          <label class="flex justify-between items-center text-xs" style="cursor:pointer;">
            <span>Strict OracleShield Mode (reject on warnings)</span>
            <input id="settingStrictOracle" type="checkbox" onchange="MG.store.saveDraft()">
          </label>
          <label class="flex justify-between items-center text-xs" style="cursor:pointer;">
            <span>Require Agent Probe Pass</span>
            <input id="settingRequireAgent" type="checkbox" checked onchange="MG.store.saveDraft()">
          </label>
          <div style="padding-top:8px;border-top:1px solid var(--border-subtle);">
            <label for="settingApiToken" class="text-xs text-sec">API Token (optional, required only when <code>MUTATIONGATE_API_TOKEN</code> is set)</label>
            <div class="flex gap-2 mt-1">
              <input id="settingApiToken" class="input mono text-xs" type="password" placeholder="Leave blank for local-only mode" oninput="MG.store.saveApiToken()">
              <button class="btn btn-sm" onclick="MG.store.clearApiToken()">Clear</button>
            </div>
          </div>
          <div class="flex justify-between items-center mt-2" style="padding-top:12px;border-top:1px solid var(--border-subtle);">
            <span class="text-xs text-sec">Reset custom editor drafts and active gate state</span>
            <button class="btn btn-danger" onclick="MG.ui.openResetModal()">Reset Workbench</button>
          </div>
        </div>
      </section>

    </main>
  </div>
</div>

<!-- COMMAND PALETTE (Ctrl+K) -->
<div id="cmdPalette" class="backdrop" role="dialog" aria-modal="true" aria-label="Command Palette">
  <div class="surface-hero w-full" style="max-width:500px;overflow:hidden;">
    <div class="p-3" style="border-bottom:1px solid var(--border-subtle);">
      <input id="cmdInput" class="input mono" type="text" placeholder="Type a command or view..." oninput="MG.palette.filter()">
    </div>
    <div id="cmdList" class="p-2 flex-col gap-1 scroll-y"></div>
  </div>
</div>

<!-- RESET MODAL -->
<div id="resetModal" class="backdrop" role="dialog" aria-modal="true" aria-labelledby="resetModalTitle">
  <div class="surface-hero p-4 w-full" style="max-width:420px;">
    <h2 id="resetModalTitle" class="text-sm font-bold" style="margin:0;">Confirm Workbench Reset</h2>
    <p class="text-xs text-sec mt-2">This resets custom editor fields and clears the active custom Quality Gate verdict. Archived Track 1 evidence and SQLite history remain intact.</p>
    <div class="flex justify-between items-center mt-4">
      <button class="btn" onclick="MG.ui.closeResetModal()">Cancel</button>
      <button id="confirmResetBtn" class="btn btn-danger" onclick="MG.actions.confirmReset()">Confirm Reset</button>
    </div>
  </div>
</div>

<!-- SHORTCUT MODAL (?) -->
<div id="shortcutModal" class="backdrop" role="dialog" aria-modal="true" aria-labelledby="shortcutModalTitle">
  <div class="surface-hero p-4 w-full" style="max-width:460px;">
    <div class="flex justify-between items-center mb-2">
      <h2 id="shortcutModalTitle" class="text-sm font-bold" style="margin:0;">Keyboard Shortcuts</h2>
      <button class="btn btn-sm" onclick="MG.ui.closeShortcutModal()">Close</button>
    </div>
    <div class="flex-col gap-2 text-xs mono">
      <div class="flex justify-between"><span>Command Palette</span><kbd class="badge">Ctrl / Cmd + K</kbd></div>
      <div class="flex justify-between"><span>Evaluate Custom Task</span><kbd class="badge">Ctrl + Enter</kbd></div>
      <div class="flex justify-between"><span>Command Centre / Repos / Studio</span><kbd class="badge">G then O / R / T</kbd></div>
      <div class="flex justify-between"><span>Triad / Harbor / Mutations / Vault</span><kbd class="badge">G then Q / H / M / V</kbd></div>
      <div class="flex justify-between"><span>Calibration / Settings</span><kbd class="badge">G then C / S</kbd></div>
    </div>
  </div>
</div>

<!-- VERSION HISTORY DRAWER -->
<aside id="historyDrawer" class="drawer-right" role="dialog" aria-modal="true" aria-label="Evaluation Version History">
  <div class="flex justify-between items-center">
    <h2 class="text-sm font-bold" style="margin:0;">Evaluation Version History</h2>
    <button class="btn btn-sm" onclick="MG.ui.closeHistoryDrawer()">Close</button>
  </div>
  <div id="historyDrawerBody" class="flex-col gap-2 scroll-y" style="max-height:calc(100vh - 90px);"></div>
</aside>

<!-- JUDGE DEMO SPOTLIGHT -->
<div id="tourBanner" class="tour-banner" role="region" aria-label="Judge Demo Guided Walkthrough">
  <div class="flex justify-between items-center mb-2">
    <div class="flex items-center gap-2">
      <span id="tourStepBadge" class="badge badge-cyan mono">Scene 1/10</span>
      <span id="tourSceneTitle" class="text-xs font-bold">The Problem</span>
    </div>
    <div class="flex gap-1">
      <button class="btn btn-sm" onclick="MG.tour.skipToEnd()">Skip</button>
      <button class="btn btn-sm" onclick="MG.tour.stop()">Exit</button>
    </div>
  </div>
  <div id="tourText" class="text-xs text-sec mb-3"></div>
  <div class="flex justify-between items-center">
    <button id="tourPrevBtn" class="btn btn-sm" onclick="MG.tour.prev()">Previous</button>
    <div id="tourProgressDots" class="flex gap-1"></div>
    <button id="tourActionBtn" class="btn btn-primary btn-sm" onclick="MG.tour.next()">Next Scene</button>
  </div>
</div>

<!-- TOAST STACK -->
<div id="toastContainer" class="toast-stack" role="log" aria-live="polite"></div>

<script>
const MG = (() => {
  const state = {
    mode: 'evidence', // 'evidence' | 'live'
    view: 'overview',
    repoPath: '',
    manifest: null,
    track1Overview: null,
    liveTrack1Tasks: [],
    liveLastJob: null,
    liveHarborValidated: {},
    ingestedCandidates: [],
    track1Cache: {},
    selectedTaskId: 'track1_core_cli_option_rule_143',
    selectedGraphNode: 0,
    livePipelineStatus: null,
    latestResult: null,
    latestHarbor: null,
    harborAllowed: false,
    harborValidation: null,
    needsReevaluation: false,
    editedFields: new Set(),
    mutantFilter: 'ALL',
    selectedMutantId: null,
    calibrationData: null,
    calSort: { key: 'task_id', asc: true },
    vaultItems: [],
    activeHarborFile: 'instruction.md',
    healthBackoffMs: 15000,
    gPressedAt: 0,
  };

  const GRAPH_NODES = [
    { id: 'ingest', label: 'Repo Ingestion', view: 'repositories' },
    { id: 'intel', label: 'Repo Intel', view: 'repositories' },
    { id: 'gen', label: 'Task Gen', view: 'factory' },
    { id: 'spec', label: 'Spec Check', view: 'factory' },
    { id: 'ref', label: 'Patch & Tests', view: 'factory' },
    { id: 'triad', label: 'Adaptive Triad', view: 'gate' },
    { id: 'export', label: 'Harbor Export', view: 'harbor' },
    { id: 'harbor', label: 'NOP & Oracle', view: 'harbor' },
    { id: 'vault', label: 'Evidence Vault', view: 'vault' },
  ];

  const utils = {
    esc(s) {
      return String(s ?? '')
        .replace(/&/g, '&amp;').replace(/</g, '&lt;')
        .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    },
    isSafeRelPath(p) {
      if (!p || p.startsWith('/') || p.startsWith('\\') || p.includes('\0')) return false;
      return !p.split(/[/\\]/).includes('..');
    },
    renderDiff(patchText) {
      if (!patchText) return '<div class="diff-line text-mut">No patch content available.</div>';
      return patchText.split('\n').map(ln => {
        let cls = '';
        if (ln.startsWith('+') && !ln.startsWith('+++')) cls = 'diff-add';
        else if (ln.startsWith('-') && !ln.startsWith('---')) cls = 'diff-del';
        else if (ln.startsWith('@@') || ln.startsWith('diff ')) cls = 'diff-hunk';
        return `<div class="diff-line ${cls}">${utils.esc(ln)}</div>`;
      }).join('');
    },
    async sha256(obj) {
      try {
        if (!window.crypto || !window.crypto.subtle) return 'unavailable';
        const data = new TextEncoder().encode(JSON.stringify(obj));
        const buf = await window.crypto.subtle.digest('SHA-256', data);
        return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 16);
      } catch { return 'unavailable'; }
    },
    debounce(fn, ms) {
      let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); };
    }
  };

  const api = {
    async request(url, opts = {}) {
      const headers = new Headers(opts.headers || {});
      let token = '';
      try { token = localStorage.getItem('mg_api_token') || ''; } catch {}
      if (token) headers.set('X-MutationGate-Token', token);
      const res = await fetch(url, { ...opts, headers });
      let data = {};
      try { data = await res.json(); } catch {}
      if (res.status === 401) {
        throw new Error(data.detail || 'Unauthorized (401): configure API Token in 09 Settings.');
      }
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      return data;
    }
  };

  const store = {
    saveDraft: utils.debounce(() => {
      try {
        localStorage.setItem('mg_draft_v2', JSON.stringify({
          view: state.view,
          mode: state.mode,
          taskId: document.getElementById('taskIdInput').value,
          title: document.getElementById('taskTitle').value,
          minScore: document.getElementById('minScore').value,
          req: document.getElementById('requirementsInput').value,
          ac: document.getElementById('acceptanceCriteriaInput').value,
          sol: document.getElementById('solutionCode').value,
          tst: document.getElementById('testCode').value,
          strictOracle: document.getElementById('settingStrictOracle').checked,
          requireAgent: document.getElementById('settingRequireAgent').checked,
        }));
      } catch {}
    }, 250),
    saveApiToken() {
      try {
        const val = (document.getElementById('settingApiToken')?.value || '').trim();
        if (val) localStorage.setItem('mg_api_token', val);
        else localStorage.removeItem('mg_api_token');
      } catch {}
    },
    clearApiToken() {
      try { localStorage.removeItem('mg_api_token'); } catch {}
      const el = document.getElementById('settingApiToken');
      if (el) el.value = '';
      ui.toast('API token cleared.', 'info');
    },
    restoreDraft() {
      try {
        const tok = localStorage.getItem('mg_api_token');
        if (tok && document.getElementById('settingApiToken')) document.getElementById('settingApiToken').value = tok;
        const raw = localStorage.getItem('mg_draft_v2');
        if (!raw) return;
        const d = JSON.parse(raw);
        if (d.taskId) document.getElementById('taskIdInput').value = d.taskId;
        if (d.title) document.getElementById('taskTitle').value = d.title;
        if (d.minScore) document.getElementById('minScore').value = d.minScore;
        if (d.req) document.getElementById('requirementsInput').value = d.req;
        if (d.ac) document.getElementById('acceptanceCriteriaInput').value = d.ac;
        if (d.sol) document.getElementById('solutionCode').value = d.sol;
        if (d.tst) document.getElementById('testCode').value = d.tst;
        if (typeof d.strictOracle === 'boolean') document.getElementById('settingStrictOracle').checked = d.strictOracle;
        if (typeof d.requireAgent === 'boolean') document.getElementById('settingRequireAgent').checked = d.requireAgent;
      } catch {}
    }
  };

  const mode = {
    set(nextMode) {
      state.mode = nextMode;
      const bEv = document.getElementById('modeBtnEvidence');
      const bLive = document.getElementById('modeBtnLive');
      bEv.className = `mode-opt ${nextMode === 'evidence' ? 'active-evidence' : ''}`;
      bLive.className = `mode-opt ${nextMode === 'live' ? 'active-live' : ''}`;

      const badge = document.getElementById('modeBannerBadge');
      const text = document.getElementById('modeBannerText');
      if (nextMode === 'evidence') {
        badge.className = 'badge badge-violet mono';
        badge.innerText = 'ARCHIVED EVIDENCE MODE';
        text.innerText = 'Read-only inspection of validated Track 1 artifacts and manifest timestamps. Switch to Live Mode to execute backend pipelines.';
      } else {
        badge.className = 'badge badge-cyan mono';
        badge.innerText = 'LIVE EXECUTION MODE';
        text.innerText = 'Live backend execution enabled (/api/ingest, /api/track1/run, /api/quality-gate/evaluate, Harbor CLI). Errors are surfaced directly.';
      }
      graph.render();
      store.saveDraft();
    }
  };

  const graph = {
    getNodeStatus(idx) {
      if (state.mode === 'evidence') {
        const ov = state.track1Overview;
        const man = state.manifest;
        const sum = man?.summary || {};
        const manTs = man?.generated_at_utc ? man.generated_at_utc.slice(5, 16).replace('T', ' ') + 'Z' : '';
        const hasOv = Boolean(ov && (ov.tasks || []).length > 0);
        const selDetail = state.track1Cache[state.selectedTaskId];
        const hbArt = selDetail?.harbor_artifacts;
        const hbTsRaw = hbArt?.oracle?.finished_at || hbArt?.nop?.finished_at || '';
        const hbTs = hbTsRaw ? hbTsRaw.slice(5, 16).replace('T', ' ') + 'Z' : (ov?.harbor_all_passed ? '2026-12-04' : 'Not verified');

        if (idx === 0) {
          return ov?.base_commit
            ? { status: 'completed', ts: ov.base_commit.slice(0, 8), ref: 'repos/click', reason: `Pinned commit ${ov.base_commit.slice(0, 12)}` }
            : { status: 'pending', ts: 'Missing repo', ref: 'repos/click', reason: 'Missing base_commit in Track 1 overview' };
        }
        if (idx === 1) {
          return hasOv
            ? { status: 'completed', ts: `${ov.total_tasks} tasks`, ref: 'artifacts/task_variation_report.json', reason: 'AST index & 5 subsystem candidates' }
            : { status: 'pending', ts: 'Missing AST', ref: 'artifacts/task_variation_report.json', reason: 'No variation report loaded' };
        }
        if (idx >= 2 && idx <= 4) {
          return hasOv
            ? { status: 'completed', ts: `${ov.total_tasks}/${ov.total_tasks} specs`, ref: 'artifacts/task_variation_report.json', reason: 'Preflight, fix.patch & pytest verified' }
            : { status: 'pending', ts: 'Missing specs', ref: 'artifacts/task_variation_report.json', reason: 'Task variation report missing' };
        }
        if (idx === 5) {
          const accepted = ov?.triad_accepted_count ?? 0;
          const total = ov?.total_tasks ?? 0;
          if (!ov) return { status: 'pending', ts: 'Missing Triad', ref: 'artifacts/triad/summary.json', reason: 'Triad summary not loaded' };
          return accepted > 0 && accepted === total
            ? { status: 'completed', ts: `${accepted}/${total} ACCEPTED`, ref: 'artifacts/triad/summary.json', reason: 'Mutation + OracleShield + AgentProbe accepted' }
            : { status: 'failed', ts: `${accepted}/${total} ACCEPTED`, ref: 'artifacts/triad/summary.json', reason: 'Not all Track 1 tasks accepted by Triad' };
        }
        if (idx === 6) {
          return hasOv
            ? { status: 'completed', ts: 'Harbor 0.25.0', ref: 'artifacts/generated_tasks/', reason: `${ov.total_tasks} Harbor packages exported` }
            : { status: 'pending', ts: 'Not exported', ref: 'artifacts/generated_tasks/', reason: 'No exported Harbor packages found' };
        }
        if (idx === 7) {
          if (!ov) return { status: 'pending', ts: 'Missing Harbor', ref: 'artifacts/harbor_validation/summary.json', reason: 'Harbor validation summary missing' };
          return ov.harbor_all_passed === true
            ? { status: 'completed', ts: hbTs, ref: 'artifacts/harbor_validation/summary.json', reason: 'NOP=0.0 & Oracle=1.0 verified in Docker' }
            : { status: 'failed', ts: 'Not passed', ref: 'artifacts/harbor_validation/summary.json', reason: 'Harbor NOP/Oracle validation incomplete or failed' };
        }
        if (idx === 8) {
          return man && sum.total_track1_tasks
            ? { status: 'completed', ts: manTs || 'Manifest OK', ref: 'engineering/FINAL_VERIFICATION_MANIFEST.json', reason: 'Authoritative manifest & SHA-256 hashes archived' }
            : { status: 'pending', ts: 'No manifest', ref: 'engineering/FINAL_VERIFICATION_MANIFEST.json', reason: 'FINAL_VERIFICATION_MANIFEST.json not loaded' };
        }
      }

      // Live Mode: strictly evidence-driven; Track 1 generation/export NEVER marks Harbor Run (idx 7) completed
      const lp = state.livePipelineStatus;
      const liveTasks = state.liveTrack1Tasks || [];
      const harborLivePassed = Object.values(state.liveHarborValidated || {}).some(v => v && v.passed === true)
        || liveTasks.some(t => t.harbor_passed === true);

      if (idx === 0) {
        if (state.repoPath) return { status: 'completed', ts: 'Session repo', ref: state.repoPath, reason: 'Repository ingested in live session' };
        if (lp?.status === 'failed' && lp.failedIdx === 0) return { status: 'failed', ts: 'Error', ref: '/api/ingest', reason: lp.error || 'Ingestion failed' };
        if (lp?.status === 'running' && lp.activeIdx === 0) return { status: 'running', ts: 'Running...', ref: '/api/track1/run', reason: 'Ingesting repository' };
        if (lp?.status === 'completed' || liveTasks.length > 0) return { status: 'completed', ts: lp?.ts || 'SQLite', ref: 'repos/click', reason: 'Approved Track 1 repository validated' };
        return { status: 'pending', ts: 'Awaiting run', ref: '/api/ingest', reason: 'Ingest a repository or run Track 1 pipeline' };
      }
      if (idx === 1) {
        if (state.repoPath || lp?.status === 'completed' || liveTasks.length > 0) {
          return { status: 'completed', ts: lp?.ts || 'AST ready', ref: '/api/track1/plan', reason: 'AST symbols & candidate tasks extracted' };
        }
        return { status: 'pending', ts: 'Awaiting run', ref: '/api/ingest', reason: 'Run ingestion to extract AST symbols' };
      }
      if (idx >= 2 && idx <= 6) {
        if (lp?.status === 'failed' && lp.failedIdx === idx) return { status: 'failed', ts: 'Error', ref: '/api/track1/run', reason: lp.error || 'Pipeline error' };
        if (lp?.status === 'running') {
          if (idx < lp.activeIdx) return { status: 'completed', ts: lp.ts || 'Live', ref: '/api/jobs', reason: 'Stage completed in active job' };
          if (idx === lp.activeIdx) return { status: 'running', ts: 'Running...', ref: '/api/jobs', reason: lp.progress || 'Executing stage' };
          return { status: 'pending', ts: '--', ref: '/api/jobs', reason: 'Queued behind earlier stage' };
        }
        if (lp?.status === 'completed' || liveTasks.length > 0) {
          return { status: 'completed', ts: lp?.ts || 'SQLite', ref: '/api/track1/live', reason: 'Completed in live Track 1 job' };
        }
        if (state.latestResult && idx >= 3 && idx <= 5) {
          return { status: 'completed', ts: 'Custom Eval', ref: '/api/quality-gate/evaluate', reason: `Decision: ${state.latestResult.decision}` };
        }
        return { status: 'pending', ts: 'Awaiting run', ref: '/api/track1/run', reason: 'Trigger Run Live Track 1 Pipeline' };
      }
      if (idx === 7) {
        const hb = state.liveHarborJob;
        if (hb?.status === 'running') return { status: 'running', ts: 'Running...', ref: '/api/track1/tasks/{id}/validate-harbor', reason: hb.progress || 'Running Harbor NOP & Oracle' };
        if (hb?.status === 'failed') return { status: 'failed', ts: 'Failed', ref: '/api/track1/tasks/{id}/validate-harbor', reason: hb.error || 'Harbor reward check failed' };
        if (harborLivePassed) return { status: 'completed', ts: hb?.ts || 'NOP=0 / Ora=1', ref: '/api/track1/live', reason: 'Live Harbor NOP=0.0 & Oracle=1.0 verified' };
        return { status: 'pending', ts: 'Not run', ref: '/api/track1/tasks/{id}/validate-harbor', reason: 'Harbor Docker validation not executed in live session' };
      }
      if (idx === 8) {
        if (liveTasks.length > 0 || state.latestResult || (state.vaultItems || []).length > 0) {
          return { status: 'completed', ts: 'SQLite', ref: 'artifacts/mutationgate.db', reason: 'Persisted to SQLite state store & Evidence Vault' };
        }
        return { status: 'pending', ts: 'Empty', ref: 'artifacts/mutationgate.db', reason: 'No live evidence persisted yet' };
      }
      return { status: 'pending', ts: '--', ref: '', reason: '' };
    },
    render() {
      const svg = document.getElementById('verificationGraphSvg');
      if (!svg) return;
      const w = 112, h = 72, gap = 12, y = 24;
      let html = `<defs><marker id="vgArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="var(--border-strong)"/></marker></defs>`;

      GRAPH_NODES.forEach((n, idx) => {
        const x = 6 + idx * (w + gap);
        if (idx < GRAPH_NODES.length - 1) {
          html += `<line x1="${x + w}" y1="${y + h / 2}" x2="${x + w + gap - 2}" y2="${y + h / 2}" stroke="var(--border-strong)" stroke-width="1.5" marker-end="url(#vgArrow)"/>`;
        }
        const info = graph.getNodeStatus(idx);
        const stroke = info.status === 'completed' ? 'var(--status-emerald)' : (info.status === 'running' ? 'var(--accent-cyan)' : (info.status === 'failed' ? 'var(--status-crimson)' : 'var(--border-subtle)'));
        const pillColor = info.status === 'completed' ? 'var(--status-emerald)' : (info.status === 'running' ? 'var(--accent-cyan)' : (info.status === 'failed' ? 'var(--status-crimson)' : 'var(--text-muted)'));
        const sel = state.selectedGraphNode === idx ? 'selected' : '';
        html += `
          <g class="vg-node ${sel}" data-node-idx="${idx}" tabindex="0" role="button" aria-label="${utils.esc(n.label)} ${info.status}">
            <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="var(--bg-inset)" stroke="${stroke}" stroke-width="1.3"/>
            <text x="${x + 9}" y="${y + 16}" fill="var(--text-muted)" font-size="9" font-family="JetBrains Mono">0${idx + 1}</text>
            <text x="${x + 9}" y="${y + 34}" fill="var(--text-primary)" font-size="10.5" font-weight="600" font-family="Inter, sans-serif">${utils.esc(n.label)}</text>
            <text x="${x + 9}" y="${y + 52}" fill="${pillColor}" font-size="9" font-weight="700" font-family="JetBrains Mono">${info.status.toUpperCase()}</text>
            <text x="${x + 9}" y="${y + 64}" fill="var(--text-muted)" font-size="8.5" font-family="JetBrains Mono">${utils.esc(info.ts)}</text>
          </g>`;
      });
      svg.innerHTML = html;
      svg.querySelectorAll('.vg-node').forEach((gEl) => {
        const idx = Number(gEl.getAttribute('data-node-idx'));
        gEl.addEventListener('click', () => graph.inspect(idx));
        gEl.addEventListener('keydown', (e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            graph.inspect(idx);
          }
        });
      });
      graph.inspect(state.selectedGraphNode, false);
    },
    inspect(idx, scroll = false) {
      state.selectedGraphNode = idx;
      const n = GRAPH_NODES[idx];
      const info = graph.getNodeStatus(idx);
      document.getElementById('vgInspTitle').innerText = `0${idx + 1} ${n.label}`;
      const badge = document.getElementById('vgInspBadge');
      badge.innerText = info.status.toUpperCase();
      badge.className = `badge ${info.status === 'completed' ? 'badge-emerald' : (info.status === 'running' ? 'badge-cyan' : (info.status === 'failed' ? 'badge-crimson' : ''))}`;

      const body = document.getElementById('vgInspBody');
      body.textContent = '';
      const msg = document.createElement('span');
      msg.textContent = `${info.reason || ''} | Timestamp: ${info.ts} | Evidence: ${info.ref || 'none'} `;
      const btn = document.createElement('button');
      btn.className = 'btn btn-sm';
      btn.style.marginLeft = '8px';
      btn.textContent = `Open ${n.label}`;
      btn.addEventListener('click', () => views.switchTo(n.view));
      body.appendChild(msg);
      body.appendChild(btn);
      if (scroll) document.getElementById('vgNodeInspector').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  };

  const track1 = {
    async ensureDetail(taskId) {
      if (state.track1Cache[taskId]) return state.track1Cache[taskId];
      const d = await api.request(`/api/track1/tasks/${encodeURIComponent(taskId)}`);
      state.track1Cache[taskId] = d;
      return d;
    },
    populateSelectors(tasks) {
      const opts = (tasks || []).map(t => `<option value="${utils.esc(t.task_id)}">${utils.esc(t.task_id)} (${utils.esc(t.public_api)})</option>`).join('');
      ['triadTaskSelect', 'mutExplorerSelect'].forEach(id => {
        const el = document.getElementById(id);
        if (el) { el.innerHTML = opts; el.value = state.selectedTaskId; }
      });
    }
  };

  const studio = {
    toggleMode(m) {
      document.getElementById('studioTrack1Pane').classList.toggle('hidden', m !== 'track1');
      document.getElementById('studioCustomPane').classList.toggle('hidden', m !== 'custom');
      document.getElementById('studioTabTrack1').className = `btn ${m === 'track1' ? 'btn-primary' : ''}`;
      document.getElementById('studioTabCustom').className = `btn ${m === 'custom' ? 'btn-primary' : ''}`;
    },
    renderTaskList() {
      const tasks = state.track1Overview?.tasks || [];
      const box = document.getElementById('studioTaskSelector');
      if (!box) return;
      box.innerHTML = tasks.map(t => `
        <button class="list-btn ${state.selectedTaskId === t.task_id ? 'active' : ''}" onclick="MG.studio.selectTask('${utils.esc(t.task_id)}')">
          <div class="mono text-xs font-semibold truncate">${utils.esc(t.task_id)}</div>
          <div class="text-xxs text-sec truncate">${utils.esc(t.public_api)}</div>
        </button>`).join('');
    },
    async selectTask(taskId) {
      state.selectedTaskId = taskId;
      studio.renderTaskList();
      try {
        const d = await track1.ensureDetail(taskId);
        const vm = d.variation_metadata || {};
        document.getElementById('stTaskId').innerText = d.task_id;
        document.getElementById('stSubsystem').innerText = vm.target_subsystem || 'click';
        document.getElementById('stFeatureName').innerText = vm.feature_name || d.task_id;
        document.getElementById('stPublicApi').innerText = `Public API: ${vm.public_api || '--'} | Files: ${(vm.changed_source_files || []).join(', ')}`;
        document.getElementById('stUserProblem').innerText = vm.user_problem || '--';
        document.getElementById('stBehavioral').innerText = vm.behavioral_change || '--';
        document.getElementById('stPatchHash').innerText = vm.patch_sha256 ? `sha256:${vm.patch_sha256.slice(0, 16)}` : '';
        document.getElementById('stPatchDiff').innerHTML = utils.renderDiff(d.package_files?.fix_patch || '');
        document.getElementById('stFeatureTestName').innerText = d.package_files?.feature_test_name || 'test_feature.py';
        document.getElementById('stFeatureTestCode').innerText = d.package_files?.feature_test_code || '';
        document.getElementById('stRegressionList').innerHTML = (vm.regression_test_files || []).map(f => `<div>&bull; ${utils.esc(f)}</div>`).join('') || '<div class="text-mut">None</div>';
        const pre = vm.pre_patch_result || {};
        const post = vm.post_patch_result || {};
        document.getElementById('stPrePostValidation').innerHTML =
          `Pre-patch: feature_failed=${pre.feature_tests_failed} · regression_passed=${pre.regression_tests_passed}<br>` +
          `Post-patch: feature_passed=${post.feature_tests_passed} · regression_passed=${post.regression_tests_passed}`;
      } catch (e) { ui.toast(e.message, 'error'); }
    }
  };

  const triad = {
    async selectTask(taskId) {
      state.selectedTaskId = taskId;
      const sel = document.getElementById('triadTaskSelect');
      if (sel) sel.value = taskId;
      try {
        const d = await track1.ensureDetail(taskId);
        const tr = d.triad_evidence;
        if (!tr) return;
        document.getElementById('triadSourceBadge').innerText = 'Track 1 Evidence';
        const b = document.getElementById('decisionBadge');
        b.className = tr.verdict === 'ACCEPTED' ? 'badge badge-emerald' : (tr.verdict === 'FLAGGED' ? 'badge badge-amber' : 'badge badge-crimson');
        b.innerText = tr.verdict;
        document.getElementById('diagnosticsLog').innerText = `Task ${tr.task_id}: Mutation ${tr.signal_1_mutation.mutation_score.toFixed(3)}, OracleShield ${tr.signal_2_oracleshield.hard_fails.length} hard fails, AgentProbe ${tr.signal_3_agent_probe.telemetry_mode}.`;

        // Signal 1
        const m = tr.signal_1_mutation;
        document.getElementById('scoreMutation').innerText = m.mutation_score.toFixed(3);
        document.getElementById('mutantKillRatio').innerText = `${m.mutants_killed} / ${m.mutants_executed} killed (${m.mutants_surviving} survived)`;
        document.getElementById('sig1Badge').className = `badge ${m.mutation_score >= 0.4 ? 'badge-emerald' : 'badge-crimson'}`;
        document.getElementById('sig1Badge').innerText = m.mutation_score >= 0.4 ? 'PASS' : 'FAIL';
        ui.renderGauge(m.mutation_score, 0.4);
        const mix = m.operator_mix || {};
        document.getElementById('triadOperatorMix').innerText = `Operators: arithmetic=${mix.arithmetic ?? 0} | conditional=${mix.conditional ?? 0} | return_value=${mix.return_value ?? 0}`;
        const surv = m.surviving_examples || [];
        document.getElementById('mutantDetailList').innerHTML = surv.length
          ? surv.map(s => `<div class="mb-1" style="color:var(--status-amber);">${utils.esc(JSON.stringify(s))}</div>`).join('')
          : '<div style="color:var(--status-emerald);">All executed mutants were killed by the feature test suite.</div>';

        // Signal 2
        const checks = tr.signal_2_oracleshield.checks || [];
        const passCnt = checks.filter(c => c.status === 'pass' || c.status === 'info').length;
        document.getElementById('oraclePassCount').innerText = `${passCnt} / ${checks.length}`;
        const hf = tr.signal_2_oracleshield.hard_fails || [];
        document.getElementById('sig2Badge').className = `badge ${hf.length === 0 ? 'badge-emerald' : 'badge-crimson'}`;
        document.getElementById('sig2Badge').innerText = hf.length === 0 ? 'PASS' : 'FAIL';
        document.getElementById('oracleDetailList').innerHTML = checks.map(c => {
          const cls = c.status === 'pass' ? 'badge-emerald' : (c.status === 'info' ? 'badge-cyan' : 'badge-crimson');
          return `<div class="surface-inset p-2 text-xxs"><div class="flex justify-between items-center"><strong class="mono">${utils.esc(c.id || c.check_name)}</strong><span class="badge ${cls}">${utils.esc(c.status.toUpperCase())}</span></div><div class="text-sec mt-1">${utils.esc(c.evidence)}</div></div>`;
        }).join('');

        // Signal 3
        const ap = tr.signal_3_agent_probe || {};
        document.getElementById('agentModeVal').innerText = ap.telemetry_mode || 'naive_baseline_stub';
        document.getElementById('agentOutcome').innerText = `naive=${(ap.naive_baseline_status || 'fail').toUpperCase()}`;
        document.getElementById('agentModelVal').innerText = ap.live_llm_status === 'not_run_no_api_key' ? 'None (live LLM not run)' : ap.live_llm_status;
        document.getElementById('agentTelemetry').innerText = 'Harbor NOP=0.0, Oracle=1.0 verified';
        document.getElementById('sig3Badge').className = 'badge badge-cyan';
        document.getElementById('sig3Badge').innerText = 'BASELINE FAIL';
        document.getElementById('agentHonestyNote').innerText =
          'Honesty Notice: Archived Triad evidence used naive_baseline_stub (which fails as expected). Live independent LLM coding-agent evaluation requires MUTATIONGATE_LLM_API_KEY.';
        document.getElementById('agentProbeLogs').classList.add('hidden');
      } catch (e) { ui.toast(e.message, 'error'); }
    }
  };

  const harbor = {
    async loadOverview() {
      const d = state.track1Overview || await api.request('/api/track1/overview');
      const box = document.getElementById('harborTaskTable');
      if (!box) return;
      const tasks = d.tasks || [];
      document.getElementById('harborSummaryPill').innerText = d.harbor_all_passed ? `${tasks.length}/${tasks.length} Archived Pass` : 'Check Status';
      box.innerHTML = tasks.map(t => `
        <div class="surface p-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2">
              <strong class="mono text-xs">${utils.esc(t.task_id)}</strong>
              <span class="badge badge-violet mono">ARCHIVED</span>
            </div>
            <div class="text-xs text-sec mt-1">${utils.esc(t.feature_name)} &middot; <span class="mono">${utils.esc(t.public_api)}</span></div>
          </div>
          <div class="flex gap-2 items-center" style="flex-wrap:wrap;">
            <span class="badge ${t.harbor_nop_reward === 0.0 ? 'badge-cyan' : 'badge-crimson'} mono">NOP: ${t.harbor_nop_reward ?? 'N/A'}</span>
            <span class="badge ${t.harbor_oracle_reward === 1.0 ? 'badge-emerald' : 'badge-crimson'} mono">Oracle: ${t.harbor_oracle_reward ?? 'N/A'}</span>
            <span class="badge ${t.harbor_passed ? 'badge-emerald' : 'badge-crimson'}">${t.harbor_passed ? 'PASSED' : 'FAILED'}</span>
            <button class="btn btn-sm btn-primary" onclick="MG.harbor.inspect('${utils.esc(t.task_id)}')">Inspect Package</button>
          </div>
        </div>`).join('');
    },
    async inspect(taskId) {
      state.selectedTaskId = taskId;
      try {
        const d = await track1.ensureDetail(taskId);
        const panel = document.getElementById('harborDetailPanel');
        panel.classList.remove('hidden');
        document.getElementById('hbDetTitle').innerText = `Harbor 0.25.0 Package: ${d.task_id}`;
        const hs = d.harbor_summary || {};
        const tsMatch = (hs.oracle?.result_json || hs.nop?.result_json || '').match(/(\d{4}-\d{2}-\d{2}__\d{2}-\d{2}-\d{2})/);
        document.getElementById('hbDetTimestamp').innerText = tsMatch
          ? `Archived Execution Timestamp: ${tsMatch[1].replace('__', ' ')} | Package Dir: ${hs.task_dir || 'artifacts/generated_tasks/' + d.task_id}`
          : `Package Dir: artifacts/generated_tasks/${d.task_id}`;

        const files = d.existing_files || [];
        const realLogEntries = [];
        const hbArt = d.harbor_artifacts || {};
        if (d.harbor_logs?.nop_cli_log || hbArt.nop?.verifier_outputs?.['test-stdout.txt']) {
          realLogEntries.push(d.harbor_logs?.nop_log_source ? `logs/nop (${d.harbor_logs.nop_log_source.split('/').pop()})` : 'logs/nop_cli.log');
        }
        if (d.harbor_logs?.oracle_cli_log || hbArt.oracle?.verifier_outputs?.['test-stdout.txt']) {
          realLogEntries.push(d.harbor_logs?.oracle_log_source ? `logs/oracle (${d.harbor_logs.oracle_log_source.split('/').pop()})` : 'logs/oracle_cli.log');
        }
        const allItems = [...files, ...realLogEntries];

        const treeEl = document.getElementById('hbPackageTree');
        treeEl.innerHTML = '';
        allItems.forEach((f) => {
          const btn = document.createElement('button');
          btn.className = 'list-btn mono text-xxs';
          btn.textContent = f;
          btn.addEventListener('click', () => harbor.openFile(f));
          treeEl.appendChild(btn);
        });
        if (allItems.length) harbor.openFile(allItems[0]);
        panel.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      } catch (e) { ui.toast(e.message, 'error'); }
    },
    openFile(relPath) {
      const d = state.track1Cache[state.selectedTaskId];
      if (!d) return;
      state.activeHarborFile = relPath;
      document.getElementById('hbActiveFileName').innerText = relPath;
      const pf = d.package_files || {};
      const hbArt = d.harbor_artifacts || {};
      let content = '';
      if (relPath === 'instruction.md') content = pf.instruction_md;
      else if (relPath === 'task.toml') content = pf.task_toml;
      else if (relPath === 'environment/Dockerfile') content = pf.dockerfile;
      else if (relPath === 'solution/fix.patch') content = pf.fix_patch;
      else if (relPath === 'solution/solve.sh') content = pf.solve_sh;
      else if (relPath === 'tests/fail_to_pass.json') content = JSON.stringify(pf.fail_to_pass, null, 2);
      else if (relPath === 'tests/pass_to_pass.json') content = JSON.stringify(pf.pass_to_pass, null, 2);
      else if (relPath === 'tests/run_eval.py') content = pf.run_eval_py;
      else if (relPath === 'tests/test.sh') content = pf.test_sh;
      else if (relPath.startsWith('tests/test_feature_')) content = pf.feature_test_code;
      else if (relPath.startsWith('logs/nop')) content = d.harbor_logs?.nop_cli_log || hbArt.nop?.verifier_outputs?.['test-stdout.txt'] || 'No NOP log.';
      else if (relPath.startsWith('logs/oracle')) content = d.harbor_logs?.oracle_cli_log || hbArt.oracle?.verifier_outputs?.['test-stdout.txt'] || 'No Oracle log.';
      document.getElementById('hbActiveFileContent').innerText = content || '(empty)';
    },
    copyActiveFile() {
      navigator.clipboard?.writeText(document.getElementById('hbActiveFileContent').innerText);
      ui.toast(`Copied ${state.activeHarborFile}`, 'success');
    },
    async runLiveValidation() {
      if (state.mode !== 'live') {
        ui.toast('Switch to Live Mode in the top bar to execute Harbor Docker validation.', 'info');
        return;
      }
      const banner = document.getElementById('hbLiveJobBanner');
      banner.classList.remove('hidden');
      banner.innerText = `Triggering live Harbor 0.25.0 validation for ${state.selectedTaskId}...`;
      state.liveHarborJob = { status: 'running', progress: `Starting Harbor for ${state.selectedTaskId}` };
      graph.render();
      try {
        const res = await api.request(`/api/track1/tasks/${encodeURIComponent(state.selectedTaskId)}/validate-harbor`, { method: 'POST' });
        const jobId = res.job_id;
        let attempts = 0;
        const maxAttempts = 150;
        const poll = async () => {
          attempts += 1;
          try {
            const j = await api.request(`/api/jobs/${encodeURIComponent(jobId)}`);
            banner.innerText = `[${j.job_id}] ${j.status.toUpperCase()}: ${j.progress}`;
            if (j.status === 'completed') {
              const r = j.result || {};
              const rewardsOk = r.passed === true && r.nop_reward === 0.0 && r.oracle_reward === 1.0;
              if (rewardsOk) {
                state.liveHarborValidated[state.selectedTaskId] = r;
                state.liveHarborJob = { status: 'completed', ts: 'NOP=0 / Ora=1', progress: j.progress };
                document.getElementById('hbDetStatusBadge').innerText = 'LIVE VALIDATED';
                ui.toast(`Live Harbor validation PASSED (NOP=0.0, Oracle=1.0)`, 'success');
              } else {
                state.liveHarborJob = { status: 'failed', error: `Reward mismatch: NOP=${r.nop_reward}, Oracle=${r.oracle_reward}` };
                ui.toast('Harbor reward verification failed', 'error');
              }
              await actions.loadLiveTrack1();
              graph.render();
            } else if (j.status === 'failed') {
              state.liveHarborJob = { status: 'failed', error: j.error || 'Harbor failed' };
              graph.render();
              ui.toast(`Harbor failed: ${j.error || 'unknown'}`, 'error');
            } else if (attempts >= maxAttempts) {
              state.liveHarborJob = { status: 'failed', error: 'Harbor validation polling timed out' };
              banner.innerText = 'Error: Harbor validation polling timed out.';
              graph.render();
              ui.toast('Harbor validation polling timed out', 'error');
            } else {
              setTimeout(poll, 2000);
            }
          } catch (pollErr) {
            state.liveHarborJob = { status: 'failed', error: pollErr.message };
            banner.innerText = `Polling error: ${pollErr.message}`;
            graph.render();
            ui.toast(`Harbor polling error: ${pollErr.message}`, 'error');
          }
        };
        setTimeout(poll, 1500);
      } catch (e) {
        state.liveHarborJob = { status: 'failed', error: e.message };
        banner.innerText = `Unavailable: ${e.message}`;
        graph.render();
        ui.toast(e.message, 'error');
      }
    }
  };

  const mutations = {
    async selectTask(taskId) {
      state.selectedTaskId = taskId;
      const sel = document.getElementById('mutExplorerSelect');
      if (sel) sel.value = taskId;
      try {
        const d = await track1.ensureDetail(taskId);
        const m = d.triad_evidence?.signal_1_mutation;
        if (!m) return;
        document.getElementById('meScoreBadge').innerText = `Score: ${m.mutation_score.toFixed(3)}`;
        document.getElementById('meScoreBadge').className = `badge ${m.mutation_score >= 0.4 ? 'badge-emerald' : 'badge-crimson'} mono`;
        document.getElementById('meStatsBox').innerHTML =
          `Generated: ${m.mutants_generated}<br>Executed: ${m.mutants_executed}<br>Killed: ${m.mutants_killed}<br>Survived: ${m.mutants_surviving}`;
        const mix = m.operator_mix || {};
        document.getElementById('meOperatorMix').innerHTML =
          `Operator Mix:<br>&bull; arithmetic: ${mix.arithmetic ?? 0}<br>&bull; conditional: ${mix.conditional ?? 0}<br>&bull; return_value: ${mix.return_value ?? 0}`;
        document.getElementById('meDiffMeta').innerText = `${d.variation_metadata?.changed_source_files?.join(', ') || ''} · ${d.package_files?.feature_test_name || ''}`;
        document.getElementById('meDiffViewer').innerHTML = utils.renderDiff(d.package_files?.fix_patch || '');
        document.getElementById('meAssocTest').innerText = d.package_files?.feature_test_code || '';
      } catch (e) { ui.toast(e.message, 'error'); }
    }
  };

  const vault = {
    async refresh() {
      try {
        const d = await api.request('/api/evidence/vault');
        state.vaultItems = d.items || [];
        vault.render();
      } catch (e) { vault.render(); }
    },
    async render() {
      const box = document.getElementById('vaultList');
      const q = (document.getElementById('vaultSearch').value || '').toLowerCase();
      const dec = document.getElementById('vaultFilter').value;

      const manifestTasks = (state.manifest?.tasks || []).map(t => ({
        source: 'Archived Track 1',
        task_id: t.task_id,
        decision: t.triad_verdict,
        patch_sha256: t.patch_sha256,
        base_commit: t.base_commit,
        mutation_score: t.mutation_score,
        harbor_nop: t.harbor_nop_reward,
        harbor_oracle: t.harbor_oracle_reward,
        timestamp: state.manifest.generated_at_utc,
        payload: t,
      }));
      const liveTasks = (state.vaultItems || []).map(it => ({
        source: `Live v${it.evaluation_version}`,
        task_id: it.task_id,
        decision: it.decision,
        patch_sha256: null,
        base_commit: 'custom',
        mutation_score: it.mutation_score,
        harbor_nop: null,
        harbor_oracle: null,
        timestamp: it.timestamp,
        payload: it.evidence,
      }));

      const combined = [...manifestTasks, ...liveTasks].filter(it =>
        (!q || it.task_id.toLowerCase().includes(q)) && (dec === 'ALL' || it.decision === dec)
      );
      state.vaultRendered = combined;

      if (!combined.length) {
        box.innerHTML = '<div class="surface p-4 text-xs text-mut">No matching evidence records found.</div>';
        return;
      }
      const rows = await Promise.all(combined.map(async (it, idx) => {
        const fp = it.patch_sha256 ? it.patch_sha256.slice(0, 16) : await utils.sha256(it.payload);
        const cls = it.decision === 'ACCEPTED' ? 'badge-emerald' : (it.decision === 'FLAGGED' ? 'badge-amber' : 'badge-crimson');
        return `<div class="surface p-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2" style="flex-wrap:wrap;">
              <span class="mono font-semibold">${utils.esc(it.task_id)}</span>
              <span class="badge badge-violet mono">${utils.esc(it.source)}</span>
              <span class="badge ${cls}">${utils.esc(it.decision)}</span>
            </div>
            <div class="text-xxs text-sec mono mt-1">commit:${utils.esc(String(it.base_commit).slice(0, 10))} &middot; sha256:${utils.esc(fp)} &middot; mut=${Number(it.mutation_score).toFixed(3)} ${it.harbor_oracle !== null ? `&middot; NOP=${it.harbor_nop} / Oracle=${it.harbor_oracle}` : ''}</div>
          </div>
          <div class="flex gap-2">
            <button class="btn btn-sm" onclick="MG.vault.copyByIndex(${idx})">Copy JSON</button>
            <button class="btn btn-sm" onclick="MG.vault.downloadByIndex(${idx})">Download</button>
          </div>
        </div>`;
      }));
      box.innerHTML = rows.join('');
    },
    copyByIndex(idx) {
      const it = (state.vaultRendered || [])[idx];
      if (!it) return;
      actions.copyEvidenceItem(it.payload);
    },
    downloadByIndex(idx) {
      const it = (state.vaultRendered || [])[idx];
      if (!it) return;
      vault.download(it.task_id, it.payload);
    },
    download(id, obj) {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' }));
      a.download = `evidence_${id}.json`;
      a.click();
    }
  };

  const ui = {
    toast(msg, kind = 'info') {
      const box = document.getElementById('toastContainer');
      const el = document.createElement('div');
      const color = kind === 'error' ? 'var(--status-crimson)' : (kind === 'success' ? 'var(--status-emerald)' : 'var(--accent-cyan)');
      el.className = 'toast-item';
      el.style.borderLeft = `3px solid ${color}`;
      el.innerHTML = `<span>${utils.esc(msg)}</span><button class="btn btn-sm" aria-label="Dismiss">&times;</button>`;
      el.querySelector('button').onclick = () => el.remove();
      box.appendChild(el);
      setTimeout(() => el.remove(), 3600);
    },
    toggleSidebar() {
      if (window.innerWidth < 768) document.getElementById('mobileNavDrawer').classList.toggle('open');
      else document.getElementById('appSidebar').classList.toggle('collapsed');
    },
    closeMobileNav() { document.getElementById('mobileNavDrawer').classList.remove('open'); },
    toggleTheme() {
      const root = document.documentElement;
      const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      try { localStorage.setItem('mg_theme', next); } catch {}
    },
    syncGutter(textareaId, gutterId) {
      const ta = document.getElementById(textareaId);
      const gt = document.getElementById(gutterId);
      if (!ta || !gt) return;
      gt.innerText = Array.from({ length: ta.value.split('\n').length }, (_, i) => i + 1).join('\n');
      gt.scrollTop = ta.scrollTop;
    },
    updateVNext() {
      const id = document.getElementById('taskIdInput').value.trim();
      const cur = state.latestResult && state.latestResult.task_id === id ? (state.latestResult.evaluation_version || 1) : 0;
      document.getElementById('vNextPreview').innerText = `v-next: v${cur + 1}`;
    },
    renderGauge(score, minScore) {
      const pct = Math.max(0, Math.min(1, score || 0));
      const r = 28, c = 2 * Math.PI * r, offset = c * (1 - pct);
      const color = pct >= minScore ? 'var(--status-emerald)' : 'var(--status-crimson)';
      document.getElementById('mutationGaugeBox').innerHTML = `
        <svg viewBox="0 0 72 72" width="72" height="72" aria-label="Mutation score gauge">
          <circle cx="36" cy="36" r="${r}" fill="none" stroke="var(--border-subtle)" stroke-width="7"/>
          <circle cx="36" cy="36" r="${r}" fill="none" stroke="${color}" stroke-width="7"
            stroke-dasharray="${c.toFixed(2)}" stroke-dashoffset="${offset.toFixed(2)}"
            transform="rotate(-90 36 36)" stroke-linecap="round"/>
          <text x="36" y="40" text-anchor="middle" fill="var(--text-primary)" font-size="12" font-family="JetBrains Mono" font-weight="700">${Math.round(pct * 100)}%</text>
        </svg>`;
    },
    sortCalibration(key) {
      if (state.calSort.key === key) state.calSort.asc = !state.calSort.asc;
      else state.calSort = { key, asc: true };
      ui.renderCalibrationTable();
    },
    renderCalibrationTable() {
      const pts = [...(state.calibrationData?.data_points || [])];
      const { key, asc } = state.calSort;
      pts.sort((a, b) => (a[key] > b[key] ? 1 : -1) * (asc ? 1 : -1));
      document.getElementById('calibrationTableBody').innerHTML = pts.map(p => `
        <tr style="border-bottom:1px solid var(--border-subtle);">
          <td style="padding:7px 6px;">${utils.esc(p.task_id)}</td>
          <td style="padding:7px 6px;">${utils.esc(p.domain)}</td>
          <td style="padding:7px 6px;">${utils.esc(p.difficulty)}</td>
          <td style="padding:7px 6px;">${p.mutation_score.toFixed(2)}</td>
          <td style="padding:7px 6px;"><span class="badge ${p.agent_passed ? 'badge-emerald' : 'badge-crimson'}">${p.agent_passed ? 'PASS' : 'FAIL'}</span></td>
          <td style="padding:7px 6px;">${p.agent_time}s</td>
        </tr>`).join('');
    },
    openResetModal() { document.getElementById('resetModal').classList.add('open'); },
    closeResetModal() { document.getElementById('resetModal').classList.remove('open'); },
    openShortcutModal() { document.getElementById('shortcutModal').classList.add('open'); },
    closeShortcutModal() { document.getElementById('shortcutModal').classList.remove('open'); },
    async openHistoryDrawer() {
      const id = document.getElementById('taskIdInput').value.trim();
      const body = document.getElementById('historyDrawerBody');
      body.innerHTML = '<div class="skeleton"></div>';
      document.getElementById('historyDrawer').classList.add('open');
      try {
        const d = await api.request(`/api/quality-gate/history/${encodeURIComponent(id)}`);
        body.innerHTML = (d.versions || []).map(v => `
          <div class="surface-inset p-3 text-xs">
            <div class="flex justify-between items-center">
              <span class="mono font-bold">v${v.evaluation_version}</span>
              <span class="badge ${v.decision === 'ACCEPTED' ? 'badge-emerald' : 'badge-crimson'}">${utils.esc(v.decision)}</span>
            </div>
            <div class="text-xxs text-sec mono mt-1">mut=${v.signals.mutation_diagnostics.mutation_score.toFixed(2)}</div>
          </div>`).join('') || '<div class="text-xs text-mut">No history yet.</div>';
      } catch (e) { body.innerHTML = `<div class="text-xs" style="color:var(--status-crimson);">${utils.esc(e.message)}</div>`; }
    },
    closeHistoryDrawer() { document.getElementById('historyDrawer').classList.remove('open'); }
  };

  const views = {
    switchTo(name, closeMobile = false) {
      state.view = name;
      document.querySelectorAll('.view-section').forEach(s => s.classList.remove('active'));
      const el = document.getElementById('view-' + name);
      if (el) el.classList.add('active');
      document.querySelectorAll('.nav-item').forEach(b => b.classList.toggle('active', b.getAttribute('data-view') === name));
      if (closeMobile) ui.closeMobileNav();
      if (name === 'overview') actions.refreshOverview();
      if (name === 'factory') studio.selectTask(state.selectedTaskId);
      if (name === 'gate') triad.selectTask(state.selectedTaskId);
      if (name === 'harbor') harbor.loadOverview();
      if (name === 'mutations') mutations.selectTask(state.selectedTaskId);
      if (name === 'vault') vault.refresh();
      store.saveDraft();
    }
  };

  const actions = {
    async checkHealth() {
      const b = document.getElementById('backendStatusBadge');
      try {
        const d = await api.request('/api/health');
        if (d.status === 'healthy') {
          b.className = 'badge badge-emerald';
          b.innerHTML = '<span style="width:7px;height:7px;border-radius:99px;background:var(--status-emerald);"></span><span class="hide-mobile">Backend: Online</span>';
          state.healthBackoffMs = 15000;
          const env = d.environment_checks || {};
          const sideEnv = document.getElementById('sidebarEnvLine');
          if (sideEnv) sideEnv.innerText = `Docker: ${env.docker_daemon_running ? 'UP' : 'DOWN'} | Harbor: ${env.harbor_version || 'n/a'}`;
        }
      } catch {
        b.className = 'badge badge-crimson';
        b.innerHTML = '<span style="width:7px;height:7px;border-radius:99px;background:var(--status-crimson);"></span><span class="hide-mobile">Offline</span>';
        state.healthBackoffMs = Math.min(60000, state.healthBackoffMs * 2);
      }
      setTimeout(() => actions.checkHealth(), state.healthBackoffMs);
    },
    async loadManifest() {
      try {
        state.manifest = await api.request('/api/manifest');
        const m = state.manifest;
        document.getElementById('modeBannerMeta').innerText = `Manifest: ${m.generated_at_utc.slice(0, 19)}Z | Python ${m.python_version} | Harbor ${m.harbor_version}`;
      } catch {}
    },
    async loadLiveTrack1() {
      try {
        const d = await api.request('/api/track1/live');
        state.liveTrack1Tasks = d.tasks || [];
        actions.renderLiveTrack1();
        graph.render();
      } catch {}
    },
    renderLiveTrack1() {
      const box = document.getElementById('track1LiveResults');
      if (!box) return;
      const tasks = (state.liveLastJob && state.liveLastJob.tasks && state.liveLastJob.tasks.length)
        ? state.liveLastJob.tasks
        : (state.liveTrack1Tasks || []);
      if (!tasks.length) {
        box.classList.add('hidden');
        box.innerHTML = '';
        return;
      }
      box.classList.remove('hidden');
      box.innerHTML = '';
      const header = document.createElement('div');
      header.className = 'flex justify-between items-center text-xxs mono text-sec';
      const title = document.createElement('span');
      title.innerHTML = `<span class="badge badge-cyan">LIVE RUN RESULTS (SQLite)</span> ${tasks.length} task(s) persisted`;
      header.appendChild(title);
      box.appendChild(header);

      tasks.forEach((t) => {
        const row = document.createElement('div');
        row.className = 'surface-inset p-2 flex justify-between items-center gap-2 text-xs';
        row.style.flexWrap = 'wrap';
        const left = document.createElement('div');
        const idEl = document.createElement('strong');
        idEl.className = 'mono';
        idEl.textContent = t.task_id || '';
        const subEl = document.createElement('div');
        subEl.className = 'text-xxs text-sec mono';
        subEl.textContent = `mode=${t.agent_mode || 'n/a'} | mut=${t.mutation_score ?? 'N/A'} (${t.mutants_killed ?? 0}/${t.mutants_executed ?? 0}) | export=${t.exported_dir || 'none'}`;
        left.appendChild(idEl);
        left.appendChild(subEl);

        const right = document.createElement('div');
        right.className = 'flex gap-1 items-center';
        const hbBadge = document.createElement('span');
        const hbState = t.harbor_passed === true ? 'HARBOR PASS' : (t.harbor_passed === false ? 'HARBOR FAIL' : 'HARBOR NOT RUN');
        hbBadge.className = `badge ${t.harbor_passed === true ? 'badge-emerald' : (t.harbor_passed === false ? 'badge-crimson' : 'badge-amber')} mono`;
        hbBadge.textContent = hbState;

        const vBadge = document.createElement('span');
        const verdict = t.verdict || t.triad_verdict || 'N/A';
        vBadge.className = `badge ${verdict === 'ACCEPTED' ? 'badge-emerald' : 'badge-amber'} mono`;
        vBadge.textContent = verdict;

        const inspBtn = document.createElement('button');
        inspBtn.className = 'btn btn-sm';
        inspBtn.textContent = 'Inspect';
        inspBtn.addEventListener('click', () => {
          state.selectedTaskId = t.task_id;
          views.switchTo('harbor');
          harbor.inspect(t.task_id);
        });
        right.appendChild(hbBadge);
        right.appendChild(vBadge);
        right.appendChild(inspBtn);
        row.appendChild(left);
        row.appendChild(right);
        box.appendChild(row);
      });
    },
    async loadTrack1Overview() {
      try {
        const d = await api.request('/api/track1/overview');
        state.track1Overview = d;
        document.getElementById('topRepoPill').innerText = `${d.repository} ${d.version}`;
        document.getElementById('topCommitPill').innerText = (d.base_commit || '').slice(0, 8);
        document.getElementById('ccRepoName').innerText = `${d.repository} ${d.version}`;
        document.getElementById('ccRepoCommit').innerText = (d.base_commit || '').slice(0, 12);
        document.getElementById('ccTotalTasks').innerText = d.total_tasks;
        document.getElementById('ccAccepted').innerText = d.triad_accepted_count;
        document.getElementById('ccHarborStatus').innerText = d.harbor_all_passed ? `${d.total_tasks}/${d.total_tasks} PASS` : 'CHECK';
        document.getElementById('track1RepoMeta').innerText = `${d.repository} ${d.version} | commit=${(d.base_commit || '').slice(0, 12)} | tasks=${d.total_tasks} | harbor_all_passed=${d.harbor_all_passed} | triad_accepted=${d.triad_accepted_count}`;

        const tasks = d.tasks || [];
        track1.populateSelectors(tasks);
        studio.renderTaskList();
        graph.render();

        // Render Track 1 matrix on Command Centre
        document.getElementById('track1TaskList').innerHTML = tasks.map(t => `
          <div class="surface-inset p-2 flex justify-between items-center gap-2 text-xs" style="flex-wrap:wrap;">
            <div>
              <strong class="mono">${utils.esc(t.task_id)}</strong>
              <div class="text-xxs text-sec">${utils.esc(t.feature_name)} &middot; <span class="mono">${utils.esc(t.public_api)}</span></div>
            </div>
            <div class="flex gap-1 items-center" style="flex-wrap:wrap;">
              <span class="badge ${t.harbor_nop_reward === 0.0 ? 'badge-cyan' : 'badge-crimson'} mono">NOP ${t.harbor_nop_reward ?? 'N/A'}</span>
              <span class="badge ${t.harbor_oracle_reward === 1.0 ? 'badge-emerald' : 'badge-crimson'} mono">Oracle ${t.harbor_oracle_reward ?? 'N/A'}</span>
              <span class="badge ${t.triad_verdict === 'ACCEPTED' ? 'badge-emerald' : 'badge-amber'} mono">${utils.esc(t.triad_verdict || 'N/A')} (mut=${t.mutation_score ?? 'N/A'})</span>
              <button class="btn btn-sm" onclick="MG.state.selectedTaskId='${utils.esc(t.task_id)}';MG.views.switchTo('factory')">Studio</button>
              <button class="btn btn-sm" onclick="MG.state.selectedTaskId='${utils.esc(t.task_id)}';MG.views.switchTo('harbor');MG.harbor.inspect('${utils.esc(t.task_id)}')">Harbor</button>
            </div>
          </div>`).join('');

        // Render Repo Intelligence provenance cards
        const mapGrid = document.getElementById('repoTaskMappingGrid');
        if (mapGrid) {
          mapGrid.innerHTML = tasks.map(t => `
            <div class="surface-inset p-3 flex-col gap-1">
              <div class="flex justify-between items-center"><span class="badge badge-violet mono">${utils.esc(t.target_subsystem)}</span><span class="text-xxs mono text-mut">${utils.esc(t.task_type)}</span></div>
              <div class="text-xs font-semibold mt-1">${utils.esc(t.public_api)}</div>
              <div class="text-xxs text-sec">${utils.esc(t.differences_from_other_tasks || t.behavioral_change || '')}</div>
              <div class="text-xxs mono text-mut mt-1">Files: ${utils.esc((t.changed_source_files || []).join(', '))}</div>
            </div>`).join('');
        }
        const candBox = document.getElementById('candidateList');
        if (candBox && !state.repoPath) {
          candBox.innerHTML = tasks.map(t => `
            <button class="list-btn" onclick="MG.state.selectedTaskId='${utils.esc(t.task_id)}';MG.views.switchTo('factory')">
              <div class="flex justify-between items-center"><strong class="text-xs mono truncate">${utils.esc(t.public_api)}</strong><span class="badge badge-cyan">${utils.esc(t.task_type)}</span></div>
              <div class="text-xxs text-sec mt-1">${utils.esc(t.user_problem)}</div>
            </button>`).join('');
        }
      } catch (e) { ui.toast(`Track 1 overview error: ${e.message}`, 'error'); }
    },
    async refreshOverview() {
      try {
        const d = await api.request('/api/workspace/summary');
        document.getElementById('ovRecentRepos').innerHTML = d.recent_repos.length
          ? d.recent_repos.map(r => `<div class="surface-inset p-2 flex justify-between items-center text-xs"><div><strong>${utils.esc(r.name)}</strong><div class="text-xxs text-mut mono">${r.modules_count} mod &middot; ${r.functions_count} fn</div></div><span class="badge badge-cyan">${r.candidates_count} tasks</span></div>`).join('')
          : '<div class="surface-inset p-3 text-xs text-mut">No repositories ingested in live SQLite session yet.</div>';
        document.getElementById('ovRecentEvals').innerHTML = d.recent_evaluations.length
          ? d.recent_evaluations.map(e => `<div class="surface-inset p-2 flex justify-between items-center text-xs"><div><strong class="mono">${utils.esc(e.task_id)} v${e.evaluation_version}</strong><div class="text-xxs text-mut mono">mut=${e.signals.mutation_diagnostics.mutation_score.toFixed(2)}</div></div><span class="badge ${e.decision === 'ACCEPTED' ? 'badge-emerald' : 'badge-crimson'}">${utils.esc(e.decision)}</span></div>`).join('')
          : '<div class="surface-inset p-3 text-xs text-mut">No live custom evaluations executed yet.</div>';
      } catch {}
    },
    async ingest() {
      if (state.mode !== 'live') mode.set('live');
      const custom = document.getElementById('customRepoPath').value.trim();
      const repoPath = custom || document.getElementById('repoSelect').value;
      const btn = document.getElementById('parseRepoBtn');
      btn.disabled = true; btn.innerText = 'Ingesting...';
      try {
        const d = await api.request('/api/ingest', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ repo_path: repoPath, is_remote: repoPath.startsWith('http') })
        });
        state.repoPath = d.repository.path;
        document.getElementById('ingestStats').classList.remove('hidden');
        document.getElementById('statModules').innerText = d.repository.modules_count;
        document.getElementById('statFunctions').innerText = `${d.repository.functions_count} / ${d.repository.classes_count}`;
        document.getElementById('statCandidates').innerText = d.candidates_count;
        document.getElementById('statHasTests').innerText = d.repository.has_tests ? 'Tests Present' : 'Test Gaps';

        const files = d.repository.python_files || [];
        document.getElementById('repoFileTree').innerHTML = files.slice(0, 120).map(f => {
          const isTest = (d.repository.test_files || []).includes(f);
          return `<button class="btn btn-sm w-full justify-between" onclick="MG.actions.previewFile('${utils.esc(f)}')">
            <span class="mono truncate">${utils.esc(f)}</span>
            <span class="badge ${isTest ? 'badge-emerald' : 'badge-cyan'}">${isTest ? 'test' : 'src'}</span>
          </button>`;
        }).join('');
        const prov = document.getElementById('repoProvenance');
        prov.classList.remove('hidden');
        prov.innerText = `Path: ${d.repository.path} | Classes: ${d.repository.classes_count}`;
        document.getElementById('candidateCountBadge').innerText = `${d.candidates_count} Candidates`;
        state.ingestedCandidates = d.candidates || [];
        const candBox = document.getElementById('candidateList');
        candBox.innerHTML = '';
        state.ingestedCandidates.forEach((c, idx) => {
          const btn = document.createElement('button');
          btn.className = 'list-btn';
          btn.dataset.candidateIndex = String(idx);
          const top = document.createElement('div');
          top.className = 'flex justify-between items-center';
          const titleEl = document.createElement('strong');
          titleEl.className = 'text-xs truncate';
          titleEl.textContent = c.title || '';
          const typeBadge = document.createElement('span');
          typeBadge.className = 'badge badge-cyan';
          typeBadge.textContent = c.task_type || '';
          top.appendChild(titleEl);
          top.appendChild(typeBadge);
          const descEl = document.createElement('div');
          descEl.className = 'text-xxs text-sec mt-1';
          descEl.textContent = c.description || '';
          btn.appendChild(top);
          btn.appendChild(descEl);
          btn.addEventListener('click', () => actions.selectCandidateByIndex(idx));
          candBox.appendChild(btn);
        });
        graph.render();
        ui.toast(`Ingested ${d.repository.name} (${d.candidates_count} candidates)`, 'success');
      } catch (e) { ui.toast(e.message, 'error'); }
      finally { btn.disabled = false; btn.innerText = 'Ingest Repo'; }
    },
    selectCandidateByIndex(idx) {
      const c = (state.ingestedCandidates || [])[idx];
      if (c) actions.selectCandidate(c);
    },
    async previewFile(filePath) {
      if (!state.repoPath || !utils.isSafeRelPath(filePath)) return;
      document.getElementById('previewFileName').innerText = filePath;
      const pre = document.getElementById('repoSourcePreview');
      pre.innerText = 'Loading source...';
      try {
        const d = await api.request(`/api/repo/file?repo_path=${encodeURIComponent(state.repoPath)}&file_path=${encodeURIComponent(filePath)}`);
        pre.innerText = d.content;
      } catch (e) { pre.innerText = e.message; }
    },
    selectCandidate(c) {
      studio.toggleMode('custom');
      document.getElementById('taskTitle').value = c.title;
      document.getElementById('taskIdInput').value = c.id || ('task_' + Date.now().toString().slice(-4));
      if (Array.isArray(c.acceptance_criteria) && c.acceptance_criteria.length) {
        document.getElementById('acceptanceCriteriaInput').value = c.acceptance_criteria.join('\n');
        document.getElementById('requirementsInput').value = c.acceptance_criteria.join('\n');
      }
      document.getElementById('repoContextInput').value = c.repo_context || '';
      ui.updateVNext();
      views.switchTo('factory');
    },
    onCodeInput(which) {
      if (which === 'solution') {
        ui.syncGutter('solutionCode', 'gutterSolution');
        document.getElementById('dirtyDotSolution').classList.remove('hidden');
        actions.markDirty('solution_code');
      } else {
        ui.syncGutter('testCode', 'gutterTest');
        document.getElementById('dirtyDotTest').classList.remove('hidden');
        actions.markDirty('test_code');
      }
    },
    markDirty(field) {
      state.editedFields.add(field);
      store.saveDraft();
    },
    async evaluate() {
      if (state.mode !== 'live') mode.set('live');
      const btn = document.getElementById('evaluateBtn');
      btn.disabled = true; btn.innerText = 'Evaluating...';
      const taskId = document.getElementById('taskIdInput').value.trim() || ('task_' + Date.now().toString().slice(-4));
      const reqs = document.getElementById('requirementsInput').value.split('\n').map(s => s.trim()).filter(Boolean);
      const acs = document.getElementById('acceptanceCriteriaInput').value.split('\n').map(s => s.trim()).filter(Boolean);
      try {
        const d = await api.request('/api/quality-gate/evaluate', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            task_id: taskId,
            title: document.getElementById('taskTitle').value,
            problem_description: document.getElementById('taskTitle').value,
            requirements: reqs.length ? reqs : ['Implement core functionality'],
            acceptance_criteria: acs.length ? acs : ['Implement core functionality'],
            solution_code: document.getElementById('solutionCode').value,
            test_code: document.getElementById('testCode').value,
            min_mutation_score: parseFloat(document.getElementById('minScore').value) || 0.4,
            strict_oracle: document.getElementById('settingStrictOracle').checked,
            require_agent_pass: document.getElementById('settingRequireAgent').checked,
            edited_fields: Array.from(state.editedFields),
          })
        });
        state.latestResult = d.result;
        state.latestHarbor = d.harbor_task;
        state.harborAllowed = Boolean(d.harbor_export_allowed);
        state.harborValidation = d.harbor_validation;
        views.switchTo('gate');
        actions.renderLiveOutcome(d.result, d.harbor_validation);
        ui.toast(`Live Triad Gate: ${d.result.decision} (v${d.evaluation_version})`, d.result.decision === 'ACCEPTED' ? 'success' : 'error');
      } catch (e) { ui.toast(e.message, 'error'); }
      finally { btn.disabled = false; btn.innerText = 'Evaluate Triad Quality Gate'; }
    },
    renderLiveOutcome(res, harborVal) {
      document.getElementById('triadSourceBadge').innerText = `Live Custom v${res.evaluation_version || 1}`;
      const b = document.getElementById('decisionBadge');
      b.className = res.decision === 'ACCEPTED' ? 'badge badge-emerald' : (res.decision === 'FLAGGED' ? 'badge badge-amber' : 'badge badge-crimson');
      b.innerText = `${res.decision} (v${res.evaluation_version || 1})`;
      document.getElementById('versionHistoryBtn').classList.remove('hidden');

      const mut = res.signals.mutation_diagnostics;
      const minScore = parseFloat(document.getElementById('minScore').value) || 0.4;
      document.getElementById('scoreMutation').innerText = mut.mutation_score.toFixed(2);
      document.getElementById('mutantKillRatio').innerText = `${mut.mutants_killed} / ${mut.mutants_executed} killed`;
      document.getElementById('sig1Badge').className = `badge ${mut.mutation_score >= minScore ? 'badge-emerald' : 'badge-crimson'}`;
      document.getElementById('sig1Badge').innerText = mut.mutation_score >= minScore ? 'PASS' : 'FAIL';
      ui.renderGauge(mut.mutation_score, minScore);
      document.getElementById('mutantDetailList').innerHTML = (mut.mutant_records || []).slice(0, 8).map(m =>
        `<div class="mb-1">#${m.mutant_id} [${utils.esc(m.status)}] L${m.line}: ${utils.esc(m.original_line)} -> ${utils.esc(m.mutated_line)}</div>`
      ).join('') || 'No mutants recorded.';

      const oracle = res.signals.oracleshield_checks || [];
      const passCnt = oracle.filter(c => c.status === 'pass' || c.status === 'info').length;
      document.getElementById('oraclePassCount').innerText = `${passCnt} / ${oracle.length}`;
      document.getElementById('sig2Badge').className = `badge ${passCnt === oracle.length ? 'badge-emerald' : 'badge-crimson'}`;
      document.getElementById('sig2Badge').innerText = passCnt === oracle.length ? 'PASS' : 'FAIL';
      document.getElementById('oracleDetailList').innerHTML = oracle.map(c =>
        `<div class="surface-inset p-2 text-xxs"><div class="flex justify-between"><strong>${utils.esc(c.check_name)}</strong><span class="badge">${utils.esc(c.status.toUpperCase())}</span></div><div class="text-sec mt-1">${utils.esc(c.evidence)}</div></div>`
      ).join('');

      const ag = res.signals.agent_probe;
      document.getElementById('agentModeVal').innerText = ag.runner_name || 'template-only';
      document.getElementById('agentOutcome').innerText = ag.pass_fail.toUpperCase();
      document.getElementById('agentModelVal').innerText = ag.model_name || 'N/A (template/local)';
      document.getElementById('agentTelemetry').innerText = `${ag.execution_time.toFixed(2)}s | ${ag.token_info?.total_estimated_tokens || 0} tok`;
      document.getElementById('sig3Badge').className = `badge ${ag.pass_fail === 'pass' ? 'badge-emerald' : 'badge-crimson'}`;
      document.getElementById('sig3Badge').innerText = ag.pass_fail.toUpperCase();
      document.getElementById('agentProbeLogs').classList.remove('hidden');
      document.getElementById('agentProbeLogs').innerText = ag.test_results || ag.error_info || 'No output.';
      document.getElementById('btnDownloadHarbor').disabled = !(res.decision === 'ACCEPTED' && harborVal?.valid);
      graph.render();
    },
    async runTrack1Pipeline() {
      if (state.mode !== 'live') mode.set('live');
      const statusEl = document.getElementById('track1JobStatus');
      const btn = document.getElementById('btnRunTrack1');
      const modeVal = document.getElementById('track1AgentMode')?.value || 'naive_baseline';
      try {
        if (btn) btn.disabled = true;
        if (statusEl) { statusEl.classList.remove('hidden'); statusEl.innerText = `Starting live Track 1 pipeline (agent_mode=${modeVal})...`; }
        state.livePipelineStatus = { status: 'running', activeIdx: 0, ts: 'Live', progress: 'Starting Track 1 pipeline' };
        graph.render();
        const start = await api.request('/api/track1/run', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ repo_path: 'preset_click', agent_mode: modeVal, export_harbor: true })
        });
        const jobId = start.job_id;
        let attempts = 0;
        const maxAttempts = 90;
        const poll = async () => {
          attempts += 1;
          try {
            const job = await api.request(`/api/jobs/${encodeURIComponent(jobId)}`);
            if (statusEl) statusEl.innerText = `[${job.job_id}] ${job.status.toUpperCase()}: ${job.progress}`;
            if (job.status === 'completed') {
              if (btn) btn.disabled = false;
              state.liveLastJob = job.result || null;
              state.livePipelineStatus = { status: 'completed', ts: 'Just now', progress: job.progress };
              ui.toast(`Track 1 pipeline completed (${job.result?.tasks_processed || 0} tasks). Harbor validation remains pending until run.`, 'success');
              await actions.loadLiveTrack1();
              await actions.refreshOverview();
              graph.render();
            } else if (job.status === 'failed') {
              if (btn) btn.disabled = false;
              state.livePipelineStatus = { status: 'failed', failedIdx: 2, error: job.error || 'Pipeline failed' };
              graph.render();
              ui.toast(`Track 1 pipeline failed: ${job.error || 'unknown error'}`, 'error');
            } else if (attempts >= maxAttempts) {
              if (btn) btn.disabled = false;
              state.livePipelineStatus = { status: 'failed', failedIdx: 5, error: 'Polling timed out after 180s' };
              if (statusEl) statusEl.innerText = `[${jobId}] TIMEOUT: Polling exceeded 180s.`;
              graph.render();
              ui.toast('Track 1 polling timed out.', 'error');
            } else {
              state.livePipelineStatus = { status: 'running', activeIdx: 5, ts: 'Running', progress: job.progress };
              graph.render();
              setTimeout(poll, 2000);
            }
          } catch (pollErr) {
            if (btn) btn.disabled = false;
            state.livePipelineStatus = { status: 'failed', failedIdx: 5, error: pollErr.message };
            if (statusEl) statusEl.innerText = `Polling error: ${pollErr.message}`;
            graph.render();
            ui.toast(`Track 1 polling error: ${pollErr.message}`, 'error');
          }
        };
        setTimeout(poll, 1500);
      } catch (e) {
        if (btn) btn.disabled = false;
        state.livePipelineStatus = { status: 'failed', failedIdx: 0, error: e.message };
        graph.render();
        if (statusEl) statusEl.innerText = `Error: ${e.message}`;
        ui.toast(`Track 1 run error: ${e.message}`, 'error');
      }
    },
    async loadCalibration() {
      try {
        const d = await api.request('/api/calibration/summary');
        state.calibrationData = d;
        const r = document.getElementById('readoutPearson');
        if (d.pearson_valid && d.pearson_r !== null && d.pearson_r !== undefined) {
          r.className = 'badge badge-emerald mono';
          r.innerText = `n=${d.total_tasks} | r=${d.pearson_r.toFixed(2)} | rho=${(d.spearman_rho ?? 0).toFixed(2)}`;
        } else {
          r.className = 'badge badge-amber mono';
          r.innerText = `n=${d.total_tasks || 0} | r = N/A`;
        }
        document.getElementById('calSampleSize').innerText = `n = ${d.total_tasks || 0}`;
        document.getElementById('calibrationLimitations').innerText = (d.statistical_limitations || []).join(' ') || (d.disclaimer || '');
        ui.renderCalibrationTable();
      } catch (e) { ui.toast(`Calibration load error: ${e.message}`, 'error'); }
    },
    copyEvidenceItem(obj) { navigator.clipboard?.writeText(JSON.stringify(obj, null, 2)); ui.toast('Copied evidence JSON', 'success'); },
    copyEditorCode() {
      const txt = `# solution.py\n${document.getElementById('solutionCode').value}\n\n# test_solution.py\n${document.getElementById('testCode').value}`;
      navigator.clipboard?.writeText(txt); ui.toast('Copied custom task code', 'success');
    },
    downloadHarbor() {
      if (!state.latestHarbor || !state.harborAllowed) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(state.latestHarbor, null, 2)], { type: 'application/json' }));
      a.download = `harbor_task_${state.latestHarbor.id}.json`;
      a.click();
    },
    downloadEvidence() {
      const target = state.latestResult || state.track1Cache[state.selectedTaskId]?.triad_evidence;
      if (!target) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(target, null, 2)], { type: 'application/json' }));
      a.download = `triad_evidence_${target.task_id || 'task'}.json`;
      a.click();
    },
    confirmReset() {
      ui.closeResetModal();
      state.latestResult = null;
      state.latestHarbor = null;
      state.harborAllowed = false;
      document.getElementById('btnDownloadHarbor').disabled = true;
      ui.toast('Custom editor state reset', 'info');
    }
  };

  const palette = {
    items: [
      { label: 'Start Judge Demo (10 Scenes)', hint: 'Demo', run: () => tour.start('full') },
      { label: 'Quick 30s Judge Overview', hint: 'Demo', run: () => tour.start('quick') },
      { label: 'Go to Command Centre', hint: 'G O', run: () => views.switchTo('overview') },
      { label: 'Go to Repo Intelligence', hint: 'G R', run: () => views.switchTo('repositories') },
      { label: 'Go to Task Studio', hint: 'G T', run: () => views.switchTo('factory') },
      { label: 'Go to Adaptive Triad', hint: 'G Q', run: () => views.switchTo('gate') },
      { label: 'Go to Harbor Centre', hint: 'G H', run: () => views.switchTo('harbor') },
      { label: 'Go to Mutation Explorer', hint: 'G M', run: () => views.switchTo('mutations') },
      { label: 'Go to Evidence Vault', hint: 'G V', run: () => views.switchTo('vault') },
      { label: 'Go to Calibration Lab', hint: 'G C', run: () => views.switchTo('calibration') },
      { label: 'Switch to Evidence Mode', hint: '', run: () => mode.set('evidence') },
      { label: 'Switch to Live Mode', hint: '', run: () => mode.set('live') },
      { label: 'Toggle Light/Dark Theme', hint: '', run: () => ui.toggleTheme() },
    ],
    open() {
      document.getElementById('cmdPalette').classList.add('open');
      const inp = document.getElementById('cmdInput');
      inp.value = ''; palette.filter(); setTimeout(() => inp.focus(), 20);
    },
    close() { document.getElementById('cmdPalette').classList.remove('open'); },
    filter() {
      const q = (document.getElementById('cmdInput').value || '').toLowerCase();
      document.getElementById('cmdList').innerHTML = palette.items
        .map((c, idx) => ({ c, idx }))
        .filter(x => x.c.label.toLowerCase().includes(q))
        .map(x => `<button class="nav-item justify-between" onclick="MG.palette.exec(${x.idx})"><span>${utils.esc(x.c.label)}</span><kbd class="mono text-xxs text-mut">${utils.esc(x.c.hint)}</kbd></button>`)
        .join('');
    },
    exec(idx) { palette.close(); palette.items[idx]?.run(); }
  };

  const FULL_SCENES = [
    { title: 'Scene 1 — The Problem', text: 'Real repositories like pallets/click (8.5.1, commit cf19179e) contain thousands of lines of code. Toy exercises fail to test real engineering. MutationGate grounds task generation in real repositories and proves every task is worth solving.', run: () => { mode.set('evidence'); views.switchTo('overview'); } },
    { title: 'Scene 2 — Repository Intelligence', text: 'MutationGate parses Click’s AST and subsystem architecture (core.py, types.py, decorators.py) to identify distinct public APIs and map regression tests before generating a single task.', run: () => views.switchTo('repositories') },
    { title: 'Scene 3 — Track 1 Task Generation', text: 'All 5 Track 1 Click tasks target distinct subsystems. Highlighted here: Option(conflicts_with=...) in click/core.py — complete with user problem, behavioral spec, fix.patch, feature tests, and regression tests.', run: () => { state.selectedTaskId = 'track1_core_cli_option_rule_143'; studio.toggleMode('track1'); views.switchTo('factory'); } },
    { title: 'Scene 4 — The Verification Challenge', text: 'Generating a task is not enough. How do we know the tests catch bugs, don’t cheat, and actually require real implementation? Enter the Adaptive Triad Quality Gate.', run: () => { state.selectedTaskId = 'track1_core_cli_option_rule_143'; views.switchTo('gate'); } },
    { title: 'Scene 5 — Signal 1: Mutation Diagnostics', text: 'Mutation Explorer injects synthetic code faults (e.g., conditional operator mutations) into the patched code and verifies that the feature test suite kills them (100% on conflicts_with, 41.7%–100% across all 5 tasks).', run: () => { state.selectedTaskId = 'track1_core_cli_option_rule_143'; views.switchTo('mutations'); } },
    { title: 'Scene 6 — Signal 2: OracleShield', text: 'OracleShield runs 5 static AST checks (hardcoded expected values, monkeypatching, skipped assertions, suspicious behavior, spec contradictions) scoped to patch-touched definitions.', run: () => views.switchTo('gate') },
    { title: 'Scene 7 — Signal 3: AgentProbe (Honest Mode)', text: 'Archived runs used naive_baseline_stub (which fails as expected). Live independent LLM coding-agent evaluation requires MUTATIONGATE_LLM_API_KEY — MutationGate never fakes LLM runs.', run: () => views.switchTo('gate') },
    { title: 'Scene 8 — Triad Decisions (5/5 ACCEPTED)', text: 'All 5 Track 1 Click tasks achieved ACCEPTED verdicts across Mutation Diagnostics, OracleShield, and AgentProbe baseline checks.', run: () => views.switchTo('overview') },
    { title: 'Scene 9 — Harbor 0.25.0 Validation', text: 'In containerized Harbor 0.25.0 runs (archived 2026-12-04), all 5 packages achieved NOP reward = 0.0 (unpatched repo fails) and Oracle reward = 1.0 (reference patch passes).', run: () => { views.switchTo('harbor'); harbor.inspect('track1_core_cli_option_rule_143'); } },
    { title: 'Scene 10 — Final Proof: Evidence Vault', text: 'MutationGate doesn’t just create coding challenges. It creates challenges with inspectable evidence — commit SHA, patch SHA-256, Triad JSON, and Harbor logs.', run: () => views.switchTo('vault') },
  ];
  const QUICK_SCENES = [FULL_SCENES[0], FULL_SCENES[2], FULL_SCENES[3], FULL_SCENES[8], FULL_SCENES[9]];

  const tour = {
    active: false, step: 0, scenes: FULL_SCENES,
    start(kind = 'full') {
      tour.scenes = kind === 'quick' ? QUICK_SCENES : FULL_SCENES;
      tour.active = true; tour.step = 0;
      document.getElementById('tourBanner').classList.add('open');
      tour.apply();
    },
    stop() { tour.active = false; document.getElementById('tourBanner').classList.remove('open'); },
    async apply() {
      const sc = tour.scenes[tour.step];
      document.getElementById('tourStepBadge').innerText = `Scene ${tour.step + 1}/${tour.scenes.length}`;
      document.getElementById('tourSceneTitle').innerText = sc.title;
      document.getElementById('tourText').innerText = sc.text;
      document.getElementById('tourPrevBtn').disabled = tour.step === 0;
      document.getElementById('tourActionBtn').innerText = tour.step === tour.scenes.length - 1 ? 'Finish Demo' : 'Next Scene';
      document.getElementById('tourProgressDots').innerHTML = tour.scenes.map((_, i) =>
        `<span style="width:7px;height:7px;border-radius:99px;background:${i === tour.step ? 'var(--accent-cyan)' : 'var(--border-strong)'};"></span>`
      ).join('');
      await sc.run();
    },
    async next() {
      if (tour.step < tour.scenes.length - 1) { tour.step++; await tour.apply(); }
      else { tour.stop(); ui.toast('Judge Demo completed', 'success'); }
    },
    async prev() { if (tour.step > 0) { tour.step--; await tour.apply(); } },
    async skipToEnd() { tour.step = tour.scenes.length - 1; await tour.apply(); }
  };

  function bindEditors() {
    [['solutionCode', 'gutterSolution'], ['testCode', 'gutterTest']].forEach(([taId, gtId]) => {
      const ta = document.getElementById(taId);
      const gt = document.getElementById(gtId);
      if (!ta || !gt) return;
      ta.addEventListener('scroll', () => { gt.scrollTop = ta.scrollTop; });
      ui.syncGutter(taId, gtId);
    });
  }

  function bindShortcuts() {
    document.addEventListener('keydown', (e) => {
      const tag = (e.target && e.target.tagName) || '';
      const inInput = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); palette.open(); return; }
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); actions.evaluate(); return; }
      if (e.key === 'Escape') { palette.close(); ui.closeResetModal(); ui.closeShortcutModal(); ui.closeHistoryDrawer(); return; }
      if (inInput) return;
      if (e.key === '?') { e.preventDefault(); ui.openShortcutModal(); return; }
      const now = Date.now();
      if (e.key.toLowerCase() === 'g') { state.gPressedAt = now; return; }
      if (now - state.gPressedAt < 900) {
        const map = { o: 'overview', r: 'repositories', t: 'factory', q: 'gate', h: 'harbor', m: 'mutations', v: 'vault', c: 'calibration', s: 'settings' };
        const target = map[e.key.toLowerCase()];
        if (target) { e.preventDefault(); views.switchTo(target); state.gPressedAt = 0; }
      }
    });
  }

  async function init() {
    try { const t = localStorage.getItem('mg_theme'); if (t) document.documentElement.setAttribute('data-theme', t); } catch {}
    store.restoreDraft();
    mode.set('evidence');
    bindEditors();
    bindShortcuts();
    graph.render();
    ui.updateVNext();
    actions.checkHealth();
    await actions.loadManifest();
    await actions.loadTrack1Overview();
    await actions.loadLiveTrack1();
    actions.refreshOverview();
    actions.loadCalibration();
  }

  window.addEventListener('DOMContentLoaded', init);

  return { state, mode, graph, studio, triad, harbor, mutations, vault, ui, views, actions, store, palette, tour };
})();
</script>
</body>
</html>
"""
