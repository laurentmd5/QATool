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

// ─── INITIALIZATION ──────────────────────────────────────────────────────────
function initializeApp() {
  console.log('🚀 QATool initializing...');
  
  // Initialize mode handlers (sidebar interaction)
  initModeHandlers();
  
  // Set initial mode
  switchMode('standard');
  
  // Welcome log
  clearLogs();
  log('QATool prêt', 'info');
  log('Entrez URL & clé API pour commencer', 'info');
}

document.addEventListener('DOMContentLoaded', initializeApp);


