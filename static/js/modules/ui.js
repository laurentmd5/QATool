/* ─────────────────────────────────────────────────────────────────────────── */
/* UI Manipulation & DOM Updates                                               */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query, queryAll, addClass, removeClass, setHtml, setText } from '../utils/helpers.js';
import { SELECTORS } from '../utils/config.js';

export function setStatus(status, text) {
  const el = query(SELECTORS.globalStatus);
  if (el) {
    el.className = 'status-pill ' + status;
    el.innerHTML = `<div class="pulse"></div><span>${text}</span>`;
  }
}

export function setProgress(pct, mode = 'standard') {
  const sec = query(SELECTORS.progressSection);
  const fill = query(SELECTORS.progressFill);
  const pctEl = query(SELECTORS.progressPct);
  
  if (sec) sec.style.display = 'block';
  if (query(SELECTORS.emptyState)) query(SELECTORS.emptyState).style.display = 'none';
  
  if (fill) {
    fill.className = `progress-fill ${mode === 'security' ? 'security-fill' : mode === 'sentinel' ? 'sentinel-fill' : ''}`;
    fill.style.width = pct + '%';
  }
  
  if (pctEl) pctEl.textContent = Math.round(pct) + '%';
}

export function disableButtons(disabled) {
  ['runStandardBtn', 'runSecurityBtn', 'runSentinelBtn'].forEach(id => {
    const btn = query('#' + id);
    if (btn) btn.disabled = disabled;
  });
}

export function clearResults() {
  setText(query(SELECTORS.stepsBody), '');
  setText(query(SELECTORS.vulnsBody), '');
  setText(query(SELECTORS.regressionsContent), '<div class="empty-state"><div class="empty-icon">🟢</div><div class="empty-text">Aucune régression détectée</div></div>');
  setText(query(SELECTORS.statsRow), '');
  query(SELECTORS.progressSection).style.display = 'none';
  query(SELECTORS.aiAnalysis).style.display = 'none';
  query(SELECTORS.emptyState).style.display = 'flex';
  setText(query(SELECTORS.badgeSteps), '–');
  setText(query(SELECTORS.badgeRegressions), '–');
  setText(query(SELECTORS.badgeVulns), '–');
}

export function switchResultTab(tab) {
  queryAll('.result-tab').forEach(t => removeClass(t, 'active'));
  queryAll('.tab-panel').forEach(p => removeClass(p, 'active'));
  
  const tabEl = query('#rtab-' + tab);
  const panelEl = query('#panel-' + tab);
  
  if (tabEl) addClass(tabEl, 'active');
  if (panelEl) addClass(panelEl, 'active');
}

export function updateModeTab(mode) {
  queryAll('.mode-tab').forEach(t => {
    t.className = 'mode-tab';
  });
  queryAll('.mode-content').forEach(c => removeClass(c, 'active'));
  
  const tabEl = query('#tab-' + mode);
  if (tabEl) tabEl.className = 'mode-tab active-' + mode;
  
  const contentEl = query('#mode-' + mode);
  if (contentEl) addClass(contentEl, 'active');
}

export function showResultTab(tabName, show) {
  const tabEl = query('#rtab-' + tabName);
  if (tabEl) {
    tabEl.style.display = show ? 'flex' : 'none';
  }
}

export function updateBaselineInfo(info) {
  const card = query(SELECTORS.baselineInfo);
  if (!card) return;
  
  if (!info || !info.exists) {
    card.className = 'baseline-card no-baseline';
    card.innerHTML = `
      <div class="baseline-status">⬤ Aucune baseline</div>
      <div class="baseline-meta">La 1ère exécution créera la référence</div>`;
  } else {
    const d = new Date(info.created_at).toLocaleString('fr-FR');
    card.className = 'baseline-card has-baseline';
    card.innerHTML = `
      <div class="baseline-status">⬤ Baseline active</div>
      <div class="baseline-meta">Créée le ${d}</div>
      <div class="baseline-meta">${info.steps_count || '?'} étapes · "${info.plan_title || ''}"</div>`;
  }
}
