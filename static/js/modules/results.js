/* ─────────────────────────────────────────────────────────────────────────── */
/* Results Rendering & Display                                                 */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query, escHtml } from '../utils/helpers.js';
import { SELECTORS, CONFIG } from '../utils/config.js';
import { getResults, getVulns, getRegressions } from './state.js';

export function renderStandardStats(data) {
  const row = query(SELECTORS.statsRow);
  if (!row) return;
  
  const total = data.total || 0;
  const passed = data.passed || 0;
  const failed = data.failed || 0;
  const skipped = data.skipped || 0;
  const pct = total > 0 ? Math.round((passed * 100) / total) : 0;
  
  row.innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Total</div>
      <div class="stat-value">${total}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Réussi</div>
      <div class="stat-value" style="color:#22dd77;">${passed}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Échoué</div>
      <div class="stat-value" style="color:#ff666f;">${failed}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Ignoré</div>
      <div class="stat-value" style="color:#888;">${skipped}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Succès</div>
      <div class="stat-value" style="color:#44aaff;">${pct}%</div>
    </div>
  `;
}

export function renderSecurityStats(data) {
  const row = query(SELECTORS.statsRow);
  if (!row) return;
  
  const vulns = data.vulnerabilities || [];
  const critical = vulns.filter(v => v.severity === 'CRITICAL').length;
  const high = vulns.filter(v => v.severity === 'HIGH').length;
  const medium = vulns.filter(v => v.severity === 'MEDIUM').length;
  const low = vulns.filter(v => v.severity === 'LOW').length;
  const total = vulns.length;
  
  row.innerHTML = `
    <div class="stat-card">
      <div class="stat-label">Total</div>
      <div class="stat-value">${total}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Critique</div>
      <div class="stat-value" style="color:#ff0000;">${critical}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Élevée</div>
      <div class="stat-value" style="color:#ff6600;">${high}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Moyenne</div>
      <div class="stat-value" style="color:#ffaa00;">${medium}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Basse</div>
      <div class="stat-value" style="color:#44aaff;">${low}</div>
    </div>
  `;
}

export function renderStandardSteps(data) {
  const body = query(SELECTORS.stepsBody);
  if (!body) return;
  
  const steps = data.steps || [];
  body.innerHTML = steps.map((s, i) => `
    <tr class="fade-in" style="--delay:${i * 50}ms;">
      <td><strong>${escHtml(s.step_name || 'N/A')}</strong></td>
      <td><span class="badge ${s.result}">${s.result}</span></td>
      <td>${escHtml(s.assertion_text || '')}</td>
      <td>${escHtml(s.result_detail || '')}</td>
      <td>${s.duration_ms || 0}ms</td>
    </tr>
  `).join('');
  
  query(SELECTORS.badgeSteps).textContent = steps.length;
}

export function renderSecurityVulnerabilities(data) {
  const body = query(SELECTORS.vulnsBody);
  if (!body) return;
  
  const vulns = data.vulnerabilities || [];
  body.innerHTML = vulns.map((v, i) => `
    <tr class="fade-in" style="--delay:${i * 50}ms;">
      <td><strong>${escHtml(v.name || 'N/A')}</strong></td>
      <td><span class="sev-badge ${v.severity}">${v.severity}</span></td>
      <td>${escHtml(v.description || '')}</td>
      <td>${v.affected_endpoints || 'N/A'}</td>
    </tr>
  `).join('');
  
  query(SELECTORS.badgeVulns).textContent = vulns.length;
}

export function renderRegressions(regressions) {
  const container = query(SELECTORS.regressionsContent);
  if (!container) return;
  
  if (!regressions || regressions.length === 0) {
    container.innerHTML = '<div class="empty-state"><div class="empty-icon">🟢</div><div class="empty-text">Aucune régression détectée</div></div>';
    query(SELECTORS.badgeRegressions).textContent = '0';
    return;
  }
  
  container.innerHTML = regressions.map((r, i) => `
    <div class="regression-card fade-in" style="--delay:${i * 50}ms;">
      <div class="reg-title">${escHtml(r.detected_in || 'N/A')}</div>
      <div class="reg-diff">
        <div class="diff-before">Avant: <strong>${escHtml(r.old_value || '–')}</strong></div>
        <div class="diff-arrow">→</div>
        <div class="diff-after">Maintenant: <strong>${escHtml(r.new_value || '–')}</strong></div>
      </div>
      ${r.severity ? `<div style="margin-top:8px;"><span class="sev-badge ${r.severity}">${r.severity}</span></div>` : ''}
    </div>
  `).join('');
  
  query(SELECTORS.badgeRegressions).textContent = regressions.length;
}

export function displayAIAnalysis(analysis) {
  const aiDiv = query(SELECTORS.aiAnalysis);
  const aiText = query(SELECTORS.aiAnalysisText);
  
  if (aiDiv && aiText) {
    aiDiv.style.display = 'block';
    aiText.innerHTML = (analysis || 'Pas d\'analyse disponible').replace(/\n/g, '<br>');
  }
}
