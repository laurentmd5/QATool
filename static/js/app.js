/* ─────────────────────────────────────────────────────────────────────────── */
/* Application Entry Point & Initialization                                    */
/* ─────────────────────────────────────────────────────────────────────────── */

import { initModeHandlers, switchMode } from './handlers/modes.js';
import { runStandard, runSecurity, runSentinel, discoverOpenAPI, runOpenAPI, downloadReport, showDownloadBar, getAuthParam } from './handlers/executor.js';
import { log, clearLogs } from './modules/logger.js';
import { switchResultTab } from './modules/ui.js';
import { getCurrentMode } from './modules/state.js';
import { query } from './utils/helpers.js';

// ─── EXPOSE FUNCTIONS GLOBALLY FOR ONCLICK HANDLERS ────────────────────────
window.switchMode = switchMode;
window.switchResultTab = switchResultTab;

window.toggleKey = () => {
  const inp = query('#apiKey');
  inp.type = inp.type === 'password' ? 'text' : 'password';
};

window.toggleSidebar = () => {
  const sidebar = query('.sidebar');
  if (sidebar) {
    sidebar.classList.toggle('open');
  }
};

window.closeSidebarOnItem = () => {
  const sidebar = query('.sidebar');
  if (sidebar && window.innerWidth <= 767) {
    sidebar.classList.remove('open');
  }
};

window.setExample = (text) => {
  query('#scenarioInput').value = text;
};

window.runStandard = runStandard;
window.runSecurity = runSecurity;
window.runSentinel = runSentinel;
window.discoverOpenAPI = discoverOpenAPI;
window.runOpenAPI = runOpenAPI;

// State tracking & report download
window.getCurrentMode = getCurrentMode;
window.downloadReport = downloadReport;
window.showDownloadBar = showDownloadBar;
window.getAuthParam = getAuthParam;

window.resetBaseline = async () => {
  const url = query('#baseUrl')?.value?.trim().replace(/\/$/, '') || '';
  if (!url) return;
  if (!confirm('Supprimer la baseline ? La prochaine exécution créera une nouvelle référence.')) return;

  try {
    const res = await fetch('/baseline/delete', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({url}),
    });

    const data = await res.json();
    if (data.success || data.ok) {
      log('🗑 Baseline supprimée', 'info');
      updateBaselineInfo(null);
    } else {
      log(`Échec suppression baseline: ${data.message || 'inconnu'}`, 'warn');
    }
  } catch (e) {
    log(`Erreur reset baseline: ${e.message}`, 'error');
  }
};

// ─── OPENAPI FILE UPLOAD ──────────────────────────────────────────────────────
// ❌ BUG FIX: Use window directly to ensure dynamic access from executor.js
// (previously: let openApiFileContent; window.openApiFileContent = openApiFileContent; 
//  was a static copy, not a reference — changes to local var never propagated to window!

window.openApiFileContent  = null;   // Contenu du fichier
window.openApiFileName     = null;   // Nom du fichier

window.handleOpenApiFileSelect = (event) => {
  const file = event.target.files[0];
  if (file) loadOpenApiFile(file);
};

window.handleOpenApiFileDrop = (event) => {
  event.preventDefault();
  const zone = query('#openApiDropZone');
  if (zone) {
    zone.style.borderColor = 'var(--border2)';
    zone.style.background  = 'var(--bg2)';
  }
  const file = event.dataTransfer?.files[0];
  if (file) loadOpenApiFile(file);
};

