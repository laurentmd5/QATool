/* ─────────────────────────────────────────────────────────────────────────── */
/* Logging System                                                              */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query } from '../utils/helpers.js';
import { CONFIG } from '../utils/config.js';

export function log(msg, level = CONFIG.LOG_LEVELS.INFO) {
  const stream = query('#logStream');
  if (!stream) return;
  
  const ts = new Date().toLocaleTimeString('fr-FR');
  const icons = {
    [CONFIG.LOG_LEVELS.INFO]: '·',
    [CONFIG.LOG_LEVELS.SUCCESS]: '✓',
    [CONFIG.LOG_LEVELS.ERROR]: '✗',
    [CONFIG.LOG_LEVELS.WARN]: '!',
    [CONFIG.LOG_LEVELS.AI]: '◈',
    [CONFIG.LOG_LEVELS.VULN]: '⚠',
  };
  
  const line = document.createElement('div');
  line.className = 'log-line ' + level;
  line.innerHTML = `<span class="ts">${ts}</span>${icons[level] || '·'} ${msg.replace(/</g, '&lt;').replace(/>/g, '&gt;')}`;
  stream.appendChild(line);
  stream.scrollTop = stream.scrollHeight;
}

export function clearLogs() {
  const stream = query('#logStream');
  if (stream) stream.innerHTML = '';
}
