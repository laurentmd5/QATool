/* ─────────────────────────────────────────────────────────────────────────── */
/* Execution Handlers — Full Logic from Original                               */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query, escHtml } from '../utils/helpers.js';
import { CONFIG, SELECTORS } from '../utils/config.js';
import { setStatus, setProgress, switchResultTab, updateBaselineInfo } from '../modules/ui.js';
import { log, clearLogs } from '../modules/logger.js';
import { getState, setState } from '../modules/state.js';

export function initExecutionHandlers() {
  // Already handled in app.js via onclick handlers
}

// ─── AUTHENTICATION PARAMETER HELPER ──────────────────────────────────────────
export function getAuthParam() {
  try {
    const authConfig = localStorage.getItem('auth_config');
    if (!authConfig) return '';
    
    const parsed = JSON.parse(authConfig);
    if (!parsed || parsed.type === 'none') return '';
    
    // Return URL-encoded JSON string
    return encodeURIComponent(JSON.stringify(parsed));
  } catch (e) {
    console.error('Erreur lecture auth_config:', e);
    return '';
  }
}

// ─── DOWNLOAD REPORT FUNCTIONS ────────────────────────────────────────────────

export function downloadReport(format) {
  const url = document.getElementById('baseUrl')?.value?.trim() || '';
  const mode = getState().currentMode || 'standard';
  
  if (!url) {
    log('URL requise pour télécharger un rapport', 'warn');
    return;
  }
  
  const link = document.createElement('a');
  link.href = `/download/report?url=${encodeURIComponent(url)}&mode=${encodeURIComponent(mode)}&format=${format}`;
  link.download = `ekengue-report-${mode}.${format}`;
  link.click();
  
  if (typeof log === 'function') {
    log(`Téléchargement rapport ${format.toUpperCase()} lancé`, 'success');
  }
}

export function showDownloadBar(mode) {
  // Supprimer une barre existante
  const existing = document.getElementById('downloadBar');
  if (existing) existing.remove();
  
  const bar = document.createElement('div');
  bar.id = 'downloadBar';
  bar.style.cssText = [
    'display:flex', 'gap:8px', 'padding:10px 14px',
    'background:var(--bg1)', 'border:1px solid var(--border)',
    'border-radius:8px', 'align-items:center', 'flex-wrap:wrap',
    'margin-bottom:12px'
  ].join(';');
  
  const label = `<span style="font:600 10px var(--mono);color:var(--text-muted);
    letter-spacing:.1em;text-transform:uppercase;margin-right:8px">
    📥 Télécharger :</span>`;
  
  const btnStyle = [
    'padding:5px 12px', 'border-radius:6px', 'border:1px solid var(--border2)',
    'background:var(--bg2)', 'color:var(--text)', 'font:600 10px var(--mono)',
    'cursor:pointer', 'transition:all .2s'
  ].join(';');
  
  const htmlBtn = `<button style="${btnStyle}" onclick="downloadReport('html')">HTML</button>`;
  const jsonBtn = `<button style="${btnStyle}" onclick="downloadReport('json')">JSON</button>`;
  const pdfBtn = mode === 'security'
    ? `<button style="${btnStyle}" onclick="downloadReport('pdf')">PDF</button>`
    : '';
  
  bar.innerHTML = label + htmlBtn + jsonBtn + pdfBtn;
  
  // Insérer en haut du panel overview, après statsRow
  const statsRow = document.getElementById('statsRow');
  if (statsRow && statsRow.parentNode) {
    statsRow.parentNode.insertBefore(bar, statsRow.nextSibling);
  } else {
    // Fallback: insérer au début de emptyState
    const emptyState = document.getElementById('emptyState');
    if (emptyState && emptyState.parentNode) {
      emptyState.parentNode.insertBefore(bar, emptyState);
    }
  }
}

function disableButtons(disabled) {
  [SELECTORS.runStandardBtn, SELECTORS.runSecurityBtn, SELECTORS.runSentinelBtn, '#runOpenAPIBtn'].forEach(sel => {
    const btn = query(sel);
    if (btn) btn.disabled = disabled;
  });
}

function clearResults() {
  setState({ allResults: [], allRegressions: [], allVulns: [] });
  document.getElementById('stepsBody').innerHTML = '';
  document.getElementById('vulnsBody').innerHTML = '';
  document.getElementById('regressionsContent').innerHTML = '<div class="empty-state"><div class="empty-icon">🟢</div><div class="empty-text">Aucune régression détectée</div></div>';
  document.getElementById('statsRow').innerHTML = '';
  document.getElementById('progressSection').style.display = 'none';
  document.getElementById('aiAnalysis').style.display = 'none';
  document.getElementById('emptyState').style.display = 'flex';
  document.getElementById('badge-steps').style.display = 'none';
  document.getElementById('badge-regressions').style.display = 'none';
  document.getElementById('badge-vulns').style.display = 'none';
  
  // Supprime la barre de téléchargement
  const downloadBar = document.getElementById('downloadBar');
  if (downloadBar) downloadBar.remove();
}

