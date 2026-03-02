/* ─────────────────────────────────────────────────────────────────────────── */
/* Configuration Constants                                                     */
/* ─────────────────────────────────────────────────────────────────────────── */

export const CONFIG = {
  MODES: {
    STANDARD: 'standard',
    SECURITY: 'security',
    SENTINEL: 'sentinel',
  },
  
  TABS: {
    OVERVIEW: 'overview',
    STEPS: 'steps',
    LOGS: 'logs',
    REGRESSIONS: 'regressions',
    VULNS: 'vulns',
  },
  
  STATUS: {
    IDLE: 'idle',
    RUNNING: 'running',
    DONE_OK: 'done-ok',
    DONE_FAIL: 'done-fail',
    DONE_WARN: 'done-warn',
  },
  
  RESULT_STATUS: {
    PASS: 'PASS',
    FAIL: 'FAIL',
    ERROR: 'ERROR',
    VULN: 'VULN',
    SKIP: 'SKIP',
  },
  
  HEALTH: {
    HEALTHY: 'HEALTHY',
    DEGRADED: 'DEGRADED',
    CRITICAL: 'CRITICAL',
  },
  
  LOG_LEVELS: {
    INFO: 'info',
    SUCCESS: 'success',
    ERROR: 'error',
    WARN: 'warn',
    AI: 'ai',
    VULN: 'vuln',
  },
  
  SEVERITY: {
    CRITICAL: 'CRITICAL',
    HIGH: 'HIGH',
    MEDIUM: 'MEDIUM',
    LOW: 'LOW',
    INFO: 'INFO',
    WARNING: 'WARNING',
  },
};

export const SELECTORS = {
  // Topbar
  globalStatus: '#globalStatus',
  
  // Sidebar
  baseUrl: '#baseUrl',
  apiKey: '#apiKey',
  
  // Modes
  tabStandard: '#tab-standard',
  tabSecurity: '#tab-security',
  tabSentinel: '#tab-sentinel',
  modeStandard: '#mode-standard',
  modeSecurity: '#mode-security',
  modeSentinel: '#mode-sentinel',
  
  // Standard
  scenarioInput: '#scenarioInput',
  runStandardBtn: '#runStandardBtn',
  
  // Security
  secAppDesc: '#secAppDesc',
  runSecurityBtn: '#runSecurityBtn',
  
  // Sentinel
  sentinelScenario: '#sentinelScenario',
  baselineInfo: '#baselineInfo',
  runSentinelBtn: '#runSentinelBtn',
  
  // Result tabs
  rtabOverview: '#rtab-overview',
  rtabSteps: '#rtab-steps',
  rtabRegressions: '#rtab-regressions',
  rtabVulns: '#rtab-vulns',
  rtabLogs: '#rtab-logs',
  
  // Panels
  panelOverview: '#panel-overview',
  panelSteps: '#panel-steps',
  panelRegressions: '#panel-regressions',
  panelVulns: '#panel-vulns',
  panelLogs: '#panel-logs',
  
  // Content
  statsRow: '#statsRow',
  progressSection: '#progressSection',
  progressTitle: '#progressTitle',
  progressPct: '#progressPct',
  progressFill: '#progressFill',
  aiAnalysis: '#aiAnalysis',
  aiAnalysisText: '#aiAnalysisText',
  emptyState: '#emptyState',
  
  // Tables
  stepsBody: '#stepsBody',
  vulnsBody: '#vulnsBody',
  
  // Badges
  badgeSteps: '#badge-steps',
  badgeRegressions: '#badge-regressions',
  badgeVulns: '#badge-vulns',
  
  // Logs
  logStream: '#logStream',
  
  // Regressions
  regressionsContent: '#regressionsContent',
};
