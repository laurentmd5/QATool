/* ─────────────────────────────────────────────────────────────────────────── */
/* Application Entry Point & Initialization                                    */
/* ─────────────────────────────────────────────────────────────────────────── */

import { initModeHandlers, switchMode } from './handlers/modes.js';
import { runStandard, runSecurity, runSentinel, discoverOpenAPI, runOpenAPI } from './handlers/executor.js';
import { log, clearLogs } from './modules/logger.js';
import { switchResultTab } from './modules/ui.js';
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

window.resetBaseline = async () => {
  const url = query('#baseUrl').value.trim();
  if (!url) return;
  if (!confirm('Supprimer la baseline ? La prochaine exécution créera une nouvelle référence.')) return;
  await fetch(`/baseline/delete?url=${encodeURIComponent(url)}`, {method:'POST'});
  log('Baseline supprimée', 'warn');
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
  const authType = query('#authType')?.value || 'none';
  const config = { type: authType };
  
  // Store in local storage (not fully secure but acceptable for demo)
  localStorage.setItem('auth_config', JSON.stringify(config));
  log('Configuration d\'auth sauvegardée', 'info');
};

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

document.addEventListener('DOMContentLoaded', initializeApp);