function addStepRow(r, idx) {
  const tbody = document.getElementById('stepsBody');
  const tr = document.createElement('tr');
  tr.className = 'step-row';
  tr.style.animationDelay = (idx * 0.05) + 's';
  
  // Build HTML for load metrics if present
  let loadMetricsHtml = '';
  if (r.load_metrics) {
    const lm = r.load_metrics;
    loadMetricsHtml = `<div style="font-size:10px;color:var(--text-muted);margin-top:6px;padding:6px;background:rgba(59,130,246,0.1);border-radius:3px;font-family:var(--mono)">
      <div>Load: ${lm.total_requests} reqs, ${lm.concurrent_users} users</div>
      <div>Success: ${(lm.success_rate||0).toFixed(1)}% | P95: ${(lm.latencies?.p95_ms||0).toFixed(0)}ms</div>
    </div>`;
  }
  
  tr.innerHTML = `
    <td style="font-family:var(--mono);font-size:11px;color:var(--text-muted)">${r.step||idx}</td>
    <td><span class="action-tag">${r.action||''}</span></td>
    <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${escHtml(r.description||'')}${loadMetricsHtml}</td>
    <td><span class="badge ${r.status||'SKIP'}">${r.status||'SKIP'}</span></td>
    <td style="font-size:11px;color:var(--text-dim);max-width:220px;overflow:hidden;text-overflow:ellipsis">${escHtml(r.message||'')}</td>
    <td><span class="ms-tag">${r.duration_ms||0}</span></td>`;
  tbody.appendChild(tr);
  const badgeSteps = document.getElementById('badge-steps');
  if (tbody.rows.length > 0) {
    badgeSteps.textContent = tbody.rows.length;
    badgeSteps.style.display = 'inline-flex';
  }
}

function renderStandardStats(results) {
  const passed = results.filter(r => r.status === 'PASS').length;
  const failed = results.filter(r => r.status === 'FAIL').length;
  const errors = results.filter(r => r.status === 'ERROR').length;
  const total = results.length;
  const rate = total ? Math.round(passed/total*100) : 0;

  document.getElementById('statsRow').innerHTML = `
    <div class="stats-row standard-stats">
      <div class="stat-card accent-teal"><div class="stat-value">${total}</div><div class="stat-label">TOTAL</div></div>
      <div class="stat-card accent-green"><div class="stat-value">${passed}</div><div class="stat-label">RÉUSSIS</div></div>
      <div class="stat-card accent-red"><div class="stat-value">${failed}</div><div class="stat-label">ÉCHECS</div></div>
      <div class="stat-card accent-amber"><div class="stat-value">${errors}</div><div class="stat-label">ERREURS</div></div>
      <div class="stat-card ${rate===100?'accent-green':rate>=70?'accent-amber':'accent-red'}">
        <div class="stat-value">${rate}%</div><div class="stat-label">TAUX</div>
      </div>
    </div>`;
}

async function loadBaselineInfo() {
  const url = query('#baseUrl').value.trim();
  if (!url) return;
  try {
    const resp = await fetch(`/baseline/info?url=${encodeURIComponent(url)}`);
    const data = await resp.json();
    updateBaselineInfo(data);
  } catch(e) {}
}

export async function runStandard() {
  const url = query('#baseUrl').value.trim();
  const key = query('#apiKey').value.trim();
  const scenario = query('#scenarioInput').value.trim();
  if (!url || !scenario) return alert('URL et scénario requis');
  if (!key) return alert('⚠️ Clé API Gemini requise. Saisissez-la dans le champ "Clé API Gemini"');

  clearResults();
  disableButtons(true);
  setStatus('running', 'EN COURS');
  log('Démarrage — mode tests standards', 'info');
  log(`Cible: ${url}`, 'info');

  const state = getState();
  if (state.eventSource) state.eventSource.close();

  const authParam = getAuthParam();
  const authQuery = authParam ? `&auth=${authParam}` : '';
  const es = new EventSource(`/run/standard?url=${encodeURIComponent(url)}&key=${encodeURIComponent(key)}&scenario=${encodeURIComponent(scenario)}${authQuery}`);
  setState({ eventSource: es });

  let stepIdx = 0;
  let totalSteps = 0;
  let allResults = [];

  es.onmessage = function(e) {
    const data = JSON.parse(e.data);

    if (data.type === 'plan') {
      totalSteps = data.total;
      log(`Plan généré: "${data.title}" — ${totalSteps} étapes`, 'ai');
      setProgress(0, 'standard');
      document.getElementById('progressTitle').textContent = `Exécution — ${data.title}`;
    } else if (data.type === 'step') {
      stepIdx++;
      const pct = (stepIdx / totalSteps) * 100;
      setProgress(pct, 'standard');
      allResults.push(data.result);
      addStepRow(data.result, stepIdx);
      const icon = data.result.status === 'PASS' ? '✓' : data.result.status === 'FAIL' ? '✗' : '!';
      log(`[${stepIdx}/${totalSteps}] ${icon} ${data.result.description} — ${data.result.message}`,
          data.result.status === 'PASS' ? 'success' : data.result.status === 'FAIL' ? 'error' : 'warn');
    } else if (data.type === 'context_captured') {
      log(`📎 ${data.message}`, 'info');
    } else if (data.type === 'done') {
      renderStandardStats(allResults);
      showDownloadBar('standard');
      if (data.analysis) {
        document.getElementById('aiAnalysis').style.display = 'block';
        document.getElementById('aiAnalysisText').textContent = data.analysis;
        log('Analyse IA générée', 'ai');
      }
      const ok = allResults.every(r => r.status === 'PASS');
      setStatus(ok ? 'done-ok' : 'done-fail', ok ? 'SUCCÈS' : 'ÉCHECS');
      log(`Tests terminés — ${data.summary.passed}/${data.summary.total} réussis`, ok ? 'success' : 'error');
      disableButtons(false);
      es.close();
    } else if (data.type === 'error') {
      log('Erreur: ' + data.message, 'error');
      setStatus('done-fail', 'ERREUR');
      disableButtons(false);
      es.close();
    }
  };

  es.onerror = function() {
    setStatus('idle', 'IDLE');
    disableButtons(false);
    if (es.readyState === EventSource.CLOSED) return;
    log('Connexion SSE perdue', 'error');
  };
}