function loadOpenApiFile(file) {
  if (!file.name.match(/\.(json|yaml|yml)$/i)) {
    log('Fichier invalide — formats acceptés : .json, .yaml, .yml', 'error');
    return;
  }

  const reader = new FileReader();

  reader.onload = (e) => {
    const content = e.target.result;

    // Validation JSON côté client (YAML validé côté serveur)
    if (file.name.endsWith('.json')) {
      try {
        JSON.parse(content);
      } catch(err) {
        log(`JSON invalide : ${err.message}`, 'error');
        return;
      }
    }

    // Stocker le contenu directement sur window
    window.openApiFileContent = content;
    window.openApiFileName    = file.name;

    // Désactiver le champ URL (priorité au fichier)
    const urlInput = query('#openApiUrl');
    if (urlInput) {
      urlInput.value       = '';
      urlInput.placeholder = 'URL désactivée — fichier chargé';
      urlInput.disabled    = true;
      urlInput.style.opacity = '0.4';
    }

    // Désactiver le bouton discover
    const discoverBtn = query('#discoverBtn');
    if (discoverBtn) {
      discoverBtn.disabled      = true;
      discoverBtn.style.opacity = '0.4';
    }

    // Afficher le nom du fichier
    const info     = query('#openApiFileInfo');
    const nameSpan = query('#openApiFileName');
    if (info && nameSpan) {
      nameSpan.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} Ko)`;
      info.style.display   = 'flex';
    }

    log(`Fichier chargé : ${file.name} (${(file.size / 1024).toFixed(1)} Ko)`, 'success');
  };

  reader.onerror = () => {
    log('Impossible de lire le fichier', 'error');
  };

  reader.readAsText(file, 'utf-8');
}

window.clearOpenApiFile = () => {
  window.openApiFileContent = null;
  window.openApiFileName    = null;

  // Réinitialiser l'input file
  const fileInput = query('#openApiFileInput');
  if (fileInput) fileInput.value = '';

  // Cacher l'info fichier
  const info = query('#openApiFileInfo');
  if (info) info.style.display = 'none';

  // Réactiver le champ URL
  const urlInput = query('#openApiUrl');
  if (urlInput) {
    urlInput.disabled    = false;
    urlInput.style.opacity = '1';
    urlInput.placeholder = 'URL ou chemin (auto-discover si vide)';
  }

  // Réactiver le bouton discover
  const discoverBtn = query('#discoverBtn');
  if (discoverBtn) {
    discoverBtn.disabled      = false;
    discoverBtn.style.opacity = '1';
  }

  log('Fichier retiré', 'info');
};

// ─── TRENDS & HISTORY FUNCTIONS ──────────────────────────────────────────────
window.loadTrendData = async () => {
  const url = query('#baseUrl').value.trim();
  const mode = query('#trendMode')?.value || 'standard';
  const metric = query('#trendMetric')?.value || 'success_rate';
  
  if (!url) {
    log('URL requise pour les tendances', 'warn');
    return;
  }
  
  try {
    // Load history data
    const histResp = await fetch(`/history?url=${encodeURIComponent(url)}&mode=${encodeURIComponent(mode)}`);
    const histData = await histResp.json();
    const history = histData.data || [];
    
    // Load trend data
    const trendResp = await fetch(`/history/trend?url=${encodeURIComponent(url)}&mode=${encodeURIComponent(mode)}&metric=${encodeURIComponent(metric)}&days=30`);
    const trendData = await trendResp.json();
    const trend = trendData.data || [];
    
    // Load stats
    const statsResp = await fetch(`/history/stats?url=${encodeURIComponent(url)}`);
    const statsData = await statsResp.json();
    
    // Render trend chart (simple canvas drawing)
    renderTrendChart(trend, metric);
    
    // Render stats
    renderTrendStats(statsData);
    
    // Render history table
    renderHistoryTable(history);
    
    log(`Tendances chargées (${history.length} runs)`, 'info');
  } catch (e) {
    log('Erreur chargement tendances: ' + e.message, 'error');
  }
};

window.saveAuthConfig = () => {
  const type = query('#authType')?.value || 'none';
  const config = { type };
  
  if (type === 'jwt') {
    config.token = query('#authJwtToken')?.value || '';
  } else if (type === 'api_key') {
    config.api_key = query('#authApiKey')?.value || '';
    config.header = query('#authApiKeyHeader')?.value || 'X-API-Key';
  } else if (type === 'basic') {
    config.username = query('#authBasicUser')?.value || '';
    config.password = query('#authBasicPass')?.value || '';
  } else if (type === 'session') {
    config.login_url = query('#authLoginUrl')?.value || '';
    config.username = query('#authSessionUser')?.value || '';
    config.password = query('#authSessionPass')?.value || '';
  }
  
  // Store in local storage (not fully secure but acceptable for demo)
  localStorage.setItem('auth_config', JSON.stringify(config));
  log('Configuration d\'auth sauvegardée (' + type + ')', 'success');
};

function updateAuthFields(type) {
  const container = query('#authFields');
  if (!container) return;
  
  container.innerHTML = '';
  
  const style = `
    width:100%; padding:7px 10px; margin-top:6px;
    background:var(--bg2); border:1px solid var(--border2);
    border-radius:6px; color:var(--text); font-family:var(--mono);
    font-size:11px; outline:none;
  `;
  
  if (type === 'jwt') {
    container.innerHTML = `
      <input id="authJwtToken" type="password" placeholder="Token JWT (Bearer ...)"
        style="${style}">
    `;
  } else if (type === 'api_key') {
    container.innerHTML = `
      <input id="authApiKey" type="password" placeholder="Valeur de la clé API"
        style="${style}">
      <input id="authApiKeyHeader" type="text" placeholder="Nom du header (ex: X-API-Key)"
        style="${style} margin-top:4px;">
    `;
  } else if (type === 'basic') {
    container.innerHTML = `
      <input id="authBasicUser" type="text" placeholder="Nom d'utilisateur"
        style="${style}">
      <input id="authBasicPass" type="password" placeholder="Mot de passe"
        style="${style} margin-top:4px;">
    `;
  } else if (type === 'session') {
    container.innerHTML = `
      <input id="authLoginUrl" type="text" placeholder="URL de login (ex: /auth/login)"
        style="${style}">
      <input id="authSessionUser" type="text" placeholder="Nom d'utilisateur"
        style="${style} margin-top:4px;">
      <input id="authSessionPass" type="password" placeholder="Mot de passe"
        style="${style} margin-top:4px;">
    `;
  }
  // type === 'none' → container reste vide
}

function renderTrendChart(trend, metric) {
  const canvas = query('#trendChart');
  if (!canvas || trend.length === 0) return;
  
  // Prepare data for Chart.js
  const dates = trend.map(d => {
    try {
      const date = new Date(d.run_at);
      return date.toLocaleDateString('fr-FR', {month: 'short', day: 'numeric'});
    } catch {
      return d.run_at || '–';
    }
  });
  
  const values = trend.map(d => d.value || 0);
  
  // Destroy existing chart if any
  if (window.trendChartInstance) {
    window.trendChartInstance.destroy();
  }
  
  // Determine title and unit based on metric
  const metricConfig = {
    'success_rate': {title: 'Taux de succès', unit: '%', color: '#22c55e'},
    'passed': {title: 'Tests réussis', unit: '', color: '#22c55e'},
    'failed': {title: 'Tests échoués', unit: '', color: '#ef4444'},
    'p95_ms': {title: 'P95 Latence', unit: 'ms', color: '#3b82f6'},
    'error_rate': {title: 'Taux d\'erreur', unit: '%', color: '#ef4444'},
    'vulnerabilities': {title: 'Vulnérabilités', unit: '', color: '#f97316'},
    'regressions': {title: 'Régressions', unit: '', color: '#f59e0b'},
  };
  
  const config = metricConfig[metric] || {title: metric, unit: '', color: '#3b82f6'};
  
  // Create Chart.js instance
  const ctx = canvas.getContext('2d');
  window.trendChartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels: dates,
      datasets: [{
        label: `${config.title} (${config.unit})`.trim(),
        data: values,
        borderColor: config.color,
        backgroundColor: config.color + '15',
        borderWidth: 2,
        tension: 0.4,
        fill: true,
        pointRadius: 4,
        pointBackgroundColor: config.color,
        pointBorderColor: '#fff',
        pointBorderWidth: 1,
        pointHoverRadius: 6,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: {
          display: true,
          position: 'top',
          labels: {
            color: 'var(--text-bright)',
            font: {size: 12, family: 'var(--mono)'},
            usePointStyle: true,
            padding: 12,
          }
        },
        tooltip: {
          backgroundColor: 'rgba(0,0,0,0.8)',
          titleColor: 'var(--text-bright)',
          bodyColor: 'var(--text)',
          borderColor: config.color,
          borderWidth: 1,
          padding: 8,
          titleFont: {size: 12, weight: 'bold'},
          bodyFont: {size: 11},
          callbacks: {
            afterLabel: function(context) {
              return `${config.unit}`;
            }
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: {
            color: 'rgba(255,255,255,0.05)',
            drawBorder: false,
          },
          ticks: {
            color: 'var(--text-muted)',
            font: {size: 10},
            callback: function(value) {
              return value + (config.unit ? ' ' + config.unit : '');
            }
          }
        },
        x: {
          grid: {
            display: false,
            drawBorder: false,
          },
          ticks: {
            color: 'var(--text-muted)',
            font: {size: 10},
          }
        }
      }
    }
  });
}

function renderTrendStats(stats) {
  const container = query('#trendStats');
  if (!container) return;
  
  const items = [];
  if (stats.total_runs) items.push({label: 'Total runs', value: stats.total_runs});
  if (stats.avg_score !== undefined) items.push({label: 'Score moy', value: stats.avg_score?.toFixed(0) || '–'});
  if (stats.best_score !== undefined) items.push({label: 'Meilleur score', value: stats.best_score?.toFixed(0) || '–'});
  
  container.innerHTML = items.map(item => `
    <div style="background:rgba(59,130,246,0.1);border:1px solid var(--border);border-radius:6px;padding:8px;text-align:center">
      <div style="font-size:10px;color:var(--text-muted)">${item.label}</div>
      <div style="font-size:16px;font-weight:600;color:var(--text-bright);margin-top:4px">${item.value}</div>
    </div>
  `).join('');
}

function renderHistoryTable(history) {
  const tbody = query('#historyTbody');
  if (!tbody) return;
  
  if (history.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" style="padding:12px;text-align:center;color:var(--text-muted)">Aucunes données</td></tr>';
    return;
  }
  
  tbody.innerHTML = history.slice(0, 20).map(run => {
    const date = run.run_at ? new Date(run.run_at).toLocaleString('fr-FR') : '–';
    const passed = run.passed || 0;
    const failed = run.failed || 0;
    const rate = run.success_rate || 0;
    const duration = (run.duration_s || 0).toFixed(1);
    
    return `<tr style="border-bottom:1px solid rgba(255,255,255,0.05)">
      <td style="padding:8px">${date}</td>
      <td style="text-align:right;padding:8px;color:#22c55e">${passed}</td>
      <td style="text-align:right;padding:8px;color:#ef4444">${failed}</td>
      <td style="text-align:right;padding:8px;color:#3b82f6">${rate.toFixed(1)}%</td>
      <td style="text-align:right;padding:8px">${duration}s</td>
    </tr>`;
  }).join('');
}

// ─── AUTHENTICATION BANNER ───────────────────────────────────────────────────
window.showAuthBanner = function(type, message) {
  const existing = document.getElementById('authBanner');
  if (existing) existing.remove();

  const colors = {
    success: { bg: 'rgba(5,150,105,0.12)', border: '#059669', text: '#059669' },
    warn:    { bg: 'rgba(217,119,6,0.12)',  border: '#d97706', text: '#d97706' }
  };
  const c = colors[type] || colors.warn;

  const banner = document.createElement('div');
  banner.id = 'authBanner';
  banner.style.cssText = [
    `background:${c.bg}`, `border:1px solid ${c.border}`,
    'border-radius:8px', 'padding:8px 12px', 'margin-bottom:12px',
    `color:${c.text}`, 'font:600 10px var(--mono)',
    'letter-spacing:.05em', 'display:flex', 'align-items:center', 'gap:8px'
  ].join(';');
  banner.innerHTML = `<span>${type === 'success' ? '🔑' : '⚠'}</span><span>${message}</span>`;

  const statsRow = document.getElementById('statsRow');
  if (statsRow && statsRow.parentNode) {
    statsRow.parentNode.insertBefore(banner, statsRow);
  }
};

// ─── INITIALIZATION ──────────────────────────────────────────────────────────
function initializeApp() {
  console.log('🚀 QATool initializing...');
  
  // Initialize mode handlers (sidebar interaction)
  initModeHandlers();
  
  // Set initial mode
  switchMode('standard');
  
  // Close sidebar on interaction (mobile only)
  const execBtn = query('#runStandardBtn');
  if (execBtn) {
    execBtn.addEventListener('click', closeSidebarOnItem);
  }
  
  // Authentication type change listener
  const authTypeSelect = query('#authType');
  if (authTypeSelect) {
    authTypeSelect.addEventListener('change', function() {
      updateAuthFields(this.value);
    });
  }
  
  // Restore auth config from localStorage
  const saved = localStorage.getItem('auth_config');
  if (saved) {
    try {
      const cfg = JSON.parse(saved);
      const sel = query('#authType');
      if (sel && cfg.type) {
        sel.value = cfg.type;
        updateAuthFields(cfg.type);
        
        // Restore field values
        if (cfg.type === 'jwt' && cfg.token) {
          const tokInput = query('#authJwtToken');
          if (tokInput) tokInput.value = cfg.token;
        } else if (cfg.type === 'api_key') {
          if (cfg.api_key) query('#authApiKey').value = cfg.api_key;
          if (cfg.header) query('#authApiKeyHeader').value = cfg.header;
        } else if (cfg.type === 'basic') {
          if (cfg.username) query('#authBasicUser').value = cfg.username;
          if (cfg.password) query('#authBasicPass').value = cfg.password;
        } else if (cfg.type === 'session') {
          if (cfg.login_url) query('#authLoginUrl').value = cfg.login_url;
          if (cfg.username) query('#authSessionUser').value = cfg.username;
          if (cfg.password) query('#authSessionPass').value = cfg.password;
        }
      }
    } catch(e) {
      console.error('Erreur parsing auth config:', e);
    }
  }
  
  // ──── RESTORE & PERSIST GEMINI API KEY ────────────────────────────────
  // Restore Gemini API key from localStorage
  const savedApiKey = localStorage.getItem('gemini_api_key');
  const apiKeyInput = query('#apiKey');
  if (savedApiKey && apiKeyInput) {
    apiKeyInput.value = savedApiKey;
  }
  
  // Save Gemini API key to localStorage whenever it changes
  if (apiKeyInput) {
    apiKeyInput.addEventListener('input', (e) => {
      localStorage.setItem('gemini_api_key', e.target.value || '');
    });
    
    // Also save on blur (just to be sure)
    apiKeyInput.addEventListener('blur', (e) => {
      if (e.target.value) {
        localStorage.setItem('gemini_api_key', e.target.value);
      }
    });
  }
  
  // Welcome log
  clearLogs();
  log('QATool prêt', 'info');
  log('Entrez URL & clé API pour commencer', 'info');
}

// Auto-close sidebar when clicking on interactive elements on mobile
document.addEventListener('click', (e) => {
  const sidebar = query('.sidebar');
  const toggle = query('.sidebar-toggle');
  
  // If sidebar is open and click is not on sidebar or toggle, close it
  if (sidebar && sidebar.classList.contains('open') && window.innerWidth <= 767) {
    if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
      sidebar.classList.remove('open');
    }
  }
});

// ─── ÉTAPE 4: Fonctions pour recharger la carte baseline après Sentinel ───────
async function reloadBaselineCard() {
  const url = query('#baseUrl')?.value || '';
  if (!url) return;

  try {
    const res = await fetch(`/baseline/info?url=${encodeURIComponent(url)}`);
    const info = await res.json();
    updateBaselineInfo(info);
  } catch (e) {
    console.warn('Impossible de recharger la baseline:', e);
  }
}

function updateBaselineInfo(info) {
  const card = query('#baselineInfo');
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
      <div class="baseline-meta">${info.steps_count ?? '?'} étapes · "${info.plan_title || 'Plan de surveillance'}"</div>`;
  }
}

