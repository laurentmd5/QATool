/* ─────────────────────────────────────────────────────────────────────────── */
/* Global State Management                                                     */
/* ─────────────────────────────────────────────────────────────────────────── */

const state = {
  currentMode: 'standard',
  currentTab: 'overview',
  eventSource: null,
  allResults: [],
  allRegressions: [],
  allVulns: [],
};

export function getState() {
  return state;
}

export function setState(updates) {
  Object.assign(state, updates);
}

export function setCurrentMode(mode) {
  state.currentMode = mode;
}

export function getCurrentMode() {
  return state.currentMode;
}

export function setCurrentTab(tab) {
  state.currentTab = tab;
}

export function getCurrentTab() {
  return state.currentTab;
}

export function setEventSource(es) {
  if (state.eventSource) {
    state.eventSource.close();
  }
  state.eventSource = es;
}

export function getEventSource() {
  return state.eventSource;
}

export function closeEventSource() {
  if (state.eventSource) {
    state.eventSource.close();
    state.eventSource = null;
  }
}

export function addResult(result) {
  state.allResults.push(result);
}

export function setResults(results) {
  state.allResults = results;
}

export function getResults() {
  return state.allResults;
}

export function addRegression(regression) {
  state.allRegressions.push(regression);
}

export function setRegressions(regressions) {
  state.allRegressions = regressions;
}

export function getRegressions() {
  return state.allRegressions;
}

export function addVuln(vuln) {
  state.allVulns.push(vuln);
}

export function setVulns(vulns) {
  state.allVulns = vulns;
}

export function getVulns() {
  return state.allVulns;
}

export function clearAllData() {
  state.allResults = [];
  state.allRegressions = [];
  state.allVulns = [];
}