function addVulnRow(r, idx) {
  const tbody = document.getElementById('vulnsBody');
  if (r.status !== 'VULN') return;
  const tr = document.createElement('tr');
  tr.className = 'step-row';
  tr.innerHTML = `
    <td style="font-family:var(--mono);font-size:10px;color:var(--text-muted)">${r.check_id||''}</td>
    <td><span class="sev-badge MEDIUM">${r.owasp_id||'?'}</span></td>
    <td style="font-size:11px;font-weight:500">${escHtml(r.name||r.description||'')}</td>
    <td><span class="sev-badge ${r.severity}">${r.severity||'?'}</span></td>
    <td><span class="badge VULN">VULN</span></td>
    <td style="font-size:10px;color:var(--red);font-family:var(--mono);max-width:180px">${escHtml(r.vuln_details||r.message||'')}</td>`;
  tbody.appendChild(tr);
  const count = tbody.rows.length;
  const badgeVulns = document.getElementById('badge-vulns');
  if (count > 0) {
    badgeVulns.textContent = count;
    badgeVulns.style.display = 'inline-flex';
  }
}

function addFixRow(fix) {
  const container = document.getElementById('fixesTabContent');
  if (container.querySelector('.empty-state')) {
    container.innerHTML = '';
  }
  
  const fixEl = document.createElement('div');
  fixEl.className = 'fix-card';
  fixEl.style.cssText = `margin:12px 0;padding:14px;background:rgba(245,157,11,0.08);border-left:4px solid #f59e0b;border-radius:8px;font-size:11px;line-height:1.6`;
  
  const severity = fix.severity || 'MEDIUM';
  const sevColor = severity === 'CRITICAL' ? '#ef4444' : severity === 'HIGH' ? '#f97316' : '#f59e0b';
  
  // Code AVANT/APRÈS
  let codeSection = '';
  if (fix.affected_code && fix.fixed_code) {
    const beforeCode = escHtml((fix.affected_code || '').substring(0, 280));
    const afterCode = escHtml((fix.fixed_code || '').substring(0, 280));
    codeSection = `
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
      <div>
        <div style="font-weight:600;color:#d32f2f;font-size:10px;margin-bottom:4px">❌ AVANT (Vulnérable)</div>
        <div style="background:rgba(211,47,47,0.1);padding:6px;border-radius:4px;font-family:var(--mono);font-size:8px;overflow:auto;max-height:100px;color:var(--text-code);border-left:2px solid #d32f2f">
${beforeCode}
        </div>
      </div>
      <div>
        <div style="font-weight:600;color:#27ae60;font-size:10px;margin-bottom:4px">✅ APRÈS (Corrigé)</div>
        <div style="background:rgba(39,174,96,0.1);padding:6px;border-radius:4px;font-family:var(--mono);font-size:8px;overflow:auto;max-height:100px;color:var(--text-code);border-left:2px solid #27ae60">
${afterCode}
        </div>
      </div>
    </div>`;
  } else if (fix.fixed_code) {
    const code = escHtml((fix.fixed_code || '').substring(0, 350));
    codeSection = `
    <div style="margin-top:8px">
      <div style="font-weight:600;color:#27ae60;font-size:10px;margin-bottom:4px">✅ Code Corrigé</div>
      <div style="background:rgba(39,174,96,0.1);padding:6px;border-radius:4px;font-family:var(--mono);font-size:8px;overflow:auto;max-height:100px;color:var(--text-code);border-left:2px solid #27ae60">
${code}
      </div>
    </div>`;
  }
  
  // Test case et Références
  let testRefSection = '';
  if (fix.test_case || (fix.references && fix.references.length > 0)) {
    testRefSection = '<div style="margin-top:8px;border-top:1px solid rgba(255,255,255,0.1);padding-top:8px">';
    
    if (fix.test_case) {
      testRefSection += `<div style="margin-bottom:6px"><strong style="color:var(--amber)">🧪 Test Case:</strong><br><span style="color:var(--text-dim);font-style:italic">${escHtml(fix.test_case.substring(0, 120))}</span></div>`;
    }
    
    if (fix.references && fix.references.length > 0) {
      const refs = fix.references.slice(0, 2).map(r => `<span style="background:rgba(100,200,255,0.2);padding:2px 6px;border-radius:3px;margin-right:4px;color:#60a5fa">${escHtml(r)}</span>`).join('');
      testRefSection += `<div><strong style="color:var(--blue)">📚 Références:</strong><br>${refs}</div>`;
    }
    
    testRefSection += '</div>';
  }
  
  fixEl.innerHTML = `
    <div style="display:flex;justify-content:space-between;margin-bottom:8px;flex-wrap:wrap;gap:6px">
      <div style="font-weight:600;color:${sevColor};flex:1">[${severity}] ${escHtml(fix.vulnerability_type || 'Fix')}</div>
      <div style="color:var(--text-muted);font-family:var(--mono);font-size:10px">${escHtml(fix.endpoint || '?')}</div>
    </div>
    ${fix.root_cause ? `<div style="color:var(--text-dim);margin-bottom:6px"><strong>🔍 Cause:</strong> ${escHtml(fix.root_cause)}</div>` : ''}
    ${fix.explanation ? `<div style="color:var(--text-dim);margin-bottom:6px"><strong>💡 Solution:</strong> ${escHtml(fix.explanation.substring(0, 140))}</div>` : ''}
    ${codeSection}
    ${testRefSection}
  `;
  
  container.appendChild(fixEl);
  const fixCount = container.querySelectorAll('.fix-card').length;
  const badgeFixes = document.getElementById('badge-fixes');
  badgeFixes.textContent = fixCount;
  if (fixCount > 0) {
    badgeFixes.style.display = 'inline-flex';
  }
}

