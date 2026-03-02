/* ─────────────────────────────────────────────────────────────────────────── */
/* Application Entry Point & Initialization                                    */
/* ─────────────────────────────────────────────────────────────────────────── */

import { initModeHandlers, switchMode } from './handlers/modes.js';
import { runStandard, runSecurity, runSentinel } from './handlers/executor.js';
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
  const mode = query('#trendMode')?.value || 'TESTS';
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
  
  const ctx = canvas.getContext('2d');
  const width = canvas.clientWidth || 600;
  const height = canvas.clientHeight || 300;
  
  canvas.width = width;
  canvas.height = height;
  
  // Simple line chart
  const padding = 40;
  const xStart = padding;
  const yStart = height - padding;
  const chartWidth = width - 2 * padding;
  const chartHeight = height - 2 * padding;
  
  // Get values
  const values = trend.map(d => d.value || 0);
  const maxVal = Math.max(...values, 1);
  
  ctx.strokeStyle = '#3b82f6';
  ctx.lineWidth = 2;
  ctx.beginPath();
  
  trend.forEach((point, i) => {
    const x = xStart + (i / Math.max(trend.length - 1, 1)) * chartWidth;
    const y = yStart - (point.value / maxVal) * chartHeight;
    
    if (i === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });
  
  ctx.stroke();
  
  // Draw axes
  ctx.strokeStyle = '#666';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(xStart, yStart);
  ctx.lineTo(width - padding, yStart);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(xStart, yStart);
  ctx.lineTo(xStart, padding);
  ctx.stroke();
  
  // Labels
  ctx.fillStyle = '#999';
  ctx.font = '10px monospace';
  ctx.textAlign = 'center';
  ctx.fillText('Temps →', width - 15, height - 8);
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


