/* ─────────────────────────────────────────────────────────────────────────── */
/* Mode & Tab Switching Handlers                                               */
/* ─────────────────────────────────────────────────────────────────────────── */

import { query, queryAll, addClass, removeClass } from '../utils/helpers.js';
import { setCurrentMode, setCurrentTab } from '../modules/state.js';
import { updateModeTab, switchResultTab, showResultTab } from '../modules/ui.js';
import { SELECTORS } from '../utils/config.js';

export function initModeHandlers() {
  query(SELECTORS.tabStandard).addEventListener('click', () => switchMode('standard'));
  query(SELECTORS.tabSecurity).addEventListener('click', () => switchMode('security'));
  query(SELECTORS.tabSentinel).addEventListener('click', () => switchMode('sentinel'));
  const tabOpenAPI = query('#tab-openapi');
  if (tabOpenAPI) tabOpenAPI.addEventListener('click', () => switchMode('openapi'));
}

export function switchMode(mode) {
  setCurrentMode(mode);
  updateModeTab(mode);
  
  // Show/hide result tabs based on mode
  if (mode === 'standard') {
    showResultTab('overview', true);
    showResultTab('steps', true);
    showResultTab('regressions', false);
    showResultTab('vulns', false);
    showResultTab('logs', true);
    setCurrentTab('overview');
    switchResultTab('overview');
  } 
  else if (mode === 'security') {
    showResultTab('overview', true);
    showResultTab('steps', false);
    showResultTab('regressions', false);
    showResultTab('vulns', true);
    showResultTab('logs', true);
    setCurrentTab('overview');
    switchResultTab('overview');
  } 
  else if (mode === 'sentinel') {
    showResultTab('overview', true);
    showResultTab('steps', false);
    showResultTab('regressions', true);
    showResultTab('vulns', false);
    showResultTab('logs', true);
    setCurrentTab('overview');
    switchResultTab('overview');
  }
  else if (mode === 'openapi') {
    showResultTab('overview', true);
    showResultTab('steps', true);
    showResultTab('regressions', false);
    showResultTab('vulns', false);
    showResultTab('logs', true);
    setCurrentTab('overview');
    switchResultTab('overview');
  }
}

export function initResultTabHandlers() {
  const tabs = ['overview', 'steps', 'regressions', 'vulns', 'logs'];
  
  tabs.forEach(tab => {
    const el = query('#rtab-' + tab);
    if (el) {
      el.addEventListener('click', () => {
        setCurrentTab(tab);
        switchResultTab(tab);
      });
    }
  });
}

export function initAllHandlers() {
  initModeHandlers();
  initResultTabHandlers();
}