function renderSecurityStats(score) {
  const circumference = 2 * Math.PI * 26;
  const offset = circumference - (score.score / 100) * circumference;
  const ringColor = score.score >= 75 ? 'var(--green)' : score.score >= 50 ? 'var(--amber)' : 'var(--red)';

  document.getElementById('statsRow').innerHTML = `
    <div class="stats-row security-stats">
      <div class="score-card">
        <div class="score-ring-wrap">
          <svg width="64" height="64" viewBox="0 0 60 60">
            <circle class="score-ring-bg" cx="30" cy="30" r="26"/>
            <circle class="score-ring-fill" cx="30" cy="30" r="26"
              stroke="${ringColor}"
              stroke-dasharray="${circumference}"
              stroke-dashoffset="${offset}"/>
          </svg>
          <div class="score-text" style="color:${ringColor}">${score.score}</div>
        </div>
        <div class="score-info">
          <div class="grade" style="color:${ringColor}">${score.grade}</div>
          <div class="risk">Risque ${score.risk_level}</div>
          <div class="checks-count">${score.total_checks} checks</div>
        </div>
      </div>
      <div class="stat-card accent-green"><div class="stat-value">${score.passed}</div><div class="stat-label">PASS</div></div>
      <div class="stat-card ${score.vulnerabilities>0?'accent-red':'accent-green'}">
        <div class="stat-value">${score.vulnerabilities}</div><div class="stat-label">VULNÉRABILITÉS</div>
      </div>
      <div class="stat-card accent-amber"><div class="stat-value">${score.errors||0}</div><div class="stat-label">ERREURS</div></div>
      <div class="stat-card accent-amber">
        <div class="stat-value" style="font-size:14px">${Object.entries(score.by_severity||{}).map(([k,v])=>`${k[0]}:${v}`).join(' ')||'–'}</div>
        <div class="stat-label">PAR SÉVÉRITÉ</div>
      </div>
    </div>`;
}

