"""MutationGate Developer Workbench UI (SPA served by FastAPI).

Frontend Contract (all data comes from real FastAPI endpoints):
- GET  /api/health                       -> { status, service, version, milestones_verified }
- GET  /api/workspace/summary            -> { repos_analyzed, candidates_generated, tasks_evaluated, accepted_count, rejected_count, flagged_count, recent_repos, recent_evaluations, attention_tasks }
- POST /api/ingest                       -> { success, repository: { name, path, language, has_tests, python_files, test_files, modules, functions, classes, modules_count, functions_count, classes_count }, candidates_count, candidates }
- GET  /api/repo/file                    -> { repo_path, file_path, content }
- POST /api/quality-gate/evaluate        -> { success, result, harbor_task, harbor_export_allowed, harbor_validation: { valid, errors }, evaluation_version, previous_versions_count }
- GET  /api/quality-gate/history/{id}    -> { task_id, versions_count, versions }
- GET  /api/calibration/summary          -> { total_tasks, sample_size, mean_mutation_score, mean_agent_pass_rate, pearson_r, spearman_rho, pearson_valid, spearman_valid, pearson_status, variation, statistical_limitations, data_points }
- GET  /api/calibration/chart            -> image/png
- GET  /api/evidence/vault               -> { total_items, items }
"""


def render_workbench_html() -> str:
    """Return the complete self-contained MutationGate Developer Workbench HTML."""
    return r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MutationGate — Adaptive Triad Quality Gate &amp; Coding Task Factory</title>
