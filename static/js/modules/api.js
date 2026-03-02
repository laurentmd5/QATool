/* ─────────────────────────────────────────────────────────────────────────── */
/* API & SSE Communication                                                     */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query } from '../utils/helpers.js';
import { CONFIG } from '../utils/config.js';
import { 
  addResult, addRegression, addVuln, setEventSource, closeEventSource 
} from './state.js';
import { log } from './logger.js';
import { setProgress, disableButtons, clearResults } from './ui.js';
import { 
  renderStandardSteps, renderSecurityVulnerabilities, renderRegressions, displayAIAnalysis 
} from './results.js';

export async function stream(endpoint, mode) {
  const baseUrl = query('#baseUrl').value.trim();
  const apiKey = query('#apiKey').value.trim();
  
  if (!baseUrl || !apiKey) {
    log('URL de base et clé API requises', CONFIG.LOG_LEVELS.ERROR);
    return;
  }
  
  clearResults();
  disableButtons(true);
  
  try {
    const es = new EventSource(
      `${baseUrl}${endpoint}?api_key=${encodeURIComponent(apiKey)}`
    );
    
    setEventSource(es);
    
    es.onmessage = (ev) => {
      const data = JSON.parse(ev.data);
      
      if (data.status === 'progress') {
        setProgress(data.progress, mode);
        if (data.message) log(data.message, CONFIG.LOG_LEVELS.AI);
      }
      
      if (data.status === 'result') {
        processResult(data, mode);
      }
      
      if (data.status === 'complete') {
        log('Exécution terminée', CONFIG.LOG_LEVELS.SUCCESS);
        closeEventSource();
        disableButtons(false);
      }
      
      if (data.status === 'error') {
        log('Erreur: ' + (data.error || 'Inconnue'), CONFIG.LOG_LEVELS.ERROR);
        closeEventSource();
        disableButtons(false);
      }
    };
    
    es.onerror = () => {
      log('Connexion SSE perdue', CONFIG.LOG_LEVELS.WARN);
      closeEventSource();
      disableButtons(false);
    };
    
  } catch (err) {
    log('Erreur réseau: ' + err.message, CONFIG.LOG_LEVELS.ERROR);
    disableButtons(false);
  }
}

function processResult(data, mode) {
  if (mode === 'standard') {
    if (data.stats) renderStandardSteps(data.stats);
    if (data.ai_analysis) displayAIAnalysis(data.ai_analysis);
    addResult(data);
  } 
  else if (mode === 'security') {
    if (data.stats) renderSecurityVulnerabilities(data.stats);
    if (data.ai_analysis) displayAIAnalysis(data.ai_analysis);
    addResult(data);
  } 
  else if (mode === 'sentinel') {
    if (data.regressions) {
      renderRegressions(data.regressions.detected);
      data.regressions.detected.forEach(r => addRegression(r));
    }
    if (data.ai_analysis) displayAIAnalysis(data.ai_analysis);
    addResult(data);
  }
}