export async function runSecurity() {
  const url = query('#baseUrl').value.trim();
  const key = query('#apiKey').value.trim();
  const desc = query('#secAppDesc').value.trim();
  const mode = document.querySelector('input[name="secMode"]:checked').value;
  
  if (!url) return alert('URL requise');
  if (!key) return alert('⚠️ Clé API Gemini requise. Saisissez-la dans le champ "Clé API Gemini"');

  clearResults();
  disableButtons(true);
  setStatus('running', 'AUDIT');
  document.getElementById('rtab-vulns').style.display = 'flex';
  document.getElementById('rtab-fixes').style.display = 'flex';

  // Afficher la progress section
  document.getElementById('progressSection').style.display = 'block';
  document.getElementById('emptyState').style.display = 'none';

  const scanEl = document.createElement('div');
  scanEl.className = 'scan-line';
  document.body.appendChild(scanEl);
  setTimeout(() => scanEl.remove(), 3500);

  const modeLabel = mode === 'v2' ? 'OWASP V2 (Tests Réels)' : 'OWASP V1 (Gemini)';
  log(`Démarrage audit de sécurité ${modeLabel}`, 'ai');
  log(`Cible: ${url}`, 'info');

  const state = getState();
  if (state.eventSource) state.eventSource.close();

  // Choisir la route selon le mode
  const route = mode === 'v2' ? '/run/security-v2' : '/run/security';
  const authParam = getAuthParam();
  const authQuery = authParam ? `&auth=${authParam}` : '';
  const es = new EventSource(`${route}?url=${encodeURIComponent(url)}&key=${encodeURIComponent(key)}&desc=${encodeURIComponent(desc)}${authQuery}`);
  setState({ eventSource: es });

  let checkIdx = 0, totalChecks = 0;
  let allResults = [], allVulns = [], allFixes = [];

  es.onmessage = function(e) {
    const data = JSON.parse(e.data);

    if (data.type === 'plan') {
      totalChecks = data.total;
      log(`Plan d'audit: ${totalChecks} checks OWASP générés`, 'ai');
      setProgress(0, 'security');
      document.getElementById('progressTitle').textContent = `Audit OWASP — ${totalChecks} checks`;
    } else if (data.type === 'check') {
      checkIdx++;
      setProgress((checkIdx / totalChecks) * 100, 'security');
      allResults.push(data.result);
      addStepRow({
        step: checkIdx,
        action: data.result.owasp_id || 'SEC',
        description: data.result.name,
        status: data.result.status,
        message: data.result.message,
        duration_ms: data.result.duration_ms,
      }, checkIdx);
      if (data.result.status === 'VULN') {
        allVulns.push(data.result);
        addVulnRow(data.result, checkIdx);
        log(`⚠ VULNÉRABILITÉ [${data.result.severity}]: ${data.result.name} — ${data.result.message}`, 'vuln');
        switchResultTab('vulns');
      } else {
        log(`[${checkIdx}/${totalChecks}] ${data.result.name}: ${data.result.message}`,
          data.result.status === 'PASS' ? 'success' : 'warn');
      }
    } else if (data.type === 'fixes') {
      // Afficher les recommendations de fix
      if (data.fixes && data.fixes.length > 0) {
        log(`✅ ${data.fixes.length} recommendation(s) de fix générée(s)`, 'success');
        data.fixes.forEach(fix => addFixRow(fix));
      }
    } else if (data.type === 'notification_sent') {
      // Notifier que les alertes sont envoyées
      if (data.channels && data.channels.length > 0) {
        log(`📤 Alertes envoyées à: ${data.channels.join(', ')}`, 'success');
      }
    } else if (data.type === 'context_captured') {
      log(`📎 ${data.message}`, 'info');
    } else if (data.type === 'done') {
      renderSecurityStats(data.score);
      showDownloadBar('security');
      const vulnCount = allVulns.length;
      const status = vulnCount === 0 ? 'done-ok' : data.score.grade === 'F' ? 'done-fail' : 'done-warn';
      setStatus(status, `SCORE ${data.score.score}/100`);
      log(`Audit terminé — Score: ${data.score.score}/100 (${data.score.grade}) — ${vulnCount} vulnérabilité(s)`,
          vulnCount === 0 ? 'success' : 'vuln');
      disableButtons(false);
      es.close();
    } else if (data.type === 'error') {
      const errorMsg = data.message || 'Erreur inconnue';
      log('❌ ERREUR: ' + errorMsg, 'error');
      
      // Améliorer le message affiché selon le type d'erreur
      let userMessage = 'ERREUR';
      if (errorMsg.includes('API') || errorMsg.includes('Gemini')) {
        userMessage = 'ERR: API KEY';
      } else if (errorMsg.includes('Connection') || errorMsg.includes('timeout')) {
        userMessage = 'ERR: CONNEXION';
      }
      
      setStatus('done-fail', userMessage);
      disableButtons(false);
      es.close();
    }
  };

  es.onerror = function() {
    setStatus('idle', 'IDLE');
    disableButtons(false);
    if (es.readyState === EventSource.CLOSED) return;
    log('Connexion SSE perdue', 'error');
    es.close();
  };
}

function renderSentinelStats(summary) {
  const health = summary.health_status;
  const healthColors = {HEALTHY:'var(--green)',DEGRADED:'var(--amber)',CRITICAL:'var(--red)'};
  const hc = healthColors[health] || 'var(--text-dim)';

  document.getElementById('statsRow').innerHTML = `
    <div class="stats-row sentinel-stats">
      <div class="stat-card" style="border-color:${hc};background:${hc}11">
        <div class="stat-value" style="color:${hc};font-size:14px">${health}</div>
        <div class="stat-label">SANTÉ</div>
      </div>
      <div class="stat-card accent-green"><div class="stat-value">${summary.passed}</div><div class="stat-label">RÉUSSIS</div></div>
      <div class="stat-card ${summary.failed>0?'accent-red':''}">
        <div class="stat-value">${summary.failed}</div><div class="stat-label">ÉCHECS</div>
      </div>
      <div class="stat-card ${summary.regressions_critical>0?'accent-red':summary.regressions_warning>0?'accent-amber':''}">
        <div class="stat-value">${summary.regressions_total}</div><div class="stat-label">RÉGRESSIONS</div>
      </div>
      <div class="stat-card accent-red">
        <div class="stat-value">${summary.regressions_critical}</div><div class="stat-label">CRITIQUES</div>
      </div>
    </div>`;
}