// Exposer globalement pour que le SSE handler puisse y accéder
window.reloadBaselineCard = reloadBaselineCard;
window.updateBaselineInfo = updateBaselineInfo;

function renderSentinelRecommendations(recs) {
  // Affiche le panel des recommandations post-surveillance.
  // Format attendu:
  // {
  //   "summary": "...",
  //   "overall_health": "HEALTHY|DEGRADED|CRITICAL",
  //   "recommendations": [{...}],
  //   "monitoring_tip": "..."
  // }
  const panel = document.getElementById('sentinelRecsPanel');
  if (!panel) return;
  
  // Définir la couleur globale selon overall_health
  const healthClass = {
    'HEALTHY': 'health-ok',
    'DEGRADED': 'health-warn',
    'CRITICAL': 'health-fail'
  }[recs.overall_health || 'DEGRADED'] || 'health-warn';
  
  let html = `
    <div class="recs-header ${healthClass}">
      <div class="recs-title">📊 Analyse Post-Surveillance</div>
      <div class="recs-summary">${recs.summary || ''}</div>
    </div>
    <div class="recs-content">`;
  
  // Afficher les recommandations par severity
  const recommendations = recs.recommendations || [];
  
  if (recommendations.length === 0) {
    html += `<div class="rec-item rec-success">✅ Aucune action requise — API stable</div>`;
  } else {
    for (const rec of recommendations) {
      const severityClass = {
        'CRITICAL': 'rec-critical',
        'WARNING': 'rec-warning',
        'INFO': 'rec-info'
      }[rec.severity || 'INFO'] || 'rec-info';
      
      const icon = {
        'CRITICAL': '🔴',
        'WARNING': '⚠️',
        'INFO': 'ℹ️'
      }[rec.severity || 'INFO'] || 'ℹ️';
      
      html += `
        <div class="rec-item ${severityClass}">
          <div class="rec-header">
            <span class="rec-icon">${icon}</span>
            <span class="rec-endpoint">${rec.endpoint || 'unknown'}</span>
            <span class="rec-type">${rec.regression_type || ''}</span>
          </div>
          <div class="rec-problem"><strong>Problème:</strong> ${rec.problem || ''}</div>
          <div class="rec-action"><strong>Action:</strong> ${rec.action || ''}</div>`;
      
      if (rec.example) {
        html += `<div class="rec-example"><strong>Exemple:</strong> <code>${escapeHtml(rec.example)}</code></div>`;
      }
      
      html += `</div>`;
    }
  }
  
  // Conseil de surveillance
  if (recs.monitoring_tip) {
    html += `<div class="rec-tip"><strong>💡 Conseil:</strong> ${recs.monitoring_tip}</div>`;
  }
  
  html += '</div>';
  
  panel.innerHTML = html;
  panel.style.display = 'block';
  
  // Smooth scroll vers le panel
  panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

window.renderSentinelRecommendations = renderSentinelRecommendations;

document.addEventListener('DOMContentLoaded', initializeApp);