<style>
:root[data-theme="dark"] {
  --bg-canvas: #090B10;
  --bg-surface: #11141C;
  --bg-elevated: #161B26;
  --bg-inset: #0C0F16;
  --bg-glass: rgba(17, 20, 28, 0.82);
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
  --grid-dot: rgba(148, 163, 184, 0.06);
  --elev-1: 0 1px 2px rgba(0,0,0,0.4);
  --elev-2: 0 4px 12px rgba(0,0,0,0.45);
  --elev-3: 0 12px 28px rgba(0,0,0,0.6);
}
:root[data-theme="light"] {
  --bg-canvas: #F4F6FA;
  --bg-surface: #FFFFFF;
  --bg-elevated: #F8FAFC;
  --bg-inset: #F1F5F9;
  --bg-glass: rgba(255, 255, 255, 0.88);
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
  --elev-1: 0 1px 2px rgba(15,23,42,0.06);
  --elev-2: 0 4px 12px rgba(15,23,42,0.08);
  --elev-3: 0 12px 28px rgba(15,23,42,0.14);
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

/* Surfaces & Elevation */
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

/* Layout */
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
  width: 224px; flex-shrink: 0;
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
.nav-list { display: flex; flex-direction: column; gap: 4px; }
.nav-item {
  display: flex; align-items: center; gap: 10px;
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
.nav-num { font-size: 11px; opacity: 0.75; width: 18px; text-align: center; }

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
.btn-primary:hover:not(:disabled) { opacity: 0.9; background: var(--accent-cyan); }
.btn-danger { color: var(--status-crimson); border-color: rgba(244,63,94,0.35); }
.btn-sm { padding: 4px 9px; font-size: 11px; min-height: 26px; }

.input {
  width: 100%; padding: 7px 10px; border-radius: 8px;
  background: var(--bg-inset); color: var(--text-primary);
  border: 1px solid var(--border-subtle); font-size: 12px;
}
.input:focus { border-color: var(--accent-cyan); outline: none; }
label.field-label { display: block; font-size: 11px; font-weight: 500; color: var(--text-secondary); margin-bottom: 4px; }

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
.grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
.grid-12 { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; }
.col-4 { grid-column: span 4; }
.col-5 { grid-column: span 5; }
.col-7 { grid-column: span 7; }
.col-8 { grid-column: span 8; }

.view-section { display: none; }
.view-section.active { display: block; animation: viewFade 0.16s ease-out; }
@keyframes viewFade { from { opacity: 0; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }

/* Timeline */
.timeline-grid { display: grid; grid-template-columns: repeat(9, minmax(0, 1fr)); gap: 8px; }
.tl-node {
  padding: 8px; border-radius: 8px; background: var(--bg-inset);
  border: 1px solid var(--border-subtle); cursor: pointer;
  display: flex; flex-direction: column; gap: 4px; text-align: left;
  transition: border-color 0.15s, background 0.15s;
}
.tl-node:hover { border-color: var(--border-strong); }
.tl-node.running { border-color: var(--accent-cyan); animation: pulseBorder 1.1s infinite; }
.tl-node.pass { border-color: rgba(16,185,129,0.45); }
.tl-node.fail { border-color: rgba(244,63,94,0.45); }
@keyframes pulseBorder { 0%, 100% { box-shadow: 0 0 0 0 rgba(34,211,238,0.25); } 50% { box-shadow: 0 0 0 3px rgba(34,211,238,0.12); } }

/* Code Editor with Gutter */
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

/* Mutant Strip */
.mutant-strip { display: flex; flex-wrap: wrap; gap: 5px; }
.mutant-cell {
  min-width: 28px; height: 24px; padding: 0 6px; border-radius: 5px;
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

/* Modals & Drawers */
.backdrop {
  position: fixed; inset: 0; z-index: 60; background: rgba(0, 0, 0, 0.65);
  display: none; align-items: center; justify-content: center; padding: 16px;
}
.backdrop.open { display: flex; }
.drawer-right {
  position: fixed; top: 0; right: 0; bottom: 0; width: min(460px, 100vw); z-index: 65;
  background: var(--bg-surface); border-left: 1px solid var(--border-strong);
  box-shadow: var(--elev-3); padding: 20px; display: none; flex-direction: column; gap: 12px;
}
.drawer-right.open { display: flex; }

/* Tour Spotlight */
.tour-banner {
  position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); z-index: 70;
  width: min(560px, calc(100vw - 24px));
  background: var(--bg-surface); border: 1px solid var(--accent-cyan);
  border-radius: 12px; box-shadow: var(--elev-3); padding: 14px 16px;
  display: none;
}
.tour-banner.open { display: block; }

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
.mobile-drawer {
  position: fixed; inset: 0; z-index: 55; background: rgba(0,0,0,0.6); display: none;
}
.mobile-drawer.open { display: flex; }
.mobile-drawer-panel {
  width: 260px; height: 100%; background: var(--bg-surface);
  border-right: 1px solid var(--border-subtle); padding: 16px;
}

/* Utilities */
.flex { display: flex; } .flex-col { display: flex; flex-direction: column; }
.items-center { align-items: center; } .justify-between { justify-content: space-between; }
.gap-1 { gap: 4px; } .gap-2 { gap: 8px; } .gap-3 { gap: 12px; } .gap-4 { gap: 16px; }
.p-2 { padding: 8px; } .p-3 { padding: 12px; } .p-4 { padding: 16px; }
.mt-1 { margin-top: 4px; } .mt-2 { margin-top: 8px; } .mt-3 { margin-top: 12px; } .mt-4 { margin-top: 16px; }
.mb-2 { margin-bottom: 8px; } .mb-3 { margin-bottom: 12px; }
.text-xs { font-size: 12px; } .text-xxs { font-size: 11px; } .text-sm { font-size: 13px; }
.text-lg { font-size: 18px; } .text-2xl { font-size: 24px; }
.font-semibold { font-weight: 600; } .font-bold { font-weight: 700; }
.text-sec { color: var(--text-secondary); } .text-mut { color: var(--text-muted); }
.truncate { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hidden { display: none !important; }
.w-full { width: 100%; }
.scroll-y { overflow-y: auto; max-height: 280px; }

/* Responsive */
@media (max-width: 1120px) {
  .grid-5 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .grid-3 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .timeline-grid { grid-template-columns: repeat(5, minmax(0, 1fr)); }
  .col-4, .col-5, .col-7, .col-8 { grid-column: span 12; }
}
@media (max-width: 767px) {
  .sidebar { display: none; }
  .main-content { padding: 14px; }
  .grid-5, .grid-3, .grid-2 { grid-template-columns: 1fr; }
  .timeline-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .btn, .nav-item { min-height: 44px; }
  .hide-mobile { display: none !important; }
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
      <button id="sidebarToggleBtn" class="btn btn-sm" onclick="MG.ui.toggleSidebar()" aria-label="Toggle navigation">&#9776;</button>
      <div class="flex items-center gap-2">
        <span class="badge badge-cyan mono" style="font-size:13px;padding:3px 8px;">&Omega;</span>
        <span class="font-bold text-sm">MutationGate</span>
        <span class="badge badge-violet hide-mobile">Triad Quality Gate</span>
      </div>
      <div class="hide-mobile flex items-center gap-2 text-xs text-sec" style="padding-left:10px;border-left:1px solid var(--border-subtle);">
        <span>Workspace:</span>
        <span id="topWorkspaceName" class="mono font-semibold" style="color:var(--text-primary);">No repo ingested</span>
      </div>
    </div>

    <div class="flex items-center gap-2">
      <button id="judgeModeBtn" class="btn btn-sm" onclick="MG.tour.toggle()" title="Start 3-minute guided Judge Mode tour">Judge Mode</button>
      <button class="btn btn-sm" onclick="MG.palette.open()" title="Open Command Palette (Ctrl+K)">
        <span>Cmd</span>
        <kbd class="mono text-xxs" style="opacity:0.75;">Ctrl+K</kbd>
      </button>
      <div id="backendStatusBadge" class="badge" role="status" aria-live="polite">
        <span style="width:7px;height:7px;border-radius:99px;background:var(--status-amber);"></span>
        <span class="hide-mobile">Checking...</span>
      </div>
      <div id="oracleStatusBadge" class="badge badge-cyan hide-mobile">OracleShield: Active</div>
      <button id="themeToggleBtn" class="btn btn-sm" onclick="MG.ui.toggleTheme()" aria-label="Toggle light or dark theme">Theme</button>
    </div>
  </header>

  <div class="workspace-body">
    <!-- DESKTOP / TABLET SIDEBAR -->
    <aside id="appSidebar" class="sidebar" aria-label="Primary Navigation">
      <nav class="nav-list">
        <button class="nav-item active" data-view="overview" onclick="MG.views.switchTo('overview')"><span class="nav-num mono">01</span><span class="nav-label">Overview</span></button>
        <button class="nav-item" data-view="repositories" onclick="MG.views.switchTo('repositories')"><span class="nav-num mono">02</span><span class="nav-label">Repositories</span></button>
        <button class="nav-item" data-view="factory" onclick="MG.views.switchTo('factory')"><span class="nav-num mono">03</span><span class="nav-label">Task Factory</span></button>
        <button class="nav-item" data-view="gate" onclick="MG.views.switchTo('gate')"><span class="nav-num mono">04</span><span class="nav-label">Quality Gate</span></button>
        <button class="nav-item" data-view="calibration" onclick="MG.views.switchTo('calibration')"><span class="nav-num mono">05</span><span class="nav-label">Calibration Lab</span></button>
        <button class="nav-item" data-view="vault" onclick="MG.views.switchTo('vault')"><span class="nav-num mono">06</span><span class="nav-label">Evidence Vault</span></button>
        <button class="nav-item" data-view="settings" onclick="MG.views.switchTo('settings')"><span class="nav-num mono">07</span><span class="nav-label">Settings</span></button>
      </nav>
      <div class="sidebar-meta text-xxs text-mut" style="padding-top:12px;border-top:1px solid var(--border-subtle);">
        <div>Format: <span class="mono" style="color:var(--text-primary);">harbor-task-v1</span></div>
        <div>Terminal-Bench Ready</div>
        <div class="mt-1">Press <kbd class="mono">?</kbd> for shortcuts</div>
      </div>
    </aside>

    <!-- MOBILE DRAWER -->
    <div id="mobileNavDrawer" class="mobile-drawer" role="dialog" aria-modal="true" aria-label="Mobile Navigation">
      <div class="mobile-drawer-panel flex-col gap-2">
        <div class="flex justify-between items-center mb-2">
          <span class="font-semibold">Navigation</span>
          <button class="btn btn-sm" onclick="MG.ui.closeMobileNav()">Close</button>
        </div>
        <button class="nav-item" data-view="overview" onclick="MG.views.switchTo('overview', true)">01 Overview</button>
        <button class="nav-item" data-view="repositories" onclick="MG.views.switchTo('repositories', true)">02 Repositories</button>
        <button class="nav-item" data-view="factory" onclick="MG.views.switchTo('factory', true)">03 Task Factory</button>
        <button class="nav-item" data-view="gate" onclick="MG.views.switchTo('gate', true)">04 Quality Gate</button>
        <button class="nav-item" data-view="calibration" onclick="MG.views.switchTo('calibration', true)">05 Calibration Lab</button>
        <button class="nav-item" data-view="vault" onclick="MG.views.switchTo('vault', true)">06 Evidence Vault</button>
        <button class="nav-item" data-view="settings" onclick="MG.views.switchTo('settings', true)">07 Settings</button>
      </div>
    </div>

    <!-- MAIN WORKSPACE -->
    <main id="mainWorkspace" class="main-content">

      <!-- 1. OVERVIEW COMMAND CENTRE -->
      <section id="view-overview" class="view-section active">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Overview Command Centre</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Live telemetry from ingested repositories and Triad Quality Gate evaluations.</p>
          </div>
          <div class="flex gap-2">
            <button class="btn btn-primary" onclick="MG.views.switchTo('repositories')">Ingest a repository</button>
            <button class="btn" onclick="MG.views.switchTo('factory')">Open Task Studio</button>
          </div>
        </div>

        <div class="grid-5 mb-3">
          <div class="surface p-3"><div class="text-xxs text-sec">Repositories Analyzed</div><div id="ovRepos" class="text-2xl font-bold mono tabular mt-1">0</div></div>
          <div class="surface p-3"><div class="text-xxs text-sec">Candidates Generated</div><div id="ovCandidates" class="text-2xl font-bold mono tabular mt-1" style="color:var(--accent-cyan);">0</div></div>
          <div class="surface p-3"><div class="text-xxs text-sec">Accepted Tasks</div><div id="ovAccepted" class="text-2xl font-bold mono tabular mt-1" style="color:var(--status-emerald);">0</div></div>
          <div class="surface p-3"><div class="text-xxs text-sec">Rejected Tasks</div><div id="ovRejected" class="text-2xl font-bold mono tabular mt-1" style="color:var(--status-crimson);">0</div></div>
          <div class="surface p-3"><div class="text-xxs text-sec">Flagged Tasks</div><div id="ovFlagged" class="text-2xl font-bold mono tabular mt-1" style="color:var(--status-amber);">0</div></div>
        </div>

        <!-- Guided 3-step empty state when no activity exists -->
        <div id="ovGuidedEmpty" class="surface-hero p-4 mb-3">
          <div class="text-sm font-semibold mb-2">Verification Workflow (3 Steps)</div>
          <div class="grid-3">
            <div class="surface-inset p-3">
              <div class="badge badge-cyan mono mb-1">Step 1</div>
              <div class="font-semibold">Ingest Repository</div>
              <div class="text-xs text-sec mt-1">Parse Python AST modules, detect test gaps, and extract grounded candidate tasks.</div>
            </div>
            <div class="surface-inset p-3">
              <div class="badge badge-violet mono mb-1">Step 2</div>
              <div class="font-semibold">Author or Repair Task</div>
              <div class="text-xs text-sec mt-1">Refine requirements, acceptance criteria, reference solution, and pytest suite in Task Studio.</div>
            </div>
            <div class="surface-inset p-3">
              <div class="badge badge-emerald mono mb-1">Step 3</div>
              <div class="font-semibold">Run Triad Quality Gate</div>
              <div class="text-xs text-sec mt-1">Qualify with Mutation Diagnostics, OracleShield AST checks, and Agent Probe before Harbor export.</div>
            </div>
          </div>
        </div>

        <div class="grid-2">
          <div class="surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Recent Repositories</h2>
              <button class="btn btn-sm" onclick="MG.actions.refreshOverview()">Refresh</button>
            </div>
            <div id="ovRecentRepos" class="flex-col gap-2">
              <div class="surface-inset p-3 text-xs text-mut">No repositories ingested in this session yet.</div>
            </div>
          </div>
          <div class="surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Attention Queue &amp; Recent Evaluations</h2>
            </div>
            <div id="ovRecentEvals" class="flex-col gap-2">
              <div class="surface-inset p-3 text-xs text-mut">No evaluations executed yet.</div>
            </div>
          </div>
        </div>

        <div class="surface p-4 mt-3" id="track1FactoryPanel">
          <div class="flex justify-between items-center gap-2 mb-2" style="flex-wrap:wrap;">
            <div>
              <h2 class="text-sm font-semibold" style="margin:0;">Track 1 Harbor 0.25.0 Task Factory &amp; Docker Validation</h2>
              <div id="track1RepoMeta" class="text-xxs text-sec mono mt-1">Loading Track 1 repository &amp; Harbor status...</div>
            </div>
            <div class="flex gap-2 items-center">
              <span id="track1EnvBadges" class="text-xxs mono text-sec"></span>
              <select id="track1AgentMode" class="select text-xxs" style="width:auto;padding:4px 8px;">
                <option value="naive_baseline">AgentProbe: naive_baseline</option>
                <option value="template-only">AgentProbe: template-only</option>
                <option value="llm">AgentProbe: llm (live API key)</option>
              </select>
              <button class="btn btn-primary btn-sm" id="btnRunTrack1" onclick="MG.actions.runTrack1Pipeline()">Run Track 1 Pipeline</button>
              <button class="btn btn-sm" onclick="MG.actions.loadTrack1Overview()">Refresh Track 1</button>
            </div>
          </div>
          <div id="track1JobStatus" class="surface-inset p-2 mb-2 text-xxs mono hidden"></div>
          <div id="track1TaskList" class="flex-col gap-2">
            <div class="surface-inset p-3 text-xs text-mut">No Track 1 Harbor packages loaded yet.</div>
          </div>
          <div id="track1TaskInspector" class="surface-inset p-3 mt-3 hidden">
            <div class="flex justify-between items-center mb-2">
              <strong id="t1InspTitle" class="mono text-xs">Task Inspector</strong>
              <button class="btn btn-sm" onclick="document.getElementById('track1TaskInspector').classList.add('hidden')">Close</button>
            </div>
            <div class="grid-2">
              <div>
                <div class="text-xxs text-sec mb-1">instruction.md</div>
                <pre id="t1InspInstruction" class="surface p-2 text-xxs mono" style="max-height:180px;overflow:auto;white-space:pre-wrap;"></pre>
                <div class="text-xxs text-sec mt-2 mb-1">solution/fix.patch</div>
                <pre id="t1InspPatch" class="surface p-2 text-xxs mono" style="max-height:180px;overflow:auto;white-space:pre-wrap;"></pre>
              </div>
              <div>
                <div class="text-xxs text-sec mb-1">task.toml &amp; Test Lists</div>
                <pre id="t1InspToml" class="surface p-2 text-xxs mono" style="max-height:140px;overflow:auto;white-space:pre-wrap;"></pre>
                <div class="text-xxs text-sec mt-2 mb-1">Harbor NOP / Oracle Docker Logs</div>
                <pre id="t1InspLogs" class="surface p-2 text-xxs mono" style="max-height:220px;overflow:auto;white-space:pre-wrap;"></pre>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 2. REPOSITORY INTELLIGENCE -->
      <section id="view-repositories" class="view-section">
        <div class="mb-3">
          <h1 class="text-lg font-bold" style="margin:0;">Repository Intelligence</h1>
          <p class="text-xs text-sec" style="margin:2px 0 0;">AST-grounded module discovery, test-gap markers, candidate extraction, and source preview.</p>
        </div>

        <div class="surface p-4 mb-3">
          <div class="grid-12" style="align-items:end;">
            <div class="col-5">
              <label class="field-label" for="repoSelect">Preset Repository</label>
              <select id="repoSelect" class="input">
                <option value="preset_click">pallets/click 8.5.1 (Track 1 Approved Repo)</option>
                <option value="preset_calculator">Calculator Core (5 Funcs, Test Gaps)</option>
                <option value="preset_package">Modular Package (3 Modules, 8 Funcs)</option>
              </select>
            </div>
            <div class="col-5">
              <label class="field-label" for="customRepoPath">Or Custom Local Path / Git URL</label>
              <input id="customRepoPath" class="input mono" type="text" placeholder="Leave blank for preset, or enter path/URL">
            </div>
            <div class="col-2" style="grid-column:span 2;">
              <button id="parseRepoBtn" class="btn btn-primary w-full" onclick="MG.actions.ingest()">Parse Repo</button>
            </div>
          </div>
          <div id="ingestStats" class="grid-4 hidden mt-3" style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;">
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Modules</div><div id="statModules" class="text-sm font-bold mono tabular">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Functions</div><div id="statFunctions" class="text-sm font-bold mono tabular">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Candidates</div><div id="statCandidates" class="text-sm font-bold mono tabular" style="color:var(--accent-cyan);">0</div></div>
            <div class="surface-inset p-2"><div class="text-xxs text-mut">Test Coverage</div><div id="statHasTests" class="text-sm font-bold mono">--</div></div>
          </div>
        </div>

        <div class="grid-12">
          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Files &amp; AST Symbols</h2>
              <span id="repoLangBadge" class="badge">python</span>
            </div>
            <div id="repoFileTree" class="flex-col gap-1 scroll-y">
              <div class="surface-inset p-3 text-xs text-mut">Parse a repository to inspect its files.</div>
            </div>
            <div id="repoProvenance" class="surface-inset p-2 mt-3 text-xxs text-sec hidden"></div>
          </div>

          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Candidate Tasks</h2>
              <span id="candidateCountBadge" class="badge badge-amber">Ready</span>
            </div>
            <div id="candidateList" class="flex-col gap-2 scroll-y">
              <div class="surface-inset p-3 text-xs text-mut">Click &ldquo;Parse Repo&rdquo; to discover candidate tasks.</div>
            </div>
          </div>

          <div class="col-4 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Source Preview</h2>
              <span id="previewFileName" class="text-xxs mono text-mut">No file selected</span>
            </div>
            <pre id="repoSourcePreview" class="surface-inset p-3 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;">Select a file or candidate task to inspect originating source code.</pre>
          </div>
        </div>
      </section>

      <!-- 3. TASK ENGINEERING STUDIO -->
      <section id="view-factory" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Task Engineering Studio</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">IDE-grade editor for specifications, reference solutions, and synthesized pytest suites.</p>
          </div>
          <div class="flex gap-2" style="flex-wrap:wrap;">
            <button class="btn" onclick="MG.actions.loadSampleTask()">Load Sample Task</button>
            <button class="btn" onclick="MG.actions.copyEditorCode()">Copy Code</button>
            <button id="evaluateBtn" class="btn btn-primary" onclick="MG.actions.evaluate()" title="Ctrl+Enter">Evaluate Triad Quality Gate</button>
          </div>
        </div>

        <div class="surface p-4 mb-3">
          <div class="grid-12 mb-3">
            <div class="col-5">
              <label class="field-label" for="taskTitle">Task Title / Problem Statement</label>
              <input id="taskTitle" class="input" type="text" value="Add Statistical Aggregator Functions" oninput="MG.actions.markDirty('title')">
            </div>
            <div class="col-4">
              <label class="field-label" for="taskIdInput">Task ID <span id="vNextPreview" class="badge badge-cyan mono" style="margin-left:6px;">v-next: v1</span></label>
              <input id="taskIdInput" class="input mono" type="text" value="task_calc_stats" oninput="MG.ui.updateVNext()">
            </div>
            <div class="col-3" style="grid-column:span 3;">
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
              <textarea id="repoContextInput" class="input mono" rows="3" readonly>Standalone / preset benchmark task</textarea>
            </div>
          </div>
        </div>

        <!-- Mobile editor tab switcher -->
        <div class="flex gap-2 mb-2" id="mobileEditorTabs" style="display:none;">
          <button class="btn btn-sm badge-cyan" onclick="MG.ui.switchEditorTab('solution')">solution.py</button>
          <button class="btn btn-sm" onclick="MG.ui.switchEditorTab('test')">test_solution.py</button>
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
      </section>

      <!-- 4. TRIAD QUALITY GATE & DIAGNOSTICS LAB -->
      <section id="view-gate" class="view-section">
        <!-- Decision Banner -->
        <div class="surface-hero p-4 mb-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2" style="flex-wrap:wrap;">
              <h1 class="text-lg font-bold" style="margin:0;">Triad Quality Gate</h1>
              <span id="decisionBadge" class="badge">AWAITING EVALUATION</span>
              <button id="versionHistoryBtn" class="btn btn-sm hidden" onclick="MG.ui.openHistoryDrawer()">History</button>
            </div>
            <div id="diagnosticsLog" class="text-xs text-sec mt-1 mono">Run &ldquo;Evaluate Triad Quality Gate&rdquo; to inspect all three orthogonal signals.</div>
          </div>
          <div class="flex gap-2">
            <button class="btn btn-primary" onclick="MG.actions.evaluate()">Re-Run Gate</button>
          </div>
        </div>

        <!-- Verification Pipeline Timeline -->
        <div class="surface p-4 mb-3">
          <div class="flex justify-between items-center mb-2">
            <h2 class="text-xs font-semibold text-sec" style="margin:0;text-transform:uppercase;letter-spacing:0.04em;">Verification Pipeline Timeline</h2>
            <span class="text-xxs mono text-mut">Format: Harbor 0.25.0 (Track 1 Directory Package)</span>
          </div>
          <div id="verificationTimeline" class="timeline-grid"></div>
        </div>

        <!-- Three Independently Inspectable Panels -->
        <div class="grid-3 mb-3">
          <!-- A. Mutation Diagnostics -->
          <div id="panelMutation" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">A. Mutation Diagnostics</h2>
              <span id="sig1Badge" class="badge">--</span>
            </div>
            <div class="flex items-center gap-3">
              <div id="mutationGaugeBox" style="width:74px;height:74px;flex-shrink:0;"></div>
              <div>
                <div id="scoreMutation" class="text-2xl font-bold mono tabular">0.00</div>
                <div id="mutantKillRatio" class="text-xs text-sec mono tabular">0 / 0 killed</div>
                <div class="text-xxs text-mut">Measures test precision, not difficulty</div>
              </div>
            </div>
            <div class="flex gap-1" style="flex-wrap:wrap;" id="mutantFilters">
              <button class="btn btn-sm badge-cyan" onclick="MG.ui.filterMutants('ALL')">ALL</button>
              <button class="btn btn-sm" onclick="MG.ui.filterMutants('survived')">SURVIVED</button>
              <button class="btn btn-sm" onclick="MG.ui.filterMutants('killed')">KILLED</button>
              <button class="btn btn-sm" onclick="MG.ui.filterMutants('timed_out')">TIMEOUT</button>
            </div>
            <div id="mutantStrip" class="mutant-strip"></div>
            <div id="mutantDetailList" class="surface-inset p-2 text-xxs mono scroll-y">No mutant records yet.</div>
          </div>

          <!-- B. OracleShield -->
          <div id="panelOracle" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">B. OracleShield</h2>
              <span id="sig2Badge" class="badge">--</span>
            </div>
            <div class="flex justify-between items-center surface-inset p-2">
              <span class="text-xs text-sec">Rules Passed</span>
              <span id="oraclePassCount" class="text-lg font-bold mono tabular">0 / 5</span>
            </div>
            <div id="oracleDetailList" class="flex-col gap-2 scroll-y">
              <div class="surface-inset p-3 text-xs text-mut">No OracleShield results yet.</div>
            </div>
          </div>

          <!-- C. Agent Probe -->
          <div id="panelProbe" class="surface p-4 flex-col gap-3">
            <div class="flex justify-between items-center">
              <h2 class="text-sm font-semibold" style="margin:0;">C. Agent Probe</h2>
              <span id="sig3Badge" class="badge">--</span>
            </div>
            <div class="grid-2" style="gap:8px;">
              <div class="surface-inset p-2"><div class="text-xxs text-mut">Outcome</div><div id="agentOutcome" class="text-sm font-bold mono mt-1">READY</div></div>
              <div class="surface-inset p-2"><div class="text-xxs text-mut">Telemetry</div><div id="agentTelemetry" class="text-xxs font-bold mono tabular mt-1">0.00s | 0 tok</div></div>
            </div>
            <div class="flex justify-between items-center">
              <span class="text-xxs text-sec mono">Sandbox Console</span>
              <div class="flex gap-1">
                <button class="btn btn-sm" onclick="MG.actions.copyProbeLogs()">Copy</button>
                <button class="btn btn-sm" onclick="MG.ui.toggleProbeWrap()">Wrap</button>
              </div>
            </div>
            <pre id="agentProbeLogs" class="surface-inset p-2 text-xxs mono scroll-y" style="margin:0;white-space:pre-wrap;">No sandbox probe logs yet.</pre>
          </div>
        </div>

        <!-- Export Bar -->
        <div class="surface p-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div id="exportPolicyMsg" class="text-xs text-sec">
            Export Policy: <span class="mono">harbor-task-v1</span> requires <span class="mono" style="color:var(--status-emerald);">ACCEPTED</span> + schema-valid + clean state.
          </div>
          <div class="flex gap-2">
            <button id="btnDownloadHarbor" class="btn btn-primary" disabled onclick="MG.actions.downloadHarbor()" title="Blocked until task is ACCEPTED and schema-valid">Harbor Task JSON</button>
            <button id="btnDownloadEvidence" class="btn" disabled onclick="MG.actions.downloadEvidence()">Evidence Package</button>
          </div>
        </div>
      </section>

      <!-- 5. CALIBRATION LAB -->
      <section id="view-calibration" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Empirical Calibration Lab</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Exploratory calibration of test precision (mutation score) vs. agent solve outcomes.</p>
          </div>
          <span id="readoutPearson" class="badge badge-amber mono">Loading...</span>
        </div>

        <div class="grid-12">
          <div class="col-5 surface p-4 flex-col gap-3">
            <h2 class="text-sm font-semibold" style="margin:0;">Calibration Scatter Plot</h2>
            <div class="surface-inset p-2" style="min-height:190px;display:flex;align-items:center;justify-content:center;">
              <img id="calibrationImg" src="/api/calibration/chart" alt="Empirical Calibration Scatter Plot" style="max-width:100%;height:auto;border-radius:6px;">
            </div>
            <div id="calibrationLimitations" class="surface-inset p-3 text-xxs mono" style="color:var(--status-amber);">Loading statistical limitations...</div>
            <div class="surface-inset p-3 text-xs text-sec">
              <strong style="color:var(--text-primary);">How to read this:</strong> Mutation score measures whether tests catch synthetic code faults. When all tasks in a small pilot pass (y variance = 0), correlation coefficients are mathematically undefined and cannot prove or refute difficulty hypotheses.
            </div>
          </div>

          <div class="col-7 surface p-4">
            <div class="flex justify-between items-center mb-2">
              <h2 class="text-sm font-semibold" style="margin:0;">Experiment Dataset</h2>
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

      <!-- 6. EVIDENCE VAULT -->
      <section id="view-vault" class="view-section">
        <div class="flex justify-between items-center gap-3 mb-3" style="flex-wrap:wrap;">
          <div>
            <h1 class="text-lg font-bold" style="margin:0;">Evidence Vault</h1>
            <p class="text-xs text-sec" style="margin:2px 0 0;">Auditable archive of every evaluation version with client-side SHA-256 payload fingerprints.</p>
          </div>
          <div class="flex gap-2">
            <input id="vaultSearch" class="input mono" style="width:180px;" type="text" placeholder="Filter by task_id..." oninput="MG.ui.renderVault()">
            <select id="vaultFilter" class="input" style="width:130px;" onchange="MG.ui.renderVault()">
              <option value="ALL">All Decisions</option>
              <option value="ACCEPTED">ACCEPTED</option>
              <option value="REJECTED">REJECTED</option>
            </select>
            <button class="btn" onclick="MG.actions.refreshVault()">Refresh</button>
          </div>
        </div>
        <div id="vaultList" class="flex-col gap-2">
          <div class="surface p-4 text-xs text-mut">No evaluations recorded in the vault yet.</div>
        </div>
      </section>

      <!-- 7. SETTINGS -->
      <section id="view-settings" class="view-section">
        <div class="mb-3">
          <h1 class="text-lg font-bold" style="margin:0;">Workbench Settings</h1>
          <p class="text-xs text-sec" style="margin:2px 0 0;">Configure quality gate strictness and local draft persistence.</p>
        </div>
        <div class="surface p-4 flex-col gap-3" style="max-width:520px;">
          <label class="flex justify-between items-center text-xs" style="cursor:pointer;">
            <span>Strict OracleShield Mode (reject on warnings)</span>
            <input id="settingStrictOracle" type="checkbox" onchange="MG.store.saveDraft()">
          </label>
          <label class="flex justify-between items-center text-xs" style="cursor:pointer;">
            <span>Require Agent Probe Pass</span>
            <input id="settingRequireAgent" type="checkbox" checked onchange="MG.store.saveDraft()">
          </label>
          <div class="flex justify-between items-center mt-2" style="padding-top:12px;border-top:1px solid var(--border-subtle);">
            <span class="text-xs text-sec">Reset editor drafts and clear active gate verdict</span>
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
      <input id="cmdInput" class="input mono" type="text" placeholder="Type a command or workspace..." oninput="MG.palette.filter()">
    </div>
    <div id="cmdList" class="p-2 flex-col gap-1 scroll-y"></div>
  </div>
</div>

<!-- RESET CONFIRMATION MODAL -->
<div id="resetModal" class="backdrop" role="dialog" aria-modal="true" aria-labelledby="resetModalTitle">
  <div class="surface-hero p-4 w-full" style="max-width:420px;">
    <h2 id="resetModalTitle" class="text-sm font-bold" style="margin:0;">Confirm Workbench Reset</h2>
    <p class="text-xs text-sec mt-2">This will reset your local editor fields to the sample task and clear the current Quality Gate verdict. Server-side evaluation history is preserved.</p>
    <div class="flex justify-between items-center mt-4">
      <button class="btn" onclick="MG.ui.closeResetModal()">Cancel</button>
      <button id="confirmResetBtn" class="btn btn-danger" onclick="MG.actions.confirmReset()">Confirm Reset</button>
    </div>
  </div>
</div>

<!-- SHORTCUT CHEAT-SHEET MODAL (?) -->
<div id="shortcutModal" class="backdrop" role="dialog" aria-modal="true" aria-labelledby="shortcutModalTitle">
  <div class="surface-hero p-4 w-full" style="max-width:460px;">
    <div class="flex justify-between items-center mb-2">
      <h2 id="shortcutModalTitle" class="text-sm font-bold" style="margin:0;">Keyboard Shortcuts</h2>
      <button class="btn btn-sm" onclick="MG.ui.closeShortcutModal()">Close</button>
    </div>
    <div class="flex-col gap-2 text-xs mono">
      <div class="flex justify-between"><span>Command Palette</span><kbd class="badge">Ctrl / Cmd + K</kbd></div>
      <div class="flex justify-between"><span>Evaluate Triad Gate</span><kbd class="badge">Ctrl + Enter</kbd></div>
      <div class="flex justify-between"><span>Go to Overview / Repos / Task</span><kbd class="badge">G then O / R / T</kbd></div>
      <div class="flex justify-between"><span>Go to Gate / Calibration / Vault / Settings</span><kbd class="badge">G then Q / C / V / S</kbd></div>
      <div class="flex justify-between"><span>Shortcut Cheat-Sheet</span><kbd class="badge">?</kbd></div>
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

<!-- JUDGE MODE TOUR BANNER -->
<div id="tourBanner" class="tour-banner" role="region" aria-label="Judge Mode Guided Tour">
  <div class="flex justify-between items-center mb-1">
    <span id="tourStepBadge" class="badge badge-cyan mono">Judge Tour 1/5</span>
    <button class="btn btn-sm" onclick="MG.tour.stop()">Exit Tour</button>
  </div>
  <div id="tourText" class="text-xs mb-2"></div>
  <div class="flex justify-between items-center">
    <button class="btn btn-sm" onclick="MG.tour.prev()">Back</button>
    <button id="tourActionBtn" class="btn btn-primary btn-sm" onclick="MG.tour.next()">Run Step &amp; Next</button>
  </div>
</div>

<!-- TOAST STACK -->
<div id="toastContainer" class="toast-stack" role="log" aria-live="polite"></div>

<script>
const MG = (() => {
  const state = {
    view: 'overview',
    repoPath: '',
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
    healthBackoffMs: 15000,
    gPressedAt: 0,
  };

  const TIMELINE_STAGES = [
    { label: 'Ingestion', target: 'repositories' },
    { label: 'Task Spec', target: 'factory' },
    { label: 'Ref Solution', target: 'factory' },
    { label: 'Test Synthesis', target: 'factory' },
    { label: 'Mutation', panel: 'panelMutation' },
    { label: 'OracleShield', panel: 'panelOracle' },
    { label: 'Agent Probe', panel: 'panelProbe' },
    { label: 'Decision', panel: 'decisionBadge' },
    { label: 'Export', panel: 'btnDownloadHarbor' },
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

  const store = {
    saveDraft: utils.debounce(() => {
      try {
        localStorage.setItem('mg_draft_v1', JSON.stringify({
          view: state.view,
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
    restoreDraft() {
      try {
        const raw = localStorage.getItem('mg_draft_v1');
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

  const api = {
    async request(url, opts = {}) {
      const res = await fetch(url, opts);
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
      return data;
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
      if (window.innerWidth < 768) {
        document.getElementById('mobileNavDrawer').classList.toggle('open');
      } else {
        document.getElementById('appSidebar').classList.toggle('collapsed');
      }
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
      const count = ta.value.split('\n').length;
      gt.innerText = Array.from({ length: count }, (_, i) => i + 1).join('\n');
      gt.scrollTop = ta.scrollTop;
    },
    updateVNext() {
      const id = document.getElementById('taskIdInput').value.trim();
      const cur = state.latestResult && state.latestResult.task_id === id ? (state.latestResult.evaluation_version || 1) : 0;
      document.getElementById('vNextPreview').innerText = `v-next: v${cur + 1}`;
    },
    switchEditorTab(tab) {
      document.getElementById('paneSolution').style.display = tab === 'solution' ? 'block' : 'none';
      document.getElementById('paneTest').style.display = tab === 'test' ? 'block' : 'none';
    },
    renderTimeline(stageStates = {}, runningIdx = -1) {
      const box = document.getElementById('verificationTimeline');
      box.innerHTML = TIMELINE_STAGES.map((s, idx) => {
        const st = idx === runningIdx ? 'running' : (stageStates[idx] || 'pending');
        const cls = st === 'pass' ? 'badge-emerald' : (st === 'fail' ? 'badge-crimson' : (st === 'running' ? 'badge-cyan' : ''));
        return `<button class="tl-node ${st}" onclick="MG.ui.onTimelineClick(${idx})">
          <span class="mono text-xxs text-mut">0${idx + 1}</span>
          <span class="font-semibold text-xxs truncate">${utils.esc(s.label)}</span>
          <span class="badge ${cls}" style="font-size:9px;padding:1px 5px;">${st.toUpperCase()}</span>
        </button>`;
      }).join('');
    },
    onTimelineClick(idx) {
      const s = TIMELINE_STAGES[idx];
      if (!s) return;
      if (s.target) { views.switchTo(s.target); return; }
      if (s.panel) {
        const el = document.getElementById(s.panel);
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    },
    renderGauge(score, minScore) {
      const pct = Math.max(0, Math.min(1, score || 0));
      const r = 28, c = 2 * Math.PI * r;
      const offset = c * (1 - pct);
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
    filterMutants(status) {
      state.mutantFilter = status;
      ui.renderMutants();
    },
    renderMutants() {
      const mut = state.latestResult?.signals?.mutation_diagnostics;
      const strip = document.getElementById('mutantStrip');
      const detail = document.getElementById('mutantDetailList');
      if (!mut || !mut.mutant_records || !mut.mutant_records.length) {
        strip.innerHTML = '';
        detail.innerHTML = '<div class="text-mut">No mutant records captured.</div>';
        return;
      }
      const ordered = [...mut.mutant_records].sort((a, b) => (a.status === 'survived' ? -1 : 1));
      const list = state.mutantFilter === 'ALL' ? ordered : ordered.filter(m => m.status === state.mutantFilter);
      strip.innerHTML = list.map(m => {
        const bg = m.status === 'killed' ? 'var(--status-emerald-dim)' : (m.status === 'timed_out' ? 'var(--status-amber-dim)' : 'var(--status-crimson-dim)');
        const fg = m.status === 'killed' ? 'var(--status-emerald)' : (m.status === 'timed_out' ? 'var(--status-amber)' : 'var(--status-crimson)');
        const sel = state.selectedMutantId === m.mutant_id ? 'selected' : '';
        return `<button class="mutant-cell mono ${sel}" style="background:${bg};color:${fg};" onclick="MG.ui.selectMutant(${m.mutant_id})" title="#${m.mutant_id} ${m.status} L${m.line}">#${m.mutant_id}</button>`;
      }).join('');

      const active = list.find(m => m.mutant_id === state.selectedMutantId) || list[0];
      if (!active) { detail.innerHTML = '<div class="text-mut">No mutants match this filter.</div>'; return; }
      state.selectedMutantId = active.mutant_id;
      const hint = active.status === 'survived' ? '<div style="color:var(--status-crimson);margin-bottom:4px;">Your tests missed this change (survived mutant)</div>' : '';
      detail.innerHTML = `${hint}
        <div class="flex justify-between mb-1"><strong>#${active.mutant_id} [${utils.esc(active.status.toUpperCase())}]</strong><span>Line ${active.line} &middot; ${utils.esc(active.selector)}</span></div>
        <div style="color:var(--status-crimson);">- ${utils.esc(active.original_line)}</div>
        <div style="color:var(--status-emerald);">+ ${utils.esc(active.mutated_line)}</div>`;
    },
    selectMutant(id) { state.selectedMutantId = id; ui.renderMutants(); },
    jumpToTestLine(line) {
      views.switchTo('factory');
      const ta = document.getElementById('testCode');
      const lines = ta.value.split('\n');
      const targetLine = Math.max(1, Math.min(lines.length, line || 1));
      let pos = 0;
      for (let i = 0; i < targetLine - 1; i++) pos += lines[i].length + 1;
      ta.focus();
      ta.setSelectionRange(pos, pos + (lines[targetLine - 1] || '').length);
      ta.scrollTop = Math.max(0, (targetLine - 4) * 18);
      ui.toast(`Jumped to test_solution.py line ${targetLine}`, 'info');
    },
    toggleProbeWrap() {
      const pre = document.getElementById('agentProbeLogs');
      pre.style.whiteSpace = pre.style.whiteSpace === 'pre' ? 'pre-wrap' : 'pre';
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
    async renderVault() {
      const box = document.getElementById('vaultList');
      const q = (document.getElementById('vaultSearch').value || '').toLowerCase();
      const dec = document.getElementById('vaultFilter').value;
      const items = state.vaultItems.filter(it =>
        (!q || it.task_id.toLowerCase().includes(q)) && (dec === 'ALL' || it.decision === dec)
      );
      if (!items.length) {
        box.innerHTML = '<div class="surface p-4 text-xs text-mut">No matching evaluation records in the vault.</div>';
        return;
      }
      const rows = await Promise.all(items.map(async it => {
        const fp = await utils.sha256(it.evidence);
        const cls = it.decision === 'ACCEPTED' ? 'badge-emerald' : 'badge-crimson';
        return `<div class="surface p-3 flex justify-between items-center gap-3" style="flex-wrap:wrap;">
          <div>
            <div class="flex items-center gap-2">
              <span class="mono font-semibold">${utils.esc(it.task_id)}</span>
              <span class="badge mono">v${it.evaluation_version}</span>
              <span class="badge ${cls}">${utils.esc(it.decision)}</span>
            </div>
            <div class="text-xxs text-sec mono mt-1">mut=${it.mutation_score.toFixed(2)} &middot; mutants=${it.mutants_count} &middot; findings=${it.oracle_findings_count} &middot; sha256:${fp}</div>
          </div>
          <div class="flex gap-2">
            <button class="btn btn-sm" onclick='MG.actions.copyEvidenceItem(${JSON.stringify(it.evidence)})'>Copy JSON</button>
          </div>
        </div>`;
      }));
      box.innerHTML = rows.join('');
    },
    openResetModal() { document.getElementById('resetModal').classList.add('open'); },
    closeResetModal() { document.getElementById('resetModal').classList.remove('open'); },
    openShortcutModal() { document.getElementById('shortcutModal').classList.add('open'); },
    closeShortcutModal() { document.getElementById('shortcutModal').classList.remove('open'); },
    async openHistoryDrawer() {
      const id = document.getElementById('taskIdInput').value.trim();
      const body = document.getElementById('historyDrawerBody');
      body.innerHTML = '<div class="skeleton"></div><div class="skeleton"></div>';
      document.getElementById('historyDrawer').classList.add('open');
      try {
        const d = await api.request(`/api/quality-gate/history/${encodeURIComponent(id)}`);
        body.innerHTML = (d.versions || []).map(v => `
          <div class="surface-inset p-3 text-xs">
            <div class="flex justify-between items-center">
              <span class="mono font-bold">v${v.evaluation_version}</span>
              <span class="badge ${v.decision === 'ACCEPTED' ? 'badge-emerald' : 'badge-crimson'}">${utils.esc(v.decision)}</span>
            </div>
            <div class="text-xxs text-sec mono mt-1">mut=${v.signals.mutation_diagnostics.mutation_score.toFixed(2)} &middot; edited: ${utils.esc((v.edited_fields || []).join(', ') || 'initial')}</div>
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
      if (name === 'vault') actions.refreshVault();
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
          const el = document.getElementById('track1EnvBadges');
          if (el) {
            el.innerText = `Docker: ${env.docker_daemon_running ? 'UP' : 'DOWN'} | Harbor: ${env.harbor_version || 'missing'} | Click: ${env.approved_click_repo_present ? 'pinned' : 'missing'}`;
          }
        }
      } catch {
        b.className = 'badge badge-crimson';
        b.innerHTML = '<span style="width:7px;height:7px;border-radius:99px;background:var(--status-crimson);"></span><span class="hide-mobile">Offline</span>';
        state.healthBackoffMs = Math.min(60000, state.healthBackoffMs * 2);
      }
      setTimeout(() => actions.checkHealth(), state.healthBackoffMs);
    },
    async refreshOverview() {
      try {
        const d = await api.request('/api/workspace/summary');
        document.getElementById('ovRepos').innerText = d.repos_analyzed;
        document.getElementById('ovCandidates').innerText = d.candidates_generated;
        document.getElementById('ovAccepted').innerText = d.accepted_count;
        document.getElementById('ovRejected').innerText = d.rejected_count;
        document.getElementById('ovFlagged').innerText = d.flagged_count;
        document.getElementById('ovGuidedEmpty').classList.toggle('hidden', d.repos_analyzed > 0 || d.tasks_evaluated > 0);
        document.getElementById('ovRecentRepos').innerHTML = d.recent_repos.length
          ? d.recent_repos.map(r => `<div class="surface-inset p-2 flex justify-between items-center text-xs"><div><strong>${utils.esc(r.name)}</strong><div class="text-xxs text-mut mono">${r.modules_count} mod &middot; ${r.functions_count} fn</div></div><span class="badge badge-cyan">${r.candidates_count} tasks</span></div>`).join('')
          : '<div class="surface-inset p-3 text-xs text-mut">No repositories ingested in this session yet.</div>';
        document.getElementById('ovRecentEvals').innerHTML = d.recent_evaluations.length
          ? d.recent_evaluations.map(e => `<div class="surface-inset p-2 flex justify-between items-center text-xs"><div><strong class="mono">${utils.esc(e.task_id)} v${e.evaluation_version}</strong><div class="text-xxs text-mut mono">mut=${e.signals.mutation_diagnostics.mutation_score.toFixed(2)}</div></div><span class="badge ${e.decision === 'ACCEPTED' ? 'badge-emerald' : 'badge-crimson'}">${utils.esc(e.decision)}</span></div>`).join('')
          : '<div class="surface-inset p-3 text-xs text-mut">No evaluations executed yet.</div>';
      } catch {}
    },
    async ingest() {
      const custom = document.getElementById('customRepoPath').value.trim();
      const repoPath = custom || document.getElementById('repoSelect').value;
      const btn = document.getElementById('parseRepoBtn');
      btn.disabled = true; btn.innerText = 'Parsing...';
      try {
        const d = await api.request('/api/ingest', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ repo_path: repoPath, is_remote: repoPath.startsWith('http') })
        });
        state.repoPath = d.repository.path;
        document.getElementById('topWorkspaceName').innerText = d.repository.name;
        document.getElementById('ingestStats').classList.remove('hidden');
        document.getElementById('statModules').innerText = d.repository.modules_count;
        document.getElementById('statFunctions').innerText = d.repository.functions_count;
        document.getElementById('statCandidates').innerText = d.candidates_count;
        document.getElementById('statHasTests').innerText = d.repository.has_tests ? 'Present' : 'Test Gaps';

        const files = d.repository.python_files || [];
        document.getElementById('repoFileTree').innerHTML = files.map(f => {
          const isTest = (d.repository.test_files || []).includes(f);
          return `<button class="btn btn-sm w-full justify-between" onclick="MG.actions.previewFile('${utils.esc(f)}')">
            <span class="mono truncate">${utils.esc(f)}</span>
            <span class="badge ${isTest ? 'badge-emerald' : 'badge-amber'}">${isTest ? 'test' : 'gap'}</span>
          </button>`;
        }).join('');
        const prov = document.getElementById('repoProvenance');
        prov.classList.remove('hidden');
        prov.innerText = `Path: ${d.repository.path} | Classes: ${d.repository.classes_count}`;

        document.getElementById('candidateCountBadge').innerText = `${d.candidates_count} Tasks`;
        const cl = document.getElementById('candidateList');
        cl.innerHTML = '';
        d.candidates.forEach(c => {
          const el = document.createElement('button');
          el.className = 'surface-inset p-2 w-full text-left';
          el.style.cursor = 'pointer';
          el.innerHTML = `<div class="flex justify-between items-center"><strong class="text-xs truncate">${utils.esc(c.title)}</strong><span class="badge badge-cyan">${utils.esc(c.task_type)}</span></div>
            <div class="text-xxs text-sec mt-1">${utils.esc(c.description)}</div>
            <div class="text-xxs text-mut mono mt-1">stage: ${utils.esc(c.lifecycle_stage || 'generated')}</div>`;
          el.onclick = () => actions.selectCandidate(c);
          cl.appendChild(el);
        });
        ui.toast(`Ingested ${d.repository.name} (${d.candidates_count} candidates)`, 'success');
        actions.refreshOverview();
      } catch (e) { ui.toast(e.message, 'error'); }
      finally { btn.disabled = false; btn.innerText = 'Parse Repo'; }
    },
    async previewFile(filePath) {
      if (!state.repoPath || !utils.isSafeRelPath(filePath)) {
        ui.toast('Unsafe or invalid file path blocked', 'error'); return;
      }
      document.getElementById('previewFileName').innerText = filePath;
      const pre = document.getElementById('repoSourcePreview');
      pre.innerText = 'Loading source...';
      try {
        const d = await api.request(`/api/repo/file?repo_path=${encodeURIComponent(state.repoPath)}&file_path=${encodeURIComponent(filePath)}`);
        pre.innerText = d.content;
      } catch (e) { pre.innerText = e.message; }
    },
    selectCandidate(c) {
      document.getElementById('taskTitle').value = c.title;
      document.getElementById('taskIdInput').value = c.id || ('task_' + Date.now().toString().slice(-4));
      if (Array.isArray(c.acceptance_criteria) && c.acceptance_criteria.length) {
        document.getElementById('acceptanceCriteriaInput').value = c.acceptance_criteria.join('\n');
        document.getElementById('requirementsInput').value = c.acceptance_criteria.join('\n');
      }
      document.getElementById('repoContextInput').value = c.repo_context || '';
      if (c.files_involved && c.files_involved[0]) actions.previewFile(c.files_involved[0]);
      actions.markDirty('candidate_selection');
      ui.updateVNext();
      views.switchTo('factory');
      ui.toast('Loaded candidate into Task Studio', 'info');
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
      if (!state.latestResult) return;
      state.needsReevaluation = true;
      const b = document.getElementById('decisionBadge');
      b.className = 'badge badge-amber';
      b.innerText = 'NEEDS RE-EVALUATION';
      const btnH = document.getElementById('btnDownloadHarbor');
      btnH.disabled = true;
      btnH.title = 'Blocked: task edited after evaluation; re-evaluate first.';
    },
    async evaluate() {
      const btn = document.getElementById('evaluateBtn');
      btn.disabled = true; btn.innerText = 'Evaluating...';
      views.switchTo('gate');
      ui.renderTimeline({}, 4);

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
        state.needsReevaluation = false;
        state.editedFields.clear();
        document.getElementById('dirtyDotSolution').classList.add('hidden');
        document.getElementById('dirtyDotTest').classList.add('hidden');

        actions.renderOutcome(d.result, d.harbor_validation);
        ui.updateVNext();
        ui.toast(`Triad Gate: ${d.result.decision} (v${d.evaluation_version})`, d.result.decision === 'ACCEPTED' ? 'success' : 'error');
      } catch (e) { ui.toast(e.message, 'error'); }
      finally { btn.disabled = false; btn.innerText = 'Evaluate Triad Quality Gate'; }
    },
    renderOutcome(res, harborVal) {
      const b = document.getElementById('decisionBadge');
      const v = `v${res.evaluation_version || 1}`;
      b.className = res.decision === 'ACCEPTED' ? 'badge badge-emerald' : (res.decision === 'FLAGGED' ? 'badge badge-amber' : 'badge badge-crimson');
      b.innerText = `${res.decision} (${v})`;
      document.getElementById('versionHistoryBtn').classList.remove('hidden');

      const mut = res.signals.mutation_diagnostics;
      const minScore = parseFloat(document.getElementById('minScore').value) || 0.4;
      const mutPass = mut.mutation_score >= minScore;
      document.getElementById('scoreMutation').innerText = mut.mutation_score.toFixed(2);
      document.getElementById('mutantKillRatio').innerText = `${mut.mutants_killed} / ${mut.mutants_executed} killed`;
      const s1 = document.getElementById('sig1Badge');
      s1.innerText = mutPass ? 'PASS' : 'FAIL';
      s1.className = `badge ${mutPass ? 'badge-emerald' : 'badge-crimson'}`;
      ui.renderGauge(mut.mutation_score, minScore);
      ui.renderMutants();

      const oracle = res.signals.oracleshield_checks || [];
      const passCnt = oracle.filter(c => c.status === 'pass' || c.status === 'info').length;
      const oraclePass = passCnt === oracle.length;
      document.getElementById('oraclePassCount').innerText = `${passCnt} / ${oracle.length}`;
      const s2 = document.getElementById('sig2Badge');
      s2.innerText = oraclePass ? 'PASS' : 'FAIL';
      s2.className = `badge ${oraclePass ? 'badge-emerald' : 'badge-crimson'}`;
      document.getElementById('oracleDetailList').innerHTML = oracle.map(c => {
        const bCls = c.status === 'pass' ? 'badge-emerald' : (c.status === 'info' ? 'badge-cyan' : 'badge-crimson');
        const findings = (c.findings || []).map(f => `
          <div class="mt-1" style="padding-left:8px;border-left:2px solid var(--status-crimson);">
            <div><span style="color:var(--status-amber);">[${utils.esc(f.category)}]</span> ${utils.esc(f.file)}${f.line ? ':' + f.line : ''} (${utils.esc(f.ast_node)})</div>
            <div class="text-sec">${utils.esc(f.detail)}</div>
            ${f.line && f.file === 'test_solution.py' ? `<button class="btn btn-sm mt-1" onclick="MG.ui.jumpToTestLine(${f.line})">Jump to line ${f.line}</button>` : ''}
          </div>`).join('');
        return `<div class="surface-inset p-2 text-xxs">
          <div class="flex justify-between items-center"><strong>${utils.esc(c.check_name)}</strong><span class="badge ${bCls}">${utils.esc(c.status.toUpperCase())}</span></div>
          <div class="text-sec mt-1">${utils.esc(c.evidence)}</div>${findings}
        </div>`;
      }).join('');

      const agent = res.signals.agent_probe;
      const agentPass = agent.pass_fail === 'pass';
      document.getElementById('agentOutcome').innerText = agent.pass_fail.toUpperCase();
      document.getElementById('agentTelemetry').innerText = `${agent.execution_time.toFixed(2)}s | ${agent.token_info?.total_estimated_tokens || 0} tok`;
      const s3 = document.getElementById('sig3Badge');
      s3.innerText = agentPass ? 'PASS' : 'FAIL';
      s3.className = `badge ${agentPass ? 'badge-emerald' : 'badge-crimson'}`;
      document.getElementById('agentProbeLogs').innerText = agent.test_results || agent.error_info || 'No output.';

      document.getElementById('diagnosticsLog').innerHTML = res.rejection_reasons.length === 0
        ? `<span style="color:var(--status-emerald);">All three quality signals accepted (${v}). Certified for Harbor export.</span>`
        : res.rejection_reasons.map(r => `<div style="color:var(--status-crimson);">&bull; ${utils.esc(r)}</div>`).join('');

      ui.renderTimeline({
        0: state.repoPath ? 'pass' : 'pending',
        1: 'pass', 2: 'pass', 3: 'pass',
        4: mutPass ? 'pass' : 'fail',
        5: oraclePass ? 'pass' : 'fail',
        6: agentPass ? 'pass' : 'fail',
        7: res.decision === 'ACCEPTED' ? 'pass' : 'fail',
        8: state.harborAllowed ? 'pass' : 'fail',
      });

      const btnH = document.getElementById('btnDownloadHarbor');
      const canExport = res.decision === 'ACCEPTED' && harborVal?.valid === true && !state.needsReevaluation;
      btnH.disabled = !canExport;
      btnH.title = canExport ? 'Export verified Harbor task JSON' : `Blocked: ${(harborVal?.errors || [res.decision]).join('; ')}`;
      document.getElementById('btnDownloadEvidence').disabled = false;
    },
    downloadHarbor() {
      if (!state.latestHarbor || !state.harborAllowed || state.needsReevaluation) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(state.latestHarbor, null, 2)], { type: 'application/json' }));
      a.download = `harbor_task_${state.latestHarbor.id}.json`;
      a.click();
    },
    downloadEvidence() {
      if (!state.latestResult) return;
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(state.latestResult, null, 2)], { type: 'application/json' }));
      a.download = `evidence_${state.latestResult.task_id}_v${state.latestResult.evaluation_version || 1}.json`;
      a.click();
    },
    async loadCalibration() {
      try {
        const d = await api.request('/api/calibration/summary');
        state.calibrationData = d;
        const r = document.getElementById('readoutPearson');
        if (d.pearson_valid && d.pearson_r !== null && d.pearson_r !== undefined) {
          r.className = 'badge badge-emerald mono';
          r.innerText = `n=${d.total_tasks} | r = ${d.pearson_r.toFixed(2)}`;
        } else {
          r.className = 'badge badge-amber mono';
          r.innerText = `n=${d.total_tasks || 0} | r = N/A (constant outcome)`;
        }
        document.getElementById('calSampleSize').innerText = `n = ${d.total_tasks || 0}`;
        document.getElementById('calibrationLimitations').innerText = (d.statistical_limitations || []).join(' ');
        ui.renderCalibrationTable();
      } catch (e) { ui.toast(`Calibration load error: ${e.message}`, 'error'); }
    },
    async loadTrack1Overview() {
      try {
        const d = await api.request('/api/track1/overview');
        const metaEl = document.getElementById('track1RepoMeta');
        const listEl = document.getElementById('track1TaskList');
        if (!metaEl || !listEl) return;
        metaEl.innerText = `${d.repository} ${d.version} | base_commit=${d.base_commit || 'unverified'} | tasks=${d.total_tasks} | harbor_all_passed=${d.harbor_all_passed} | triad_accepted=${d.triad_accepted_count}`;
        if (!d.tasks || !d.tasks.length) {
          listEl.innerHTML = '<div class="surface-inset p-3 text-xs text-mut">No Track 1 tasks generated yet.</div>';
          return;
        }
        listEl.innerHTML = d.tasks.map(t => `
          <div class="surface-inset p-2 flex justify-between items-center gap-2 text-xs" style="flex-wrap:wrap;">
            <div>
              <strong class="mono">${utils.esc(t.task_id)}</strong>
              <div class="text-xxs text-sec">${utils.esc(t.feature_name)} &middot; <span class="mono">${utils.esc(t.public_api)}</span></div>
            </div>
            <div class="flex gap-1 items-center">
              <span class="badge ${t.harbor_nop_reward === 0.0 ? 'badge-cyan' : 'badge-crimson'} mono">NOP ${t.harbor_nop_reward ?? 'N/A'}</span>
              <span class="badge ${t.harbor_oracle_reward === 1.0 ? 'badge-emerald' : 'badge-crimson'} mono">Oracle ${t.harbor_oracle_reward ?? 'N/A'}</span>
              <span class="badge ${t.triad_verdict === 'ACCEPTED' ? 'badge-emerald' : 'badge-amber'} mono">Triad: ${utils.esc(t.triad_verdict || 'N/A')} (mut=${t.mutation_score ?? 'N/A'})</span>
              <button class="btn btn-sm" onclick="MG.actions.inspectTrack1Task('${utils.esc(t.task_id)}')">Inspect</button>
            </div>
          </div>
        `).join('');
      } catch (e) { ui.toast(`Track 1 overview error: ${e.message}`, 'error'); }
    },
    async runTrack1Pipeline() {
      const statusEl = document.getElementById('track1JobStatus');
      const btn = document.getElementById('btnRunTrack1');
      const mode = document.getElementById('track1AgentMode')?.value || 'naive_baseline';
      try {
        if (btn) btn.disabled = true;
        if (statusEl) {
          statusEl.classList.remove('hidden');
          statusEl.innerText = `Starting Track 1 pipeline (agent_mode=${mode})...`;
        }
        const start = await api.request('/api/track1/run', {
          method: 'POST',
          body: JSON.stringify({ repo_path: 'preset_click', agent_mode: mode, export_harbor: true })
        });
        const jobId = start.job_id;
        const poll = async () => {
          const job = await api.request(`/api/jobs/${encodeURIComponent(jobId)}`);
          if (statusEl) statusEl.innerText = `[${job.job_id}] ${job.status.toUpperCase()}: ${job.progress}`;
          if (job.status === 'completed') {
            if (btn) btn.disabled = false;
            ui.toast(`Track 1 pipeline completed (${job.result?.tasks_processed || 0} tasks).`, 'success');
            await actions.loadTrack1Overview();
          } else if (job.status === 'failed') {
            if (btn) btn.disabled = false;
            ui.toast(`Track 1 pipeline failed: ${job.error || 'unknown error'}`, 'error');
          } else {
            setTimeout(poll, 2000);
          }
        };
        setTimeout(poll, 1500);
      } catch (e) {
        if (btn) btn.disabled = false;
        if (statusEl) statusEl.innerText = `Error: ${e.message}`;
        ui.toast(`Track 1 run error: ${e.message}`, 'error');
      }
    },
    async inspectTrack1Task(taskId) {
      try {
        const d = await api.request(`/api/track1/tasks/${encodeURIComponent(taskId)}`);
        const box = document.getElementById('track1TaskInspector');
        box.classList.remove('hidden');
        document.getElementById('t1InspTitle').innerText = `Harbor 0.25.0 Package: ${d.task_id}`;
        document.getElementById('t1InspInstruction').innerText = d.package_files.instruction_md || '';
        document.getElementById('t1InspPatch').innerText = d.package_files.fix_patch || '';
        document.getElementById('t1InspToml').innerText = `${d.package_files.task_toml}\nfail_to_pass: ${JSON.stringify(d.package_files.fail_to_pass)}\npass_to_pass: ${JSON.stringify(d.package_files.pass_to_pass)}`;
        document.getElementById('t1InspLogs').innerText = `=== NOP LOG ===\n${d.harbor_logs.nop_cli_log || 'None'}\n\n=== ORACLE LOG ===\n${d.harbor_logs.oracle_cli_log || 'None'}`;
      } catch (e) { ui.toast(`Inspect error: ${e.message}`, 'error'); }
    },
    async refreshVault() {
      try {
        const d = await api.request('/api/evidence/vault');
        state.vaultItems = d.items || [];
        ui.renderVault();
      } catch (e) { ui.toast(`Vault error: ${e.message}`, 'error'); }
    },
    copyEvidenceItem(obj) {
      navigator.clipboard?.writeText(JSON.stringify(obj, null, 2));
      ui.toast('Copied evidence JSON', 'success');
    },
    copyEditorCode() {
      const txt = `# solution.py\n${document.getElementById('solutionCode').value}\n\n# test_solution.py\n${document.getElementById('testCode').value}`;
      navigator.clipboard?.writeText(txt);
      ui.toast('Copied solution and test code', 'success');
    },
    copyProbeLogs() {
      navigator.clipboard?.writeText(document.getElementById('agentProbeLogs').innerText);
      ui.toast('Copied Agent Probe logs', 'success');
    },
    loadSampleTask() {
      document.getElementById('taskIdInput').value = 'task_calc_stats';
      document.getElementById('taskTitle').value = 'Add Statistical Aggregator Functions';
      document.getElementById('solutionCode').value = `def calc_stats(numbers):\n    if not numbers:\n        return {"mean": 0.0, "total": 0}\n    total = sum(numbers)\n    return {"mean": total / len(numbers), "total": total}`;
      document.getElementById('testCode').value = `from solution import calc_stats\n\ndef test_normal():\n    res = calc_stats([2, 4, 6])\n    assert res["mean"] == 4.0\n    assert res["total"] == 12\n\ndef test_empty():\n    res = calc_stats([])\n    assert res["mean"] == 0.0`;
      ui.syncGutter('solutionCode', 'gutterSolution');
      ui.syncGutter('testCode', 'gutterTest');
      actions.markDirty('template');
      ui.toast('Loaded sample task', 'info');
    },
    confirmReset() {
      ui.closeResetModal();
      actions.loadSampleTask();
      state.latestResult = null;
      state.latestHarbor = null;
      state.harborAllowed = false;
      state.needsReevaluation = false;
      document.getElementById('decisionBadge').className = 'badge';
      document.getElementById('decisionBadge').innerText = 'AWAITING EVALUATION';
      document.getElementById('btnDownloadHarbor').disabled = true;
      document.getElementById('btnDownloadEvidence').disabled = true;
      ui.renderTimeline({});
      ui.toast('Workbench reset', 'info');
    }
  };

  const palette = {
    items: [
      { label: 'Go to Overview', hint: 'G O', run: () => views.switchTo('overview') },
      { label: 'Go to Repositories', hint: 'G R', run: () => views.switchTo('repositories') },
      { label: 'Go to Task Factory', hint: 'G T', run: () => views.switchTo('factory') },
      { label: 'Go to Quality Gate', hint: 'G Q', run: () => views.switchTo('gate') },
      { label: 'Go to Calibration Lab', hint: 'G C', run: () => views.switchTo('calibration') },
      { label: 'Go to Evidence Vault', hint: 'G V', run: () => views.switchTo('vault') },
      { label: 'Go to Settings', hint: 'G S', run: () => views.switchTo('settings') },
      { label: 'Evaluate Triad Quality Gate', hint: 'Ctrl+Enter', run: () => actions.evaluate() },
      { label: 'Parse Selected Repository', hint: '', run: () => { views.switchTo('repositories'); actions.ingest(); } },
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
      const box = document.getElementById('cmdList');
      box.innerHTML = palette.items
        .map((c, idx) => ({ c, idx }))
        .filter(x => x.c.label.toLowerCase().includes(q))
        .map(x => `<button class="nav-item justify-between" onclick="MG.palette.exec(${x.idx})"><span>${utils.esc(x.c.label)}</span><kbd class="mono text-xxs text-mut">${utils.esc(x.c.hint)}</kbd></button>`)
        .join('');
    },
    exec(idx) { palette.close(); palette.items[idx]?.run(); }
  };

  const tour = {
    active: false, step: 0,
    steps: [
      { text: 'Step 1: Ingest the real preset_calculator repository via /api/ingest.', action: () => { views.switchTo('repositories'); document.getElementById('repoSelect').value = 'preset_calculator'; return actions.ingest(); } },
      { text: 'Step 2: Load the sample task into Task Engineering Studio.', action: () => { views.switchTo('factory'); actions.loadSampleTask(); } },
      { text: 'Step 3: Execute the real Triad Quality Gate against the backend.', action: () => actions.evaluate() },
      { text: 'Step 4: Inspect individual mutants, OracleShield AST checks, and Agent Probe logs in Quality Gate.', action: () => views.switchTo('gate') },
      { text: 'Step 5: Inspect the Calibration Lab statistical honesty guardrails & Evidence Vault.', action: () => views.switchTo('calibration') },
    ],
    toggle() {
      if (tour.active) tour.stop();
      else { tour.active = true; tour.step = 0; document.getElementById('tourBanner').classList.add('open'); tour.render(); }
    },
    stop() { tour.active = false; document.getElementById('tourBanner').classList.remove('open'); },
    render() {
      document.getElementById('tourStepBadge').innerText = `Judge Tour ${tour.step + 1}/${tour.steps.length}`;
      document.getElementById('tourText').innerText = tour.steps[tour.step].text;
      document.getElementById('tourActionBtn').innerText = tour.step === tour.steps.length - 1 ? 'Finish Tour' : 'Run Step & Next';
    },
    async next() {
      await tour.steps[tour.step].action();
      if (tour.step < tour.steps.length - 1) { tour.step++; tour.render(); }
      else { tour.stop(); ui.toast('Judge Mode tour completed', 'success'); }
    },
    prev() { if (tour.step > 0) { tour.step--; tour.render(); } }
  };

  function bindEditors() {
    [['solutionCode', 'gutterSolution'], ['testCode', 'gutterTest']].forEach(([taId, gtId]) => {
      const ta = document.getElementById(taId);
      const gt = document.getElementById(gtId);
      ta.addEventListener('scroll', () => { gt.scrollTop = ta.scrollTop; });
      ta.addEventListener('keydown', (e) => {
        if (e.key === 'Tab') {
          e.preventDefault();
          const s = ta.selectionStart, end = ta.selectionEnd;
          ta.value = ta.value.substring(0, s) + '    ' + ta.value.substring(end);
          ta.selectionStart = ta.selectionEnd = s + 4;
          ui.syncGutter(taId, gtId);
        }
      });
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
        const map = { o: 'overview', r: 'repositories', t: 'factory', q: 'gate', c: 'calibration', v: 'vault', s: 'settings' };
        const target = map[e.key.toLowerCase()];
        if (target) { e.preventDefault(); views.switchTo(target); state.gPressedAt = 0; }
      }
    });
  }

  function init() {
    try { const t = localStorage.getItem('mg_theme'); if (t) document.documentElement.setAttribute('data-theme', t); } catch {}
    store.restoreDraft();
    bindEditors();
    bindShortcuts();
    ui.renderTimeline({});
    ui.updateVNext();
    actions.checkHealth();
    actions.refreshOverview();
    actions.loadTrack1Overview();
    actions.loadCalibration();
  }

  window.addEventListener('DOMContentLoaded', init);

  return { ui, views, actions, store, palette, tour };
})();
</script>
</body>
</html>
"""