function renderRegressions(regressions) {
  const container = document.getElementById('regressionsContent');
  const badgeRegressions = document.getElementById('badge-regressions');
  
  if (!regressions || regressions.length === 0) {
    container.innerHTML = '<div class="empty-state"><div class="empty-icon">🟢</div><div class="empty-text">Aucune régression détectée</div><div class="empty-sub">Votre application se comporte comme la baseline</div></div>';
    badgeRegressions.style.display = 'none';
    return;
  }

  badgeRegressions.textContent = regressions.length;
  badgeRegressions.style.display = 'inline-flex';
  const list = document.createElement('div');
  list.className = 'regression-list';

  regressions.forEach(r => {
    const icons = {CRITICAL:'🔴', WARNING:'🟡', INFO:'🔵'};
    const div = document.createElement('div');
    div.className = `regression-card ${r.severity}`;
    div.innerHTML = `
      <div class="reg-icon">${icons[r.severity]||'⚪'}</div>
      <div class="reg-main">
        <div class="reg-type">${escHtml(r.label||r.type)}</div>
        <div class="reg-endpoint">${escHtml(r.endpoint)}</div>
        <div class="reg-detail">${escHtml(r.details||'')}</div>
        <div class="reg-diff">
          <span class="before">${escHtml(r.baseline)}</span>
          <span class="arrow">→</span>
          <span class="after">${escHtml(r.current)}</span>
        </div>
      </div>
      <span class="sev-badge ${r.severity}">${r.severity}</span>`;
    list.appendChild(div);
  });

  container.innerHTML = '';
  container.appendChild(list);
}

// ─── FIX 2: Icon & level pour les steps Sentinel ─────────────────────────────
function getSentinelStepIcon(status) {
  switch (status) {
    case 'PASS':  return '✓'
    case 'FAIL':  return '✗'
    case 'ERROR': return '!'
    case 'SKIP':  return '⏭'  // nouvelle icône SKIP
    default:      return '·'
  }
}

function getSentinelStepLevel(status) {
  switch (status) {
    case 'PASS':  return 'success'
    case 'FAIL':  return 'error'
    case 'ERROR': return 'error'
    case 'SKIP':  return 'info'    // ← gris, pas rouge
    default:      return 'info'
  }
}

export async function runSentinel() {
  const url = query('#baseUrl').value.trim();
  const key = query('#apiKey').value.trim();
  const scenario = query('#sentinelScenario').value.trim();
  if (!url || !scenario) return alert('URL et scénario requis');
  if (!key) return alert('⚠️ Clé API Gemini requise. Saisissez-la dans le champ "Clé API Gemini"');

  clearResults();
  disableButtons(true);
  setStatus('running', 'SENTINELLE');
  document.getElementById('rtab-regressions').style.display = 'flex';
  log('Démarrage mode Sentinelle', 'ai');

  const state = getState();
  if (state.eventSource) state.eventSource.close();

  const authParam = getAuthParam();
  const authQuery = authParam ? `&auth=${authParam}` : '';
  const es = new EventSource(`/run/sentinel?url=${encodeURIComponent(url)}&key=${encodeURIComponent(key)}&scenario=${encodeURIComponent(scenario)}${authQuery}`);
  setState({ eventSource: es });

  let stepIdx = 0, totalSteps = 0;
  let allResults = [];

  es.onmessage = function(e) {
    const data = JSON.parse(e.data);

    if (data.type === 'plan') {
      totalSteps = data.total;
      setProgress(0, 'sentinel');
      log(`Plan Sentinelle: ${totalSteps} étapes`, 'ai');
    } else if (data.type === 'step') {
      stepIdx++;
      setProgress((stepIdx/totalSteps)*100, 'sentinel');
      allResults.push(data.result);
      addStepRow(data.result, stepIdx);
      // FIX 2: SKIP doit afficher · gris, pas ✗ rouge
      const icon  = getSentinelStepIcon(data.result.status);
      const level = getSentinelStepLevel(data.result.status);
      log(`${icon} [${stepIdx}/${totalSteps}] ${data.result.description} — ${data.result.message}`, level);
    } else if (data.type === 'sentinel_recommendations') {
      const recs = data.data;
      if (window.renderSentinelRecommendations) {
        window.renderSentinelRecommendations(recs);
      }
    } else if (data.type === 'context_captured') {
      log(`📎 ${data.message}`, 'info');
    } else if (data.type === 'done') {
      renderSentinelStats(data.summary);
      showDownloadBar('sentinel');
      renderRegressions(data.regressions);
      updateBaselineInfo(data.baseline_info);

      const health = data.summary.health_status;
      const statusMap = {HEALTHY:'done-ok', DEGRADED:'done-warn', CRITICAL:'done-fail'};
      setStatus(statusMap[health]||'idle', health);

      if (data.regressions.length > 0) {
        log(`${data.regressions.length} régression(s) détectée(s)!`, 'warn');
        switchResultTab('regressions');
      } else {
        log('Aucune régression — baseline confirmée', 'success');
      }

      if (data.baseline_info && !data.baseline_info.exists) {
        log('✅ Baseline créée — référence pour les prochains tests', 'success');
      }
      
      // ÉTAPE 4: Recharger la carte baseline après le run
      if (window.reloadBaselineCard) {
        setTimeout(() => window.reloadBaselineCard(), 500);
      }
      
      disableButtons(false);
      es.close();
    } else if (data.type === 'error') {
      log('Erreur: ' + data.message, 'error');
      setStatus('idle', 'IDLE');
      disableButtons(false);
      es.close();
    }
  };
}

export async function discoverOpenAPI() {
  const url = query('#baseUrl').value.trim();
  if (!url) return alert('URL requise');

  const btn = document.getElementById('discoverBtn');
  btn.disabled = true;
  btn.textContent = '🔍 ...';

  try {
    const resp = await fetch(`/openapi/discover?url=${encodeURIComponent(url)}`);
    const data = await resp.json();

    if (data.found) {
      const info = data.info;
      query('#specInfo').innerHTML = `✅ <strong>${escHtml(info.title)}</strong> v${info.version} — ${info.endpoints_count} endpoints`;
      query('#openApiUrl').value = data.spec_url;
      log(`Spec trouvée: ${data.spec_url}`, 'success');
    } else {
      query('#specInfo').innerHTML = '❌ Spec non trouvée — spécifier l\'URL manuellement';
      log('Auto-discover échoué', 'warn');
    }
  } catch (e) {
    query('#specInfo').innerHTML = `❌ Erreur: ${escHtml(e.message)}`;
    log(`Erreur découverte: ${e.message}`, 'error');
  } finally {
    btn.disabled = false;
    btn.textContent = '🔍 Découvrir';
  }
}

export async function runOpenAPI() {
  const url = query('#baseUrl').value.trim();
  const key = query('#apiKey').value.trim();
  const specUrl = query('#openApiUrl').value.trim();
  const testMode = query('#openApiMode').value;
  const enrich = query('#enrichCheck').checked;

  if (!url) return alert('URL requise');
  if (!key) return alert('⚠️ Clé API Gemini requise. Saisissez-la dans le champ "Clé API Gemini"');

  // ── Routing : fichier local OU URL ────────────────────────────────
  if (window.openApiFileContent) {
    await runOpenAPIWithFile(url, key, testMode, enrich);
    return;
  }

  // ── Comportement existant (URL / auto-discover) ───────────────────
  clearResults();
  disableButtons(true);
  setStatus('running', 'OPENAPI');
  document.getElementById('rtab-steps').style.display = 'flex';
  log('Démarrage mode OpenAPI', 'ai');

  const state = getState();
  if (state.eventSource) state.eventSource.close();

  const params = new URLSearchParams({
    url, key, spec_url: specUrl,
    test_mode: testMode, enrich: enrich.toString()
  });
  
  const authParam = getAuthParam();
  if (authParam) params.append('auth', authParam);

  const es = new EventSource(`/run/openapi?${params}`);
  setState({ eventSource: es });

  let stepIdx = 0, totalSteps = 0;
  let allResults = [];

  es.onmessage = function(e) {
    const data = JSON.parse(e.data);

    if (data.type === 'spec_info') {
      const info = data.info;
      log(`📋 ${escHtml(info.title)} v${info.version} — ${info.endpoints_count} endpoints`, 'ai');
    } else if (data.type === 'status') {
      log(data.message, 'info');
    } else if (data.type === 'auth_step') {
      // Handle authentication step (register/login)
      const r = data.result;
      const isPass = r.status === 'PASS';
      const icon = isPass ? '✓' : '✗';
      const level = isPass ? 'success' : 'error';
      log(`${icon} Auth [${r.step}] : ${r.message}`, level);
    } else if (data.type === 'auth_success') {
      // Handle successful authentication
      log(data.message, 'success');
      showAuthBanner('success', data.message);
    } else if (data.type === 'auth_warning') {
      // Handle authentication warning/failure
      log(data.message, 'warn');
      showAuthBanner('warn', data.message);
    } else if (data.type === 'plan') {
      totalSteps = data.total;
      setProgress(0, 'openapi');
      log(`Plan OpenAPI: ${totalSteps} étapes (mode: ${testMode})`, 'ai');
    } else if (data.type === 'step') {
      stepIdx++;
      setProgress((stepIdx/totalSteps)*100, 'openapi');
      allResults.push(data.result);
      addStepRow(data.result, stepIdx);
      log(`[${stepIdx}/${totalSteps}] ${data.result.description} — ${data.result.message}`,
          data.result.status === 'PASS' ? 'success' : 'error');
    } else if (data.type === 'done') {
      renderStandardStats(allResults);
      showDownloadBar('openapi');
      const passed = allResults.filter(r => r.status === 'PASS').length;
      const ok = passed === allResults.length;
      setStatus(ok ? 'done-ok' : 'done-fail', ok ? '✅ SUCCÈS' : '⚠️ RÉSULTATS');
      log(ok ? 'Test OpenAPI réussi!' : 'Certains tests ont échoué', ok ? 'success' : 'warn');
      switchResultTab('steps');
      disableButtons(false);
      es.close();
    } else if (data.type === 'error') {
      log('Erreur OpenAPI: ' + data.message, 'error');
      setStatus('idle', 'ERREUR');
      disableButtons(false);
      es.close();
    }
  };

  es.onerror = function() {
    log('Connexion SSE fermée', 'warn');
    disableButtons(false);
    es.close();
  };
}

// ── Run via upload fichier ─────────────────────────────────────────────────
async function runOpenAPIWithFile(url, key, testMode, enrich) {
  clearResults();
  disableButtons(true);
  setStatus('running', 'OPENAPI');
  document.getElementById('rtab-steps').style.display = 'flex';
  log(`Envoi du fichier ${window.openApiFileName || 'openapi.json'} au serveur...`, 'info');

  let runCompleted = false;

  try {
    const formData = new FormData();
    formData.append('url',       url);
    formData.append('key',       key);
    formData.append('test_mode', testMode);
    formData.append('enrich',    String(enrich));
    formData.append(
      'spec_file',
      new Blob([window.openApiFileContent], { type: 'application/json' }),
      window.openApiFileName || 'openapi.json'
    );

    const response = await fetch('/run/openapi/file', {
      method: 'POST',
      body:   formData
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({ error: response.statusText }));
      throw new Error(err.error || `HTTP ${response.status}`);
    }

    // ── Lire le flux SSE via ReadableStream ────────────────────────────
    const reader  = response.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let   buffer  = '';
    let   stepIdx = 0, totalSteps = 0;
    let   allResults = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const chunks = buffer.split('\n\n');
      buffer = chunks.pop();

      for (const chunk of chunks) {
        if (!chunk.startsWith('data: ')) continue;
        try {
          const data = JSON.parse(chunk.slice(6));

          if (data.type === 'spec_info') {
            const info = data.info;
            log(`📋 ${escHtml(info.title)} v${info.version} — ${info.endpoints_count} endpoints`, 'ai');
          } else if (data.type === 'status') {
            log(data.message, 'info');
          } else if (data.type === 'auth_step') {
            // Handle authentication step (register/login)
            const r = data.result;
            const isPass = r.status === 'PASS';
            const icon = isPass ? '✓' : '✗';
            const level = isPass ? 'success' : 'error';
            log(`${icon} Auth [${r.step}] : ${r.message}`, level);
          } else if (data.type === 'auth_success') {
            // Handle successful authentication
            log(data.message, 'success');
            showAuthBanner('success', data.message);
          } else if (data.type === 'auth_warning') {
            // Handle authentication warning/failure
            log(data.message, 'warn');
            showAuthBanner('warn', data.message);
          } else if (data.type === 'plan') {
            totalSteps = data.total;
            setProgress(0, 'openapi');
            log(`Plan OpenAPI: ${totalSteps} étapes (mode: ${testMode})`, 'ai');
          } else if (data.type === 'step') {
            stepIdx++;
            setProgress((stepIdx/totalSteps)*100, 'openapi');
            allResults.push(data.result);
            addStepRow(data.result, stepIdx);
            log(`[${stepIdx}/${totalSteps}] ${data.result.description} — ${data.result.message}`,
                data.result.status === 'PASS' ? 'success' : 'error');
          } else if (data.type === 'done') {
            renderStandardStats(allResults);
            showDownloadBar('openapi');
            const passed = allResults.filter(r => r.status === 'PASS').length;
            const ok = passed === allResults.length;
            setStatus(ok ? 'done-ok' : 'done-fail', ok ? '✅ SUCCÈS' : '⚠️ RÉSULTATS');
            log(ok ? 'Test OpenAPI réussi!' : 'Certains tests ont échoué', ok ? 'success' : 'warn');
            switchResultTab('steps');
            runCompleted = true;
          } else if (data.type === 'error') {
            log('Erreur OpenAPI: ' + data.message, 'error');
            setStatus('idle', 'ERREUR');
            runCompleted = true;
          } else if (data.type === 'warning') {
            log(data.message, 'warn');
          }
        } catch(e) {
          log(`SSE parse error : ${e.message}`, 'warn');
        }
      }
    }

  } catch(err) {
    if (!runCompleted) {
      log(`Erreur upload : ${err.message}`, 'error');
      setStatus('idle', 'ERREUR');
    }
  } finally {
    disableButtons(false);
  }
}
