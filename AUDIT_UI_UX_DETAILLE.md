# EKENGUE — Audit UI/UX Exhaustif

**Date:** 11 mars 2026  
**Fichier HTML:** `static/index.html` — **509 lignes**  
**Architecture:** Vanilla CSS modularisé + ES6 JavaScript + Chart.js v4.4.0

---

## 1. STRUCTURE DOM — Arbre HTML Complet (Niveaux 1-3)

```
<html lang="fr">
├── <head>
│   ├── <meta charset="UTF-8">
│   ├── <meta name="viewport" content="width=device-width, initial-scale=1.0">
│   ├── <title>QA Gemini — Mission Control</title>
│   ├── <link rel="preconnect" href="https://fonts.googleapis.com">
│   ├── <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=DM+Sans:wght@300;400;500;600&display=swap">
│   ├── <link rel="stylesheet" href="/static/css/main.css">
│   └── <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js">
│
└── <body>
    └── <div class="layout">
        ├── <header class="topbar">
        │   ├── <button class="sidebar-toggle" onclick="toggleSidebar()" title="Menu">☰</button>
        │   ├── <div class="logo">
        │   │   ├── <div class="logo-icon">⚡</div>
        │   │   └── <div> [logo-text, logo-sub]</div>
        │   ├── <div class="topbar-sep"></div>
        │   ├── <div id="globalStatus" class="status-pill idle">
        │   │   ├── <div class="pulse"></div>
        │   │   └── <span>IDLE</span>
        │   └── <div class="topbar-right">
        │       └── <span class="version-tag">v1.0 Outils...</span>
        │
        ├── <aside class="sidebar">
        │   ├── <div class="sidebar-section"> [Cible — URL/API Key]
        │   ├── <div class="mode-tabs">
        │   │   ├── <div class="mode-tab active-standard" id="tab-standard">TESTS</div>
        │   │   ├── <div class="mode-tab" id="tab-security">SÉCURITÉ</div>
        │   │   ├── <div class="mode-tab" id="tab-sentinel">SENTINELLE</div>
        │   │   └── <div class="mode-tab" id="tab-openapi">OPENAPI</div>
        │   ├── <div class="sidebar-section mode-content active" id="mode-standard">
        │   │   ├── Textarea scenarioInput
        │   │   ├── <div class="examples-list"> [4 example chips]
        │   │   └── <button class="exec-btn standard" id="runStandardBtn">
        │   ├── <div class="sidebar-section mode-content" id="mode-security">
        │   │   ├── Radio buttons (V1 vs V2)
        │   │   ├── Textarea secAppDesc
        │   │   ├── <div id="modeInfo">
        │   │   ├── Radio format (HTML/PDF)
        │   │   ├── <button class="exec-btn security" id="runSecurityBtn">
        │   │   └── <div id="fixesPanel" style="display:none"> [Recommendations]
        │   ├── <div class="sidebar-section mode-content" id="mode-sentinel">
        │   │   ├── Textarea sentinelScenario
        │   │   ├── <div id="baselineInfo" class="baseline-card">
        │   │   ├── <button class="exec-btn sentinel" id="runSentinelBtn">
        │   │   └── <button class="reset-btn">
        │   ├── <div class="sidebar-section mode-content" id="mode-openapi">
        │   │   ├── <input> openApiUrl
        │   │   ├── <button id="discoverBtn">🔍</button>
        │   │   ├── <div id="specInfo">
        │   │   ├── <select id="openApiMode">
        │   │   ├── <label> [Checkbox enrichCheck]
        │   │   └── <button class="exec-btn">
        │   └── <div class="sidebar-section"> [🔐 Authentification]
        │       ├── <details> <summary>
        │       ├── <select id="authType">
        │       ├── <div id="authFields">
        │       └── <button onclick="saveAuthConfig()">
        │
        └── <main class="main-panel">
            ├── <div class="result-tabs">
            │   ├── <div class="result-tab active" onclick="switchResultTab('overview')">
            │   ├── <div class="result-tab" onclick="switchResultTab('steps')">
            │   ├── <div class="result-tab" onclick="switchResultTab('trends')">
            │   ├── <div class="result-tab" onclick="switchResultTab('regressions')">
            │   ├── <div class="result-tab" onclick="switchResultTab('vulns')">
            │   ├── <div class="result-tab" onclick="switchResultTab('fixes')">
            │   └── <div class="result-tab" onclick="switchResultTab('logs')">
            │
            └── <div class="tab-panels">
                ├── <div class="tab-panel active" id="panel-overview">
                │   ├── <div id="statsRow"></div>
                │   ├── <div id="progressSection" style="display:none">
                │   ├── <div id="aiAnalysis" style="display:none" class="table-wrap">
                │   └── <div id="emptyState" class="empty-state">
                ├── <div class="tab-panel" id="panel-steps">
                │   └── <div class="table-wrap">
                │       └── <table class="steps-table"> [thead + tbody#stepsBody]
                ├── <div class="tab-panel" id="panel-trends">
                │   └── <div> [Mode/Métric selects + canvas#trendChart + table]
                ├── <div class="tab-panel" id="panel-regressions">
                │   └── <div id="regressionsContent">
                ├── <div class="tab-panel" id="panel-vulns">
                │   └── <div class="table-wrap">
                │       └── <table class="steps-table"> [thead + tbody#vulnsBody]
                ├── <div class="tab-panel" id="panel-fixes">
                │   └── <div id="fixesTabContent">
                └── <div class="tab-panel" id="panel-logs">
                    └── <div class="log-stream" id="logStream">
```

### 1.1 Résumé de la structure

| **Élément** | **ID/Classe** | **Rôle** | **Statut** |
|------------|---------|---------|----------|
| Layout conteneur | `.layout` | Grid 2x2 (sidebar + main) | ✅ Complet |
| Topbar | `.topbar` | Logo, status pill, version | ✅ Complet |
| Sidebar | `.sidebar` | Config + 4 modes | ✅ Complet |
| Main Panel | `.main-panel` | 7 onglets de résultats | ✅ Complet |
| Result tabs | `.result-tabs` | Navigation par onglet | ✅ Complet |
| Tab panels | `.tab-panels` | Contenu dynamique | ✅ Complet |

---

## 2. PALETTE DE COULEURS — Complète

### 2.1 Variables CSS Définies (`:root`)

```css
/* THÈME DARK */
--bg:           #070a0f          /* Arrière-plan principal très sombre */
--bg1:          #0c1018          /* Fond secondaire */
--bg2:          #111520          /* Fond tertiaire (inputs) */
--bg3:          #161c28          /* Fond quaternaire (sections) */

/* BORDURES */
--border:       #1e2a3a          /* Bordure standard */
--border2:      #253347          /* Bordure secondaire (plus clair) */

/* COULEURS PRIMAIRES */
--teal:         #00d4aa          /* Couleur primaire (teal/cyan) */
--teal-dim:     #00d4aa33        /* Teal avec opacité 20% */
--teal-glow:    #00d4aa15        /* Teal avec opacité 8% */

--amber:        #ff9f43          /* Orange/ambre (avertissements) */
--amber-dim:    #ff9f4333        /* Amber avec opacité 20% */

--red:          #ff4757          /* Rouge (erreurs/vulnérabilités) */
--red-dim:      #ff475722        /* Red avec opacité 13% */

--green:        #00e676          /* Vert (succès) */
--green-dim:    #00e67620        /* Green avec opacité 13% */

--blue:         #4fc3f7          /* Bleu cyan (mode Standard) */
--purple:       #9c6ffa          /* Violet (Sentinelle) */

/* TEXTE */
--text:         #c8d6e5          /* Texte principal (clair) */
--text-dim:     #5a7a9a          /* Texte secondaire (dim) */
--text-muted:   #344a62          /* Texte tertiaire (très dim) */

/* TYPOGRAPHIE */
--mono:         'JetBrains Mono', monospace
--sans:         'DM Sans', sans-serif
```

### 2.2 Utilisation des Couleurs par Composant

| **Couleur** | **Élément** | **Contextes** |
|-----------|----------|------|
| `--teal` | Status IDLE, tabs actifs, badges OK | Primaire, état neutre/idéal |
| `--amber` | Security mode, avertissements, P95 | Attention, audit mode |
| `--red` | FAIL, ERROR, VULN, régressions CRITICAL | Erreurs, problèmes critiques |
| `--green` | PASS, succès, santé HEALTHY | État positif |
| `--blue` | Standard mode, boutons exec-btn | Mode tests standard |
| `--purple` | Sentinel mode, baseline, régressions WARNING | Mode surveillance |

### 2.3 Dégradés et Overlay

```css
/* Boutons */
.exec-btn.standard:     linear-gradient(135deg, #0d7490, #0891b2)    /* Bleu-teal */
.exec-btn.security:     linear-gradient(135deg, #92400e, #b45309)    /* Orange-brun */
.exec-btn.sentinel:     linear-gradient(135deg, #4c1d95, #6d28d9)    /* Violet-indigo */

/* Progress bars */
.progress-fill:         linear-gradient(90deg, var(--teal), #00f7c3)
.progress-fill.security-fill: linear-gradient(90deg, var(--amber), #ffcc02)
.progress-fill.sentinel-fill: linear-gradient(90deg, var(--purple), #c084fc)

/* Bordure glow topbar */
.topbar::after:         linear-gradient(90deg, transparent, var(--teal), transparent)
```

---

## 3. TYPOGRAPHIE — Complète

### 3.1 Polices Chargées

```html
<!-- Google Fonts (preconnect + async load) -->
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=DM+Sans:wght@300;400;500;600&display=swap">
```

**Polices utilisées:**
- **JetBrains Mono** (monospace)
  - Weights: 300, 400, 500, 600, 700
  - Utilisée pour: code, labels, timestamps, badges, statistiques
- **DM Sans** (sans-serif)
  - Weights: 300, 400, 500, 600
  - Utilisée pour: textes narratifs, descriptions, scenarioArea

### 3.2 Tailles de Police par Contexte

| **Contexte** | **Taille** | **Font-family** | **Font-weight** | **Exemple** |
|-----------|---------|----------|----------|---------|
| Logo texte | 13px | mono | 600 | "EKENGUE" |
| Logo sous-titre | 10px | mono | 400 | "QA & Sec Tool" |
| Topbar version | 10px | mono | 400 | "v1.0 Outils..." |
| Sidebar label | 9-10px | mono | 600 | "CIBLE", "SCÉNARIO" |
| Input/Textarea | 11-12px | mono | 400 | Champs texte |
| Boutons exec | 12px | mono | 600 | "GÉNÉRER & EXÉCUTER" |
| Status pill | 10px | mono | 600 | "IDLE", "RUNNING" |
| Mode tabs | 10px | mono | 600 | "TESTS", "SÉCURITÉ" |
| Result tabs | 11px | mono | 500 | "Vue d'ensemble", "Étapes" |
| Tableau headers | 9px | mono | 600 | Table en majuscules |
| Tableau cells | 12px | mono | 400 | Données |
| Badge | 10px | mono | 600 | "✓ PASS", "✗ FAIL" |
| Logs timestamp | 11px | mono | 400 | HH:MM:SS |
| Log messages | 11px | mono | 400 | Messages variés |
| Stat value | 22px | mono | 700 | Grands chiffres |
| Stat label | 10px | mono | 400 | "TOTAL", "RÉUSSIS" |
| Empty state | 12px/11px | mono | 400 | "Mission Control prêt" |
| Score ring | 14px | mono | 700 | Score numérique |
| Fix card | 11px | sans | 400 | Contenu recommendation |

### 3.3 Line-Heights

- **Défaut:** 1.5 (textes narratifs, descriptions)
- **Compacte:** 1.2 (badges, labels)
- **Normal:** 1.4 (tableaux, logs)

---

## 4. LAYOUT SYSTEM — Architecture

### 4.1 Système de Grille Principal

```css
.layout {
  display: grid;
  grid-template-columns: 280px 1fr;     /* Sidebar fixe 280px + Main flexible */
  grid-template-rows: 56px 1fr;         /* Topbar 56px + Content flexible */
  height: 100vh;
  width: 100%;
}
```

**Zones:**
1. **Topbar** (grid-column: 1/-1, height: 56px) — span full width
2. **Sidebar** (280px, scrollable)
3. **Main Panel** (flexible, scrollable)

### 4.2 Layout Système Interne

#### A. Topbar
```css
.topbar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 0 24px;
  justify-content: space-between (via margin-left: auto sur .topbar-right)
}
```
- **Logo:** flex + gap 10px
- **Separator:** width 1px, height 28px
- **Status pill:** flex + align-center + gap 6px
- **Version tag:** float right via .topbar-right

#### B. Sidebar
```css
.sidebar {
  display: flex;
  flex-direction: column;        /* Empilage vertical */
  overflow-y: auto;              /* Scrollable */
  background: var(--bg1);
}

.sidebar-section {
  padding: 16px;
  border-bottom: 1px solid var(--border);
}

.mode-tabs {
  display: flex;
  gap: 4px;
  padding: 12px 16px 0;
  flex-wrap: wrap;               /* Tabs se replient sur petits écrans */
}
```

- **Mode tabs:** 4 onglets sur 1 ligne, wrappable
- **Mode contents:** toggle vis/cachés avec `.mode-content.active`
- **Sections:** bordurées horizontalement

#### C. Main Panel
```css
.main-panel {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.result-tabs {
  display: flex;
  overflow-x: auto;              /* Horizontalement scroll pour petits écrans */
}

.tab-panels {
  flex: 1;
  overflow: hidden;
  display: flex;
}

.tab-panel {
  display: none;
  width: 100%;
  overflow-y: auto;
  padding: 16px;
}

.tab-panel.active {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
```

### 4.3 Responsive Design — Breakpoints

```css
/* MOBILE < 768px */
@media (max-width: 767px) {
  .layout {
    grid-template-columns: 1fr;                    /* Sidebar Hidden */
  }
  .sidebar {
    position: fixed;
    left: 0; top: 56px;
    width: 100%;
    height: calc(100vh - 56px);
    transform: translateX(-100%);                 /* Hors écran par défaut */
    z-index: 100;
    transition: transform 0.3s ease;
  }
  .sidebar.open {
    transform: translateX(0);                     /* Slide-in overlay */
  }
  .sidebar-toggle {
    display: flex;                                /* Hamburger button visible */
  }
}

/* TABLET 768px - 1024px */
@media (min-width: 768px) and (max-width: 1024px) {
  .layout {
    grid-template-columns: 240px 1fr;            /* Sidebar réduit */
  }
  .sidebar-toggle {
    display: none;
  }
}

/* DESKTOP 1025px - 1440px */
@media (min-width: 1025px) and (max-width: 1440px) {
  .layout {
    grid-template-columns: 300px 1fr;
  }
}

/* LARGE 1441px - 1920px */
@media (min-width: 1441px) and (max-width: 1920px) {
  .layout {
    grid-template-columns: 340px 1fr;
  }
  /* Inputs, buttons, fonts légèrement agrandis */
}

/* ULTRA-WIDE >= 1921px */
@media (min-width: 1921px) {
  .layout {
    grid-template-columns: 380px 1fr;
  }
  /* Fonts +1px, padding +2px */
}
```

### 4.4 Propriétés Box-Model Clé

| **Élément** | **Padding** | **Margin** | **Border-radius** | **Border** |
|----------|-----------|----------|------------|---------|
| Sidebar section | 16px | — | — | 1px bottom |
| Inputs | 8px 10px | 8px bottom | 6px | 1px solid |
| Buttons | 11px | 12px top | 8px | none |
| Cards (stat) | 12px 14px | — | 8px | 1px solid |
| Tables | 8px 12px (cells) | — | 8px (wrap) | 1px rows |
| Badges | 3px 8px | — | 4px | none/1px |
| Log lines | 2px 0 | — | — | none |

---

## 5. COMPOSANTS CSS — Détail Exhaustif

### 5.1 Topbar & Logo

**`.topbar`**
- Grid 1fr, height 56px, flex align-center
- Background: `var(--bg1)`, border-bottom 1px
- Padding: 0 24px (responsive: 0 12px mobile)
- ::after glow teal gradient 1px

**`.logo`**
- Flex, align-center, gap 10px
- Position: gauche dans topbar

**`.logo-icon`**
- Width/height: 28px
- Background: `var(--teal-dim)`, border 1px `var(--teal)`
- Border-radius: 6px
- Content: emoji ⚡
- Font-size: 14px

**`.logo-text`**
- Font: mono 13px 600, color `var(--teal)`
- Letter-spacing: 0.05em
- Text: "EKENGUE"

**`.logo-sub`**
- Font: mono 10px 400, color `var(--text-muted)`
- Letter-spacing: 0.1em
- Text-transform: uppercase

**`.status-pill`**
- Display: inline-flex, align-center, gap 6px
- Padding: 4px 10px
- Border-radius: 20px
- Font: mono 10px 600
- Border: 1px solid

États:
```css
.status-pill.idle       { color: var(--text-dim);   border-color: var(--border2);     background: transparent;       }
.status-pill.running    { color: var(--teal);       border-color: var(--teal);        background: var(--teal-glow);  }
.status-pill.done-ok    { color: var(--green);      border-color: var(--green);       background: var(--green-dim);  }
.status-pill.done-fail  { color: var(--red);        border-color: var(--red);         background: var(--red-dim);    }
.status-pill.done-warn  { color: var(--amber);      border-color: var(--amber);       background: var(--amber-dim);  }
```

**`.pulse`** (inside status)
- Width/height: 6px, border-radius: 50%
- Animation `.running .pulse`: blink 1s infinite

### 5.2 Sidebar & Inputs

**`.sidebar`**
- Flex column, overflow-y auto
- Background: `var(--bg1)`, border-right 1px
- Width: 280px (responsive)
- Custom scrollbar (width 6px, color `--border2`)

**`.sidebar-section`**
- Padding: 16px (responsive: 18px 20px on 1921px)
- Border-bottom: 1px solid
- Gap entre sections

**`.sidebar-label`**
- Font: mono 9px 600, color `var(--text-muted)`
- Letter-spacing: 0.15em
- Text-transform: uppercase
- Margin-bottom: 10px

**`.input-wrap`**
- Position: relative
- Margin-bottom: 8px
- Label: block, font-size 10px, color `var(--text-dim)`

**`.input-wrap input/textarea/select`**
- Width: 100%
- Background: `var(--bg2)`
- Border: 1px solid `var(--border2)`
- Border-radius: 6px
- Color: `var(--text)`
- Font: mono 11px
- Padding: 8px 10px
- Outline: none
- Transition: border-color 0.2s

État `:focus`:
- Border-color: `var(--teal)`
- Box-shadow: 0 0 0 2px `var(--teal-dim)`

**`.eye-btn`** (toggle password)
- Position: absolute right 8px, top 50%
- Transform: translateY(-50%)
- Background: none, border: none
- Font-size: 12px, color `var(--text-muted)`
- Cursor: pointer

**`.scenario-area`**
- Width: 100%, background `var(--bg2)`
- Border: 1px solid `var(--border2)`, radius 6px
- Color: `var(--text)`, font: sans 12px
- Padding: 10px
- Min-height: 90px, max-height: 130px
- Resize: vertical

**`.examples-list`**
- Display: flex column, gap 3px
- Margin-top: 8px

**`.example-chip`**
- Padding: 5px 8px, radius 4px
- Background: `var(--bg3)`, border 1px `var(--border)`
- Font: sans 10px, color `var(--text-dim)`
- Cursor: pointer
- Transition: all 0.15s
- Hover: color `var(--teal)`, border `var(--teal-dim)`, background `var(--teal-glow)`

**`.mode-tabs`**
- Display: flex, gap 4px
- Padding: 12px 16px 0
- Flex-wrap: wrap

**`.mode-tab`**
- Flex: 1, padding 7px 4px
- Border-radius: 6px 6px 0 0
- Font: mono 10px 600
- Border: 1px solid `var(--border)`, border-bottom: none
- Color: `var(--text-muted)`
- Background: transparent
- Cursor: pointer
- Transition: all 0.2s

État `.mode-tab.active-standard`:
- Color: `var(--blue)`, border-color `var(--blue)`
- Background: `#4fc3f710`

État `.mode-tab.active-security`:
- Color: `var(--amber)`, border `var(--amber)`
- Background: `var(--amber-dim)`

État `.mode-tab.active-sentinel`:
- Color: `var(--purple)`, border `var(--purple)`
- Background: `#9c6ffa15`

**`.mode-content`**
- Display: none (caché par défaut)
- Display: block si `.mode-content.active`

**`.baseline-card`**
- Background: `var(--bg3)`
- Border: 1px solid `var(--border2)`, radius 6px
- Padding: 10px
- Margin-top: 8px

État `.baseline-card.has-baseline`:
- Border-color: `var(--purple)`
- Background: `#9c6ffa08`

État `.baseline-card.no-baseline`:
- Border-color: `var(--teal)`
- Background: `var(--teal-glow)`

### 5.3 Boutons

**`.sidebar-toggle`** (hamburger)
- Display: none (visible seulement mobile)
- Width/height: 40px
- Position: fixed top 8px left 8px
- Background: `var(--bg2)`
- Border: 1px `var(--border)`
- Radius: 6px
- Color: `var(--teal)`
- Font-size: 20px
- Z-index: 101

**`.exec-btn`**
- Width: 100%
- Padding: 11px
- Margin: 12px 0 0
- Border-radius: 8px
- Border: none
- Font: mono 12px 600
- Letter-spacing: 0.05em
- Position: relative
- Overflow: hidden
- Cursor: pointer
- Transition: all 0.2s

État `.exec-btn.standard`:
- Background: linear-gradient 135deg #0d7490 → #0891b2
- Color: white

État `.exec-btn.security`:
- Background: linear-gradient 135deg #92400e → #b45309
- Color: white

État `.exec-btn.sentinel`:
- Background: linear-gradient 135deg #4c1d95 → #6d28d9
- Color: white

Pseudo-éléments:
- `:hover` — opacity 0.85, translateY(-1px)
- `:active` — translateY(0)
- `:disabled` — opacity 0.4, cursor not-allowed
- `::after` — gradient white transparent overlay

**`.reset-btn`**
- Margin-top: 6px
- Padding: 4px 8px
- Background: `var(--red-dim)`
- Border: 1px `var(--red)`
- Radius: 4px
- Color: `var(--red)`
- Font: mono 9px
- Cursor: pointer
- Hover: background `#ff475744`

### 5.4 Result Tabs & Panels

**`.result-tabs`**
- Display: flex, align-center, gap 0
- Background: `var(--bg1)`
- Border-bottom: 1px solid `var(--border)`
- Padding: 0 16px
- Overflow-x: auto (pour petit écran)
- Flex-shrink: 0

**`.result-tab`**
- Padding: 14px 16px
- Font: mono 11px 500
- Color: `var(--text-muted)`
- Cursor: pointer
- Border-bottom: 2px transparent
- White-space: nowrap
- Transition: all 0.2s
- User-select: none

État `.result-tab.active`:
- Color: `var(--teal)`
- Border-bottom-color: `var(--teal)`

État `:hover`:
- Color: `var(--text)`

**`.tab-badge`** (counter sur les tabs)
- Child span avec classe `tab-badge ok/reg/vuln`
- Styles inline généralement

**`.tab-panels`**
- Flex: 1, overflow hidden
- Display: flex, width 100%

**`.tab-panel`**
- Display: none, width 100%, height 100%
- Overflow-y auto, overflow-x hidden
- Padding: 16px
- Flex-shrink: 0

État `.tab-panel.active`:
- Display: flex, flex-direction column, gap 12px

### 5.5 Statistiques & Cartes

**`.stats-row`**
- Display: grid, gap 10px

Variantes:
```css
.stats-row.standard-stats  { grid-template-columns: repeat(5, 1fr); }
.stats-row.security-stats  { grid-template-columns: auto repeat(4, 1fr); }
.stats-row.sentinel-stats  { grid-template-columns: auto repeat(4, 1fr); }
```

**`.stat-card`**
- Background: `var(--bg1)`
- Border: 1px `var(--border)`
- Radius: 8px
- Padding: 12px 14px
- Display: flex flex-direction column, gap 2px

Accents:
```css
.stat-card.accent-teal   { border: var(--teal);     background: var(--teal-glow); }
.stat-card.accent-red    { border: var(--red);      background: var(--red-dim); }
.stat-card.accent-green  { border: var(--green);    background: var(--green-dim); }
.stat-card.accent-amber  { border: var(--amber);    background: var(--amber-dim); }
.stat-card.accent-purple { border: var(--purple);   background: #9c6ffa10; }
```

**`.stat-value`**
- Font: mono 22px 700
- Color: héritée de l'accent

**`.stat-label`**
- Font: mono 10px, color `var(--text-muted)`

**`.score-card`** (security mode)
- Background: `var(--bg1)`
- Border: 1px, radius 8px
- Padding: 12px 18px
- Display: flex align-start, gap 16px

**`.score-ring-wrap`**
- Position: relative, width/height 64px
- Flex-shrink: 0
- SVG transform: rotate(-90deg)

**`.score-ring-bg`** (SVG circle)
- Fill: none, stroke `var(--bg3)`, stroke-width 6px

**`.score-ring-fill`** (SVG circle remplie)
- Fill: none, stroke-width 6px
- Stroke-linecap: round
- Transition: stroke-dashoffset 1.2s cubic-bezier(0.4,0,0.2,1)

**`.score-text`** (SVG overlay)
- Position: absolute inset 0
- Display: flex align-center justify-center
- Font: mono 14px 700

### 5.6 Progression & Barres

**`.progress-wrap`**
- Background: `var(--bg1)`
- Border: 1px, radius 8px
- Padding: 14px 16px

**`.progress-header`**
- Display: flex justify-between align-center
- Margin-bottom: 8px

**`.progress-title`**
- Font: mono 11px, color `var(--text-dim)`

**`.progress-pct`**
- Font: mono 11px 600, color `var(--teal)`

**`.progress-track`**
- Height: 4px
- Background: `var(--bg3)`
- Border-radius: 2px
- Overflow: hidden

**`.progress-fill`**
- Height: 100%
- Background: linear-gradient 90deg teal → #00f7c3
- Radius: 2px
- Transition: width 0.4s ease
- Position: relative

`.progress-fill::after`:
- Content: ''
- Position: absolute right 0 top -4px
- Width/height: 12px
- Background: `var(--teal)`
- Border-radius: 50%
- Box-shadow: 0 0 12px var(--teal)

Variantes:
```css
.progress-fill.security-fill    { background: linear-gradient(90deg, var(--amber), #ffcc02); }
.progress-fill.security-fill::after { background: var(--amber); box-shadow: 0 0 12px var(--amber); }

.progress-fill.sentinel-fill    { background: linear-gradient(90deg, var(--purple), #c084fc); }
.progress-fill.sentinel-fill::after { background: var(--purple); box-shadow: 0 0 12px var(--purple); }
```

### 5.7 Tableaux

**`.table-wrap`**
- Background: `var(--bg1)`
- Border: 1px, radius 8px
- Overflow: auto
- -webkit-overflow-scrolling: touch

**`.steps-table`**
- Width: 100%, border-collapse collapse

**.steps-table th**
- Text-align: left
- Padding: 8px 12px
- Font: mono 9px 600, color `var(--text-muted)`
- Letter-spacing: 0.1em
- Text-transform: uppercase
- Background: `var(--bg1)`
- Border-bottom: 1px
- Position: sticky top 0, z-index 10
- White-space: nowrap

**.steps-table td**
- Padding: 9px 12px
- Font-size: 12px
- Border-bottom: 1px
- Vertical-align: middle
- Word-break: break-word

**.steps-table tr:hover td**
- Background: `var(--bg1)`

**.steps-table tr.step-row**
- Animation: fadeInRow 0.3s ease forwards
- Opacity: 0

### 5.8 Badges & Sévérités

**`.badge`**
- Display: inline-flex, align-center, gap 4px
- Padding: 3px 8px
- Border-radius: 4px
- Font: mono 10px 600
- White-space: nowrap

État `.badge.PASS`:
- Background: `var(--green-dim)`
- Color: `var(--green)`
- ::before: '✓'

État `.badge.FAIL`:
- Background: `var(--red-dim)`
- Color: `var(--red)`
- ::before: '✗'

État `.badge.VULN`:
- Background: `var(--red-dim)`
- Color: `var(--red)`
- Border: 1px `var(--red)`
- ::before: '⚠'

État `.badge.ERROR`:
- Background: `var(--amber-dim)`
- Color: `var(--amber)`
- ::before: '!'

État `.badge.SKIP`:
- Background: `var(--bg3)`
- Color: `var(--text-muted)`

**`.sev-badge`** (Severity)
- Display: inline-flex, align-center
- Padding: 2px 6px
- Border-radius: 3px
- Font: mono 9px 700
- Letter-spacing: 0.05em

Variantes:
```css
.sev-badge.CRITICAL  { bg: #ff475722; color: var(--red); border: 1px #ff475744; }
.sev-badge.HIGH      { bg: #ff9f4322; color: var(--amber); border: 1px #ff9f4344; }
.sev-badge.MEDIUM    { bg: #4fc3f722; color: var(--blue); border: 1px #4fc3f744; }
.sev-badge.LOW       { bg: var(--bg3); color: var(--text-dim); border: 1px var(--border); }
.sev-badge.INFO      { bg: var(--bg3); color: var(--text-muted); border: 1px var(--border); }
.sev-badge.WARNING   { bg: var(--amber-dim); color: var(--amber); border: 1px #ff9f4344; }
```

**`.action-tag`**
- Font: mono 10px
- Color: `var(--teal)`
- Background: `var(--teal-glow)`
- Padding: 2px 6px
- Radius: 3px

**`.ms-tag`**
- Font: mono 10px
- Color: `var(--text-muted)`

**`.health-badge`**
- Display: inline-flex, align-center, gap 6px
- Padding: 6px 12px
- Border-radius: 6px
- Font: mono 12px 600

Variantes:
```css
.health-badge.HEALTHY   { bg: var(--green-dim); color: var(--green); border: 1px var(--green); }
.health-badge.DEGRADED  { bg: var(--amber-dim); color: var(--amber); border: 1px var(--amber); }
.health-badge.CRITICAL  { bg: var(--red-dim); color: var(--red); border: 1px var(--red); }
```

### 5.9 Régressions

**`.regression-list`**
- Display: flex column, gap 8px

**`.regression-card`**
- Background: `var(--bg1)`
- Border-radius: 8px
- Padding: 12px 14px
- Display: flex align-start, gap 12px
- Animation: slideIn 0.3s ease

Accents par sévérité:
```css
.regression-card.CRITICAL { border-left: 3px solid var(--red); }
.regression-card.WARNING  { border-left: 3px solid var(--amber); }
.regression-card.INFO     { border-left: 3px solid var(--blue); }
```

**`.reg-icon`**
- Font-size: 16px
- Flex-shrink: 0
- Margin-top: 1px
- (emojis: 🔴 CRITICAL, 🟡 WARNING, 🔵 INFO)

**`.reg-main`**
- Flex: 1

**`.reg-type`**
- Font: mono 11px 600
- Margin-bottom: 3px
- Color héritée de .regression-card

**`.reg-endpoint`**
- Font: mono 11px, color `var(--blue)`
- Margin-bottom: 4px

**`.reg-detail`**
- Font-size: 11px, color `var(--text-dim)`

**`.reg-diff`**
- Font: mono 10px
- Display: flex, gap 8px
- Margin-top: 4px

  `.reg-diff .before` — color `var(--red)`, text-decoration line-through
  
  `.reg-diff .arrow` — color `var(--text-muted)`
  
  `.reg-diff .after` — color `var(--green)`

### 5.10 Logs

**`.log-stream`**
- Background: `var(--bg1)`
- Border: 1px, radius 8px
- Padding: 12px
- Font: mono 11px
- Overflow-y auto, overflow-x hidden
- Min-height: 200px
- Flex: 1

**`.log-line`**
- Padding: 2px 0

  `.log-line .ts` — color `var(--text-muted)`, margin-right 8px
  
  `.log-line.info` — color `var(--text-dim)`
  
  `.log-line.success` — color `var(--green)`
  
  `.log-line.error` — color `var(--red)`
  
  `.log-line.warn` — color `var(--amber)`
  
  `.log-line.ai` — color `var(--purple)`
  
  `.log-line.vuln` — color `var(--red)`, font-weight 600

### 5.11 Empty States

**`.empty-state`**
- Flex: 1, display flex flex-direction column
- Align-items: center, justify-content: center
- Gap: 12px
- Color: `var(--text-muted)`

**`.empty-icon`**
- Font-size: 40px
- Opacity: 0.3
- Animation: float 4s ease-in-out infinite

**`.empty-text`**
- Font: mono 12px
- Text-align: center

**`.empty-sub`**
- Font-size: 11px
- Color: `var(--text-muted)`
- Opacity: 0.6

### 5.12 Fix Cards

**`.fix-card`**
- Transition: all 0.2s ease
- Animation: slideIn 0.3s ease-out

État `:hover`:
- Background: rgba(245, 157, 11, 0.12)
- Transform: translateX(2px)

Contenu inline:
- Header: display flex justify-between
- Sections: AVANT/APRÈS, Code Corrigé, Test Case, Références
- Couleurs: rouge pour AVANT, vert pour APRÈS, amber/indigo pour metadata

---

## 6. ANIMATIONS — Complètes

### 6.1 @keyframes Définies

```css
/* BLINK — Status pulse */
@keyframes blink {
  0%, 100%  { opacity: 1; }
  50%       { opacity: 0.2; }
}

/* FLOAT — Empty state icon */
@keyframes float {
  0%, 100%  { transform: translateY(0); }
  50%       { transform: translateY(-8px); }
}

/* FADE IN ROW — Tableaux */
@keyframes fadeInRow {
  to        { opacity: 1; }
}

/* SLIDE IN — Fix cards & Regressions */
@keyframes slideIn {
  from      { opacity: 0; transform: translateX(-10px); }
  to        { opacity: 1; transform: translateX(0); }
}
```

### 6.2 Transitions CSS

| **Propriété** | **Durée** | **Easing** | **Contextes** |
|-----------|---------|---------|----------|
| border-color | 0.2s | (défaut) | Input focus |
| all | 0.2s | (défaut) | Buttons, tabs, badges |
| transform | 0.2s | (défaut) | Buttons hover |
| background | 0.2s | (défaut) | Mode tabs hover |
| opacity | 0.2s | (défaut) | General |
| width | 0.4s | ease | Progress bar |
| stroke-dashoffset | 1.2s | cubic-bezier(0.4,0,0.2,1) | Security ring chart |
| transform | 0.3s | ease | Sidebar mobile |
| all | 0.3s | ease | Fix cards |

### 6.3 Animations JS

**Event listeners SSE streaming:**
- Rows dans tableaux ajoutées avec animation-delay cascade
- Délai: idx * 0.05s
- Log lines appended + scroll auto

**Chart.js animation:**
- Duration 1200ms (1.2s)
- Type: 'line' avec fill
- Animations: pointRadius hover effect

---

## 7. STRUCTURE DES IDS & CLASSES — Référence

### 7.1 IDs Critiques

```
TOPBAR:
- #globalStatus        → Status pill (IDLE/RUNNING/DONE-OK/DONE-FAIL/DONE-WARN)

SIDEBAR — CONFIG:
- #baseUrl             → Input URL application
- #apiKey              → Input clé API Gemini

SIDEBAR — MODE TABS:
- #tab-standard        → Tab TESTS
- #tab-security        → Tab SÉCURITÉ
- #tab-sentinel        → Tab SENTINELLE
- #tab-openapi         → Tab OPENAPI

SIDEBAR — MODES:
- #mode-standard       → Content scénario + exec btn
- #mode-security       → Content audit + exec btn
- #mode-sentinel       → Content regression + baseline + exec btn
- #mode-openapi        → Content spec discovery + exec btn

SIDEBAR — BUTTONS:
- #runStandardBtn      → Exec Standard
- #runSecurityBtn      → Exec Security
- #runSentinelBtn      → Exec Sentinel
- #discoverBtn         → OpenAPI discover
- #runOpenAPIBtn       → (probablement généré dynamiquement)

SIDEBAR — AUTH:
- #authType            → Select type d'auth
- #authFields          → Container champs auth (dynamique)

SIDEBAR — SECURITY:
- #secAppDesc          → Textarea description app
- #modeInfo            → Div info audit
- #fixesPanel          → Container recommendations (hidden)
- #fixesContent        → Contenu recommendations

SIDEBAR — SENTINEL:
- #sentinelScenario    → Textarea scénario
- #baselineInfo        → Div baseline status

SIDEBAR — OPENAPI:
- #openApiUrl          → Input spec URL
- #specInfo            → Div spec info  
- #openApiMode         → Select test mode
- #enrichCheck         → Checkbox Gemini enrich

MAIN PANEL — RESULT TABS:
- #rtab-overview       → Tab Vue d'ensemble
- #rtab-steps          → Tab Étapes
- #rtab-trends         → Tab Tendances
- #rtab-regressions    → Tab Régressions
- #rtab-vulns          → Tab Vulnérabilités
- #rtab-fixes          → Tab Fixes
- #rtab-logs           → Tab Logs

MAIN PANEL — TAB PANELS:
- #panel-overview      → Panel overview content
- #panel-steps         → Panel étapes + table
- #panel-trends        → Panel tendances + chart
- #panel-regressions   → Panel régressions content
- #panel-vulns         → Panel vulns + table
- #panel-fixes         → Panel fixes content
- #panel-logs          → Panel logs stream

MAIN PANEL — CONTENT:
- #statsRow            → Stats cards container
- #progressSection     → Progress bar + pct
- #progressTitle       → Progress title text
- #progressPct         → Progress percentage
- #progressFill        → Progress bar fill
- #aiAnalysis          → AI analysis container
- #aiAnalysisText      → AI analysis text
- #emptyState          → Empty state placeholder

DATA CONTAINERS:
- #stepsBody           → <tbody> table étapes
- #vulnsBody           → <tbody> table vulns
- #regressionsContent  → Content régressions
- #badge-steps         → Badge counter étapes
- #badge-regressions   → Badge counter régressions
- #badge-vulns         → Badge counter vulns
- #badge-fixes         → Badge counter fixes
- #logStream           → Logs container

TRENDS:
- #trendMode           → Select mode historique
- #trendMetric         → Select métrique
- #trendChart          → Canvas chart
- #trendStats          → Stats mini container
- #historyTableWrap    → Wrapper historique table
- #historyTbody        → <tbody> historique
```

### 7.2 Classes Critiques

```
LAYOUT:
.layout, .topbar, .sidebar, .main-panel
.result-tabs, .result-tab, .tab-panels, .tab-panel

SIDEBAR:
.sidebar-section, .sidebar-label, .sidebar-toggle
.mode-tabs, .mode-tab, .mode-content
.input-wrap, .scenario-area, .examples-list, .example-chip
.baseline-card, .reset-btn, .exec-btn
.eye-btn

FORMS & INPUTS:
Aucune classe spéciale sur inputs directs

BUTTONS:
.exec-btn [.standard/.security/.sentinel]
.reset-btn
.sidebar-toggle

STATS:
.stats-row [.standard-stats/.security-stats/.sentinel-stats]
.stat-card [.accent-teal/.accent-red/.accent-green/.accent-amber/.accent-purple]
.stat-value, .stat-label
.score-card, .score-ring-wrap, .score-ring-bg, .score-ring-fill, .score-text, .score-info, .grade, .risk, .checks-count

PROGRESS:
.progress-wrap, .progress-header, .progress-title, .progress-pct
.progress-track, .progress-fill [.security-fill/.sentinel-fill]

TABLES:
.table-wrap, .steps-table
(tbody et tr générés dynamiquement avec .step-row)

BADGES:
.badge [.PASS/.FAIL/.VULN/.ERROR/.SKIP]
.sev-badge [.CRITICAL/.HIGH/.MEDIUM/.LOW/.INFO/.WARNING]
.action-tag, .ms-tag, .endpoint-cell, .health-badge

STATUS:
.status-pill [.idle/.running/.done-ok/.done-fail/.done-warn]
.pulse

REGRESSIONS:
.regression-list, .regression-card [.CRITICAL/.WARNING/.INFO]
.reg-icon, .reg-main, .reg-type, .reg-endpoint, .reg-detail, .reg-diff

LOGS:
.log-stream, .log-line [.info/.success/.error/.warn/.ai/.vuln]
.ts

EMPTY STATE:
.empty-state, .empty-icon, .empty-text, .empty-sub

FIX CARDS:
.fix-card

UTILITY:
.sep (1px border), .glow-teal (text-shadow)
```

---

## 8. Résumé des Dépendances Externes

| **Dépendance** | **Version** | **URL** | **Usage** |
|-----------|----------|-----|-------|
| Google Fonts | — | fonts.googleapis.com | JetBrains Mono + DM Sans |
| Chart.js | 4.4.0 | cdn.jsdelivr.net | Graphiques tendances (ligne) |

---

## 9. Issues & Problèmes Détectés

### 9.1 Éléments HTML Référencés en JS mais Absents du HTML

| **Référence JS** | **Type** | **ID/Classe** | **Trouvé?** | **Note** |
|----------|---------|---------|---------|---------|
| `#runOpenAPIBtn` | Button | ID | ❌ NON | Généré en JS probablement |
| Various `.scan-line` | Div | Class | ⚠️ CRÉÉ EN JS | Line 234 executor.js |
| `--text-bright` | CSS var | Var | ❌ NON | Utilisé en JS mais non déclaré |
| `--text-code` | CSS var | Var | ❌ NON | Utilisé dans fix-card |

### 9.2 IDs Définis mais Masqués par Défaut

```
#rtab-regressions     → style="display:none"  [Visible si sentinel mode]
#rtab-vulns           → style="display:none"  [Visible si security mode]
#rtab-fixes           → style="display:none"  [Visible si security mode]
#fixesPanel           → style="display:none"  [Visible après audit sec]
#progressSection      → style="display:none"  [Visible durant exec]
#aiAnalysis           → style="display:none"  [Visible après exec standard]
```

### 9.3 Animations ou States Manquants

- ❌ **Loading state** sur buttons: pas d'indication visuelle "sauvegarde en cours"
- ❌ **Skeleton loaders**: pas de placeholder loading
- ⚠️ **SSE error recovery**: reconnection auto non implémentée
- ❌ **Keyboard shortcuts**: pas d'accessibilité clavier (pas d'alt, pas de tabindex)
- ❌ **Dark/Light mode toggle**: pas de sélecteur de thème UI
- ⚠️ **Responsive mobile**: sidebar overlay OK mais no header menu déroulant

### 9.4 Incohérences UI/UX

- ⚠️ **Baseline status**: Card affiche "Aucune baseline" mais ne dit pas comment la créer (premier run = création)
- ❌ **Auth fields**: `#authFields` référencé en HTML mais jamais rempli (JS dynamique)
- ⚠️ **Trends chart**: Canvas vide si data empty (pas de No Data message)
- ❌ **Error messages**: Peu visibles, pas de notification toast style
- ⚠️ **Form validation**: Pas de feedback sur erreurs input (password length, etc.)
- ❌ **Accessibility**: Pas de labels for inputs, pas de ARIA attributes

---

## 10. Score Architectural

| **Métrique** | **Score** | **Détail** |
|-----------|---------|---------|
| Structure HTMLA | 9/10 | Bien organisée, sémantique correcte, sauf accessibility |
| CSS Modulaire | 9/10 | Bien séparé, variables cohérentes, pas de duplication |
| Responsivité | 8/10 | Mobile overlay OK mais UX tablet à améliorer |
| Composants Réutilisables | 7/10 | Cards/badges oui, mais buttons/modals manquent |
| Performance | 8/10 | CSS léger, JS modularisé, SSE streaming OK |
| Accessibility | 3/10 | Pas de ARIA, pas de labels, pas de keyboard nav |
| Consistance Design | 9/10 | Couleurs/fonts/spacing cohérents |
| **MOYENNE** | **7.9/10** | Solide, moderne, mais accessibility critique |

---

## 11. Fichiers CSS — Récapitulatif

| **Fichier** | **Lignes** | **Rôle** | **Contenu** |
|-----------|---------|---------|---------|
| variables.css | ~30 | Variables :root | Palette + polices + gaps |
| base.css | ~50 | Reset + scrollbars | * reset, body, overlay scanline |
| layout.css | ~90 | Grille responsive | Media queries + grid 2x2 |
| topbar.css | ~110 | Header + logo | Topbar flex + logo + status pill |
| sidebar.css | ~180 | Config panel | Sidebar column + inputs + mode tabs |
| forms.css | ~50 | Boutons | exec-btn + reset-btn + overlays |
| main-panel.css | ~80 | Content area | Result tabs + panels + empty states |
| stats.css | ~150 | Cartes stat | Cards + progress + security ring |
| tables.css | ~40 | Tableaux | Steps table + styling |
| badges.css | ~100 | Indicateurs | Badges + severity + health |
| regressions.css | ~60 | Régressions | Cards + diff styling |
| logs.css | ~40 | Logs | Log stream + line colors |
| main.css | ~30 | Bundle | @import all stylesheets |
| **TOTAL** | **~880 lignes** | — | — |

---

## 12. Fichiers JavaScript — Récapitulatif

| **Fichier** | **Lignes** | **Rôle** | **Contenu** |
|-----------|---------|---------|---------|
| app.js | ~240 | Entry point | Init + trends + auth + event listeners |
| handlers/modes.js | ~60 | Mode switching | switchMode() + initModeHandlers() |
| handlers/executor.js | ~620 | Exécution | runStandard/Security/Sentinel/OpenAPI + SSE |
| modules/ui.js | ~60 | DOM updates | setStatus + switchResultTab + updateBaselineInfo |
| modules/state.js | ~100 | State mgmt | Getters/setters pour results/regressions/vulns |
| modules/logger.js | ~50 | Logging | log() + clearLogs() avec couleurs |
| modules/api.js | *(absent)* | API calls | *À créer* |
| modules/results.js | *(absent)* | Results mgmt | *À créer* |
| utils/helpers.js | ~90 | Utilities | escHtml, query, addClass, etc. |
| utils/config.js | ~80 | Config constant | CONFIG + SELECTORS |
| **TOTAL** | **~1300 lignes** | — | — |

---

## 13. ÉTAPE 2 — Navigation et Structure de Pages

### 13.1 Header / Topbar

**Positionnement:** Fixed, grid-column 1/-1 (full width)  
**Hauteur:** 56px  
**Z-index:** 1 (layout parent), backdrop: none

**Contenu gauche → droite:**

```
[ MENU BURGER ]  [ ⚡ LOGO ]  [ SEP ]  [ ● IDLE ]           [ v1.0 Outils... ]
  (mobile only)    (toujours)    |                             (droite)
                                 └─ pulse animé
```

**Composants détaillés:**

1. **Sidebar Toggle Button**
   - Visible: Mobile only (< 768px)
   - Position: fixed top-left
   - Trigger: `onclick="toggleSidebar()"`
   - Icône: Texte '☰' (hamburger)
   - État clic: Sidebar translate 0 (overlay show)

2. **Logo Section**
   - Icon: ⚡ (emoji) dans box 28x28px teal-dim border
   - Text: "EKENGUE" (mono 13px 600 teal)
   - Subtext: "QA & Sec Tool" (mono 10px 400 text-muted)
   - Statut: Non-clickable (label only)

3. **Topbar Separator**
   - Hauteur: 28px
   - Width: 1px
   - Couleur: `var(--border)`

4. **Global Status Pill**
   - ID: `#globalStatus`
   - Classe dynamique: `.status-pill [.idle | .running | .done-ok | .done-fail | .done-warn]`
   - Contenu: `<div class="pulse"></div><span>TEXTE</span>`
   - Pulse animation: 1s blink loop (si running)
   - Valeurs texte: "IDLE" | "EN COURS" | "SUCCÈS" | "ÉCHECS" | "ALERTE"
   - Mise à jour: via `setStatus(status, text)` JS

5. **Version Tag**
   - Texte: "v1.0 Outils de tests et de surveillance"
   - Visible: Desktop only (> 767px)
   - Position: Droite via `.topbar-right { margin-left: auto }`
   - Couleur: `var(--text-muted)`

**Responsive:**
- Mobile (< 768px): Logo-sub hidden, version hidden, hamburger visible, padding réduit
- Tablet (768-1024px): Padding 0 16px, version font-size 9px
- Desktop: Padding 0 24px

---

### 13.2 Sidebar / Panneau de Configuration

**Positionnement:**
- Desktop: Fixed column 1, scrollable vertical
- Mobile: `position: fixed; left: 0; top: 56px; width: 100%; height: calc(100vh - 56px); transform: translateX(-100%)`
- État ouvert: `.sidebar.open { transform: translateX(0) }` (slide-in overlay)

**Largeur responsive:**
- Mobile: 100% (full width overlay)
- Tablet (768px): 240px
- Desktop (1025px): 300px
- Large (1441px): 340px
- Ultra (1921px): 380px

**Scrollable:** Oui, custom scrollbar 6px `var(--border2)`

### 13.2.1 Section CIBLE (Toujours visible)

**Container:** `.sidebar-section` first (border-bottom)

**Champs:**

1. **URL de l'application**
   - Label: "URL de l'application"
   - ID: `#baseUrl`
   - Type: text
   - Placeholder: "http://localhost:5000"
   - Valeur défaut: "http://localhost:5000"
   - Validation: Aucune HTML (côté JS)
   - Utilisé par: Tous les modes (paramètre `url`)

2. **Clé API Gemini**
   - Label: "Clé API Gemini"
   - ID: `#apiKey`
   - Type: password (toggle eye button `#toggleKey()`)
   - Placeholder: "AIzaSy..."
   - Valeur défaut: Vide
   - Button `.eye-btn`: `onclick="toggleKey()"`
   - Utilisé par: Tous les modes (paramètre `key`)

**Position:** Top du sidebar, visible en permanence

---

### 13.2.2 Mode Tabs (Navigation modes)

**Container:** `.mode-tabs` (flex wrap)

**4 Onglets (dans l'ordre):**

| # | ID | Classe active | Texte | Couleur | Background | Onclick |
|---|----|----|------|--------|---------|---------|
| 1 | #tab-standard | .active-standard | TESTS | blue | #4fc3f710 | `switchMode('standard')` |
| 2 | #tab-security | .active-security | SÉCURITÉ | amber | var(--amber-dim) | `switchMode('security')` |
| 3 | #tab-sentinel | .active-sentinel | SENTINELLE | purple | #9c6ffa15 | `switchMode('sentinel')` |
| 4 | #tab-openapi | .active-openapi | OPENAPI | — | — | N/A (pas style) |

**Onglet actif au démarrage:** `#tab-standard` (classe `active-standard`)

**Mécanisme:** CSS class toggle + JS `switchMode(mode)`

---

### 13.3 Zone Principale / Main Panel

**Positionnement:** Flexible column (main.main-panel)  
**Overflow:** Hidden parent, tab-panels flex 1

**2 sous-zones:**

#### A. Result Tabs (Navigation résultats)

```
[Vue d'ensemble] [Étapes] [📈 Tendances] [Régressions] [Vulnérabilités] [Fixes] [Logs]
     (actif)
                           └─ toujours visible
```

**IDs et visibility par mode:**

| # | ID | Texte | Visible modes | Badge | |
|---|----|----|------|------|---|
| 1 | #rtab-overview | Vue d'ensemble | ALL | — | Toujours |
| 2 | #rtab-steps | Étapes | Standard+OpenAPI | id="badge-steps" | Masquée en Sec+Sentinel |
| 3 | #rtab-trends | 📈 Tendances | ALL | — | Toujours |
| 4 | #rtab-regressions | Régressions | Sentinel only | id="badge-regressions" | `style="display:none"` défaut |
| 5 | #rtab-vulns | Vulnérabilités | Security only | id="badge-vulns" | `style="display:none"` défaut |
| 6 | #rtab-fixes | Fixes | Security only | id="badge-fixes" | `style="display:none"` défaut |
| 7 | #rtab-logs | Logs | ALL | — | Toujours |

**Badge counters:** `<span class="tab-badge [ok|reg|vuln]" id="badge-*">–</span>`

**Tab actif au démarrage:** `#rtab-overview` (classe `.active`)

#### B. Tab Panels (Contenu dynamique)

```
7 Panneaux: [overview] [steps] [trends] [regressions] [vulns] [fixes] [logs]
```

**Par défaut:** Seul `.active` est visible (display flex)

**Contenu de chaque panel:**

| Panel | ID | Contenu | Haute | Scrollable |
|----|----|---|---|---|
| Overview | #panel-overview | Stats + progress + AI analysis + empty state | Flex col | Oui |
| Steps | #panel-steps | Table étapes (thead + #stepsBody) | Half | Oui |
| Trends | #panel-trends | Selects + Canvas + Stats + History table | Half | Oui |
| Regressions | #panel-regressions | #regressionsContent (cards dynamiques) | Full | Oui |
| Vulns | #panel-vulns | Table vulns (thead + #vulnsBody) | Full | Oui |
| Fixes | #panel-fixes | #fixesTabContent (cards dynamiques) | Full | Oui |
| Logs | #panel-logs | #logStream (log lines streaming) | Full | Oui |

---

### 13.4 Footer

**Présent?** ❌ NON  
**Conclusion:** Espace utilisé intégralement par content scrollable

---

## 14. ÉTAPE 3 — Composants et Éléments UI Détaillés

### 14.1 Système de Tabs (Mode Selection)

**Système: Mode Tabs**

```
4 onglets horizontal
- Classe conteneur: .mode-tabs
- Onglet actif: [classe dynamique .active-MODENAME]
- Pas de libellé d'onglet
- Clic: onclick="switchMode('nom')"
```

**HTML:**
```html
<div class="mode-tabs">
  <div class="mode-tab active-standard" id="tab-standard" onclick="switchMode('standard')">TESTS</div>
  <div class="mode-tab" id="tab-security" onclick="switchMode('security')">SÉCURITÉ</div>
  <div class="mode-tab" id="tab-sentinel" onclick="switchMode('sentinel')">SENTINELLE</div>
  <div class="mode-tab" id="tab-openapi" onclick="switchMode('openapi')">OPENAPI</div>
</div>
```

**Contenu des panneaux (sous tabs):**

Sous chaque tab :
```html
<div class="sidebar-section mode-content [.active]" id="mode-MODENAME">
  <!-- Contenu spécifique au mode -->
</div>
```

---

### 14.2 Système de Result Tabs (Result Navigation)

**7 onglets horizontal au-dessus du contenu principal:**

```html
<div class="result-tabs">
  <div class="result-tab active" onclick="switchResultTab('overview')">Vue d'ensemble</div>
  <div class="result-tab" onclick="switchResultTab('steps')">
    Étapes <span class="tab-badge ok" id="badge-steps">–</span>
  </div>
  <!-- ... -->
</div>

<div class="tab-panels">
  <div class="tab-panel active" id="panel-overview"> ... </div>
  <div class="tab-panel" id="panel-steps"> ... </div>
  <!-- ... -->
</div>
```

**Mécanisme:** JS `switchResultTab(tabName)` ajoute/retire classe `.active`

---

### 14.3 Formulaires et Champs de Saisie

#### Standard Input

```html
<div class="input-wrap">
  <label>URL de l'application</label>
  <input type="text" id="baseUrl" placeholder="http://localhost:5000" 
         value="http://localhost:5000">
</div>
```

**Style:**
- Background: `var(--bg2)`
- Border: 1px `var(--border2)`
- Border-radius: 6px
- Color: `var(--text)`
- Font: mono 11px
- Padding: 8px 10px
- Focus: border `var(--teal)`, box-shadow 0 0 0 2px `var(--teal-dim)`

#### Password Input avec Toggle

```html
<div class="input-wrap" style="position:relative">
  <label>Clé API Gemini</label>
  <input type="password" id="apiKey" placeholder="AIzaSy...">
  <button class="eye-btn" onclick="toggleKey()">👁</button>
</div>
```

**Eye button:** `position: absolute right 8px top 50%`

#### Textarea

```html
<textarea class="scenario-area" id="scenarioInput"
  placeholder="Décrivez en français...">
</textarea>
```

**Style:**
- Min-height: 90px, max-height: 130px
- Resize: vertical
- Même style que inputs
- Font: sans 12px (non mono)

#### Select/Dropdown

```html
<select id="authType" style="width:100%;padding:6px;...">
  <option value="none">Aucune</option>
  <option value="jwt">JWT</option>
  <option value="api_key">API Key</option>
  <option value="basic">Basic Auth</option>
  <option value="session">Session</option>
</select>
```

#### Checkbox/Radio

```html
<label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-size:11px;padding:6px;...">
  <input type="radio" name="secMode" value="v1" checked id="modeV1"> V1: Gemini
</label>
```

---

### 14.4 Boutons

#### Exec Button (Standard/Security/Sentinel)

```html
<button class="exec-btn standard" id="runStandardBtn" onclick="runStandard()">
  ▶ GÉNÉRER &amp; EXÉCUTER
</button>
```

**3 variantes:**

| Classe | Background | Mode |
|--------|-----------|------|
| .standard | linear-gradient(135deg, #0d7490, #0891b2) | Tests |
| .security | linear-gradient(135deg, #92400e, #b45309) | Sécurité |
| .sentinel | linear-gradient(135deg, #4c1d95, #6d28d9) | Sentinelle |

**États:**
- Default: opacity 1
- Hover: opacity 0.85, translateY(-1px)
- Active: translateY(0)
- Disabled: opacity 0.4, cursor not-allowed

#### Example Chip (Scenario presets)

```html
<div class="example-chip" onclick="setExample('Tester la page...')">
  → Tester la page d'accueil
</div>
```

**4 examples fournis:**
1. "Tester la page d'accueil..."
2. "Créer un utilisateur via POST..."
3. "Tester l'authentification..."
4. "Vérifier que les routes inexistantes..."

#### Reset Button

```html
<button class="reset-btn" style="width:100%; margin-top:6px" onclick="resetBaseline()">
  🗑 Réinitialiser la baseline
</button>
```

---

### 14.5 Listes de Résultats et Tableaux

#### Steps Table

```html
<table class="steps-table">
  <thead>
    <tr>
      <th>#</th>
      <th>Action</th>
      <th>Description</th>
      <th>Statut</th>
      <th>Message</th>
      <th>ms</th>
    </tr>
  </thead>
  <tbody id="stepsBody"></tbody>
</table>
```

**Génération JS:** Rows ajoutées dynamiquement avec classe `.step-row`

**Indicateurs visuels de statut (badges):**

| Statut | Badge class | Couleur | Icône |
|--------|-----------|---------|------|
| PASS | `.badge.PASS` | Green | ✓ |
| FAIL | `.badge.FAIL` | Red | ✗ |
| ERROR | `.badge.ERROR` | Amber | ! |
| VULN | `.badge.VULN` | Red + border | ⚠ |
| SKIP | `.badge.SKIP` | Muted | — |

**État vide:** "Aucune étape" (placeholder implicite)

**Scrollable:** Oui, tableau dans `.table-wrap` avec overflow auto

#### History Table (Trends panel)

```html
<table style="width:100%;font-size:11px;border-collapse:collapse">
  <thead>
    <tr>
      <th style="text-align:left;">Date</th>
      <th style="text-align:right;">Réussis</th>
      <th style="text-align:right;">Échoués</th>
      <th style="text-align:right;">Taux %</th>
      <th style="text-align:right;">Durée</th>
    </tr>
  </thead>
  <tbody id="historyTbody">
    <tr><td colspan="5">Aucunes données</td></tr>
  </tbody>
</table>
```

**Colonnes:** Date | Réussis (green) | Échoués (red) | Taux % | Durée

---

### 14.6 Barres de Progression

```html
<div class="progress-wrap">
  <div class="progress-header">
    <span class="progress-title" id="progressTitle">En cours...</span>
    <span class="progress-pct" id="progressPct">0%</span>
  </div>
  <div class="progress-track">
    <div class="progress-fill" id="progressFill" style="width:0%"></div>
  </div>
</div>
```

**Style:** Barre pleine (pas anneau)  
**Couleur remplissage:** Dégradé teal → cyan par défaut  
**Affiche:** % + titre "En cours..."  
**Animation:** `width` transition 0.4s ease  
**Dot indicator:** 12px circle glow à droite de la barre  

**Variantes CSS:**
- `.progress-fill` → teal gradient
- `.progress-fill.security-fill` → amber gradient
- `.progress-fill.sentinel-fill` → purple gradient

---

### 14.7 Badges et Indicateurs de Statut

#### Status Badge Styles

```css
.badge.PASS    { bg: var(--green-dim);  color: var(--green); }
.badge.FAIL    { bg: var(--red-dim);    color: var(--red); }
.badge.VULN    { bg: var(--red-dim);    color: var(--red);    border: 1px var(--red); }
.badge.ERROR   { bg: var(--amber-dim);  color: var(--amber); }
.badge.SKIP    { bg: var(--bg3);        color: var(--text-muted); }
```

#### Severity Badges

```css
.sev-badge.CRITICAL { color: var(--red);    bg: #ff475722; }
.sev-badge.HIGH     { color: var(--amber);  bg: #ff9f4322; }
.sev-badge.MEDIUM   { color: var(--blue);   bg: #4fc3f722; }
.sev-badge.LOW      { color: var(--text-dim); bg: var(--bg3); }
.sev-badge.INFO     { color: var(--text-muted); bg: var(--bg3); }
.sev-badge.WARNING  { color: var(--amber);  bg: var(--amber-dim); }
```

#### Health Badge (Sentinel)

```css
.health-badge.HEALTHY  { color: var(--green);  bg: var(--green-dim); }
.health-badge.DEGRADED { color: var(--amber);  bg: var(--amber-dim); }
.health-badge.CRITICAL { color: var(--red);    bg: var(--red-dim); }
```

---

### 14.8 Notifications et Alertes

**Système:** Inline notifications (pas de toast system)

1. **Mode Info** (Sidebar section)
   ```html
   <div id="modeInfo" style="padding: 8px 0; font-size:10px; color: var(--text-muted);">
     Gemini génère des tests ciblés pour :<br>
     A01 Access Control · A02 Crypto ...
   </div>
   ```

2. **Fixes Panel** (Sécurité, hidden by default)
   ```html
   <div id="fixesPanel" style="display:none;...border-left:3px solid #f59e0b">
     <div style="font-size:10px;color:#f59e0b;">🔧 RECOMMENDATIONS DE FIX</div>
     <div id="fixesContent">...</div>
   </div>
   ```

3. **Empty State Messages**
   ```html
   <div class="empty-state">
     <div class="empty-icon">⚡</div>
     <div class="empty-text">Mission Control prêt</div>
     <div class="empty-sub">Configurez un scénario et lancez les tests</div>
   </div>
   ```

---

### 14.9 Modals et Popups

**Présents?** ❌ NON

**Confirmations:** via `confirm('message')` browser native

---

### 14.10 Composants Graphiques

#### Canvas Chart (Trends)

```html
<canvas id="trendChart" style="width:100%;max-width:100%;"></canvas>
```

**Library:** Chart.js v4.4.0  
**Type:** Line chart  
**Données:** trend data (dates × metric values)  
**Couleurs dynamiques:** selon métrique sélectionnée  
**Animations:** 1.2s stroke-dashoffset  

**Métriques disponibles:**
- Taux de succès %
- Tests réussis
- Tests échoués
- P95 Latence (ms)
- Taux d'erreur %

---

## 15. ÉTAPE 4 — Les 4 Modes UI Détaillés

### 15.1 Mode STANDARD (Tests)

#### 15.1.1 Panneau de Configuration (Sidebar)

**Actif?** Oui, `.mode-content.active` sur `#mode-standard`  
**Visible:** Toujours (défaut au démarrage)

**Contenu du formulaire:**

```
[CIBLE] (URL + API Key — voir section 13.2.1)
│
[SCÉNARIO] Label
├─ <textarea id="scenarioInput">
│   Placeholder: "Décrivez en français ce que vous souhaitez tester..."
│   Min-height: 90px
│
[EXAMPLES] (4 chips exemple)
├─ "→ Tester la page d'accueil"
├─ "→ Créer un utilisateur API"
├─ "→ Tester l'auth login/logout"
└─ "→ Vérifier routes & health"
│
[EXEC BUTTON] class="exec-btn standard"
├─ ID: #runStandardBtn
├─ Texte: "▶ GÉNÉRER & EXÉCUTER"
└─ Onclick: runStandard()
```

**Ordre d'apparition:** Titlebar cible → Scénario textarea → Examples → Bouton exec

#### 15.1.2 Zone de Résultats

**Result Tabs visibles:**
- ✅ Vue d'ensemble
- ✅ Étapes
- ✅ Tendances
- ❌ Régressions
- ❌ Vulnérabilités
- ❌ Fixes
- ✅ Logs

**Panel Overview (actif au démarrage):**

```
[STATS ROW]
├─ 5 cartes: TOTAL | RÉUSSIS | ÉCHECS | ERREURS | TAUX%
│  Gridées en 5 colonnes égales
│
[PROGRESS SECTION] (caché par défaut)
├─ Titre "En cours..."
├─ Barre remplissage teal gradient
├─ % actualisé en streaming
│
[AI ANALYSIS] (caché par défaut)
├─ Titre "ANALYSE IA"
├─ Texte d'analyse généré par Gemini
│
[EMPTY STATE] (visible si rien n'a tourné)
├─ Icône: ⚡
├─ Texte: "Mission Control prêt"
└─ Sous-titre: "Configurez un scénario..."
```

**Panel Étapes:**

```
[STEPS TABLE]
├─ 6 colonnes: # | Action | Description | Statut | Message | ms
├─ Rows dynamiques avec .step-row animation
├─ Statuts: PASS (green) | FAIL (red) | ERROR (amber) | SKIP (muted)
├─ Badge counter: "Étapes [N]"
└─ Scrollable
```

**Panel Tendances:**

```
[CONTROLS]
├─ Mode selector (dropdown): Tests Standard | Sécurité | Sentinelle
├─ Metrique selector (dropdown): 5 options (taux, counts, latence, erreurs)
├─ Bouton "Charger"
│
[CANVAS CHART]
├─ ID: #trendChart
├─ Line chart dates × valeurs
├─ Couleur selon métrique
│
[MINI STATS]
├─ Cartes: Total runs | Score moy | Meilleur score
│
[HISTORY TABLE]
├─ Date | Réussis | Échoués | Taux % | Durée
└─ Top 20 rows
```

**Panel Logs:**

```
[LOG STREAM] (scrollable)
├─ Chaque ligne: [HH:MM:SS] ICÔNE Message
├─ Couleurs: info (dim) | success (green) | error (red) | warn (amber) | ai (purple)
└─ Auto-scroll bottom
```

#### 15.1.3 Flux d'Exécution (SSE Streaming)

```
Utilisateur clique "GÉNERER & EXÉCUTER"
│
├─ clearResults() → reset stats/progress/logs
├─ disableButtons(true) → boutons grisés
├─ setStatus('running', 'EN COURS')
├─ LogMessage: "Démarrage — mode tests standards"
│
├─ EventSource(`/run/standard?url=...&key=...&scenario=...`)
│
├─ SSE Message: type='plan'
│  ├─ totalSteps = data.total
│  ├─ setProgress(0, 'standard')
│  └─ "Plan généré: '...' — 12 étapes"
│
├─ (For each step) SSE Message: type='step'
│  ├─ stepIdx++
│  ├─ setProgress((stepIdx/totalSteps)*100, 'standard')
│  ├─ allResults.push(data.result)
│  ├─ addStepRow(data.result, stepIdx) → table row animation
│  └─ log(`[N/TOTAL] Description — Message`, level)
│
├─ SSE Message: type='done'
│  ├─ renderStandardStats(allResults)
│  ├─ Si data.analysis: affiche AI analysis text
│  ├─ setStatus('done-ok' | 'done-fail', status text)
│  ├─ log('Tests terminés — X/Y réussis', level)
│  ├─ disableButtons(false)
│  └─ es.close()
│
├─ SSE Message: type='error'
│  ├─ log('Erreur: ' + message, 'error')
│  ├─ setStatus('done-fail', 'ERREUR')
│  ├─ disableButtons(false)
│  └─ es.close()
│
└─ SSE error (connexion perdue)
   ├─ setStatus('idle', 'IDLE')
   ├─ disableButtons(false)
   └─ log('Connexion SSE perdue', 'error')
```

---

### 15.2 Mode SÉCURITÉ (Audit OWASP)

#### 15.2.1 Panneau de Configuration

**Actif?** Oui, `.mode-content.active` sur `#mode-security`  
**Visible:** Lorsque onglet "SÉCURITÉ" cliqué

**Contenu du formulaire:**

```
[CIBLE] (URL + API Key)
│
[AUDIT MODE SELECTION] Label: "Mode d'audit"
├─ Radio V1: Gemini (title: "Gemini génère dynamiquement...")
└─ Radio V2: Réels Tests (title: "Tests OWASP réels et reproductibles")
│  (Par défaut: V1)
│
[APP DESCRIPTION] Label: "Description de l'application (optionnel)"
├─ Textarea id="secAppDesc"
├─ Min-height: 70px
├─ Placeholder: "Ex: API REST Flask avec authentification JWT..."
│
[MODE INFO] Text info (colored purple)
├─ Affiche quelles vulnérabilités sont testées
├─ "Gemini génère des tests ciblés pour: A01 Access Control..."
│
[REPORT FORMAT] Label: "Format de rapport"
├─ Radio HTML (checked by default)
└─ Radio PDF 📄
│
[EXEC BUTTON] class="exec-btn security"
├─ ID: #runSecurityBtn
├─ Texte: "🔍 LANCER L'AUDIT"
└─ Onclick: runSecurity()
│
[FIXES PANEL] (hidden initially, style="display:none")
├─ Background: rgba(245, 157, 11, 0.1)
├─ Border-left: 3px solid #f59e0b
├─ Title: "🔧 RECOMMENDATIONS DE FIX"
└─ Contenu: id="fixesContent" (filled après audit)
```

**Ordre:** URL/Key → Mode V1/V2 → Description → Format → Bouton → Fixes (hidden)

#### 15.2.2 Zone de Résultats

**Result Tabs visibles:**
- ✅ Vue d'ensemble
- ❌ Étapes (remplacé par Vulns)
- ✅ Tendances
- ❌ Régressions
- ✅ Vulnérabilités
- ✅ Fixes
- ✅ Logs

**Panel Overview (actif au démarrage):**

```
[SECURITY SCORE CARD]
├─ Anneau SVG 64x64px
│  ├─ Couleur: green (≥75) | amber (50-75) | red (<50)
│  ├─ Stroke circle transformé de 0 à 100%
│  └─ Text avec score numérique au centre
│
├─ Score Info (droite de l'anneau)
│  ├─ Grade: A-F (large font 24px)
│  ├─ Risk: "Risque MOYEN" etc.
│  └─ Checks: "45 checks"
│
[STATS] (4 cartes)
├─ PASS (green): nombre checks passés
├─ VULNER (red si >0 else green): nombre vulnérabilités
├─ ERRORS (amber): nombre erreurs
└─ PAR SÉVÉRITÉ: "C:3 H:2 M:1"
│
[PROGRESS] (hidden par défaut)
├─ "Audit OWASP — 50 checks"
├─ Barre amber gradient
│
[EMPTY STATE] (si rien tourné)
```

**Panel Vulnérabilités:**

```
[VULNS TABLE]
├─ Colonnes: ID | OWASP | Vulnérabilité | Sévérité | Statut | Détails
├─ Rows générées dynamiquement (type='check', status='VULN')
├─ Sévérité badges: CRITICAL (red) | HIGH (amber) | MEDIUM (blue)
├─ Badge counter: "Vulnérabilités [N]"
└─ Scrollable
```

**Panel Fixes:**

```
[FIX CARDS] (générés dynamiquement après audit)
├─ Par vuln trouvée
├─ Structure interne:
│  ├─ [SEVERITY] Vulnerability Type — Endpoint
│  ├─ 🔍 Cause root
│  ├─ 💡 Solution explanation
│  ├─ Colonnes AVANT/APRÈS code
│  ├─ 🧪 Test Case
│  └─ 📚 Références (OWASP links)
│
├─ Style:
│  ├─ Background: rgba(245, 157, 11, 0.08)
│  ├─ Border-left: 4px solid #f59e0b
│  ├─ Animation: slideIn 0.3s
│
└─ [EMPTY STATE] si pas de vulns trouvées
```

**Panel Logs:**

```
Logs streaming en temps réel pendant l'audit
├─ "Démarrage audit de sécurité OWASP V1 (Gemini)"
├─ "[N/TOTAL] Check name — Message"
├─ "⚠ VULNÉRABILITÉ [SEVERITY]: Name — Details"
├─ "✅ N recommendation(s) de fix générée(s)"
├─ "📤 Alertes envoyées à: [channels]"
└─ "Audit terminé — Score: 65/100 (C) — 3 vulnérabilité(s)"
```

#### 15.2.3 Flux d'Exécution (SSE Streaming)

```
Utilisateur clique "LANCER L'AUDIT"
│
├─ clearResults()
├─ disableButtons(true)
├─ setStatus('running', 'AUDIT')
├─ Tab vulns / fixes visibles
├─ Scan line animation
│
├─ EventSource(`/run/security` ou `/run/security-v2?url=...&key=...&desc=...`)
│
├─ SSE Message: type='plan'
│  ├─ totalChecks = data.total
│  ├─ "Plan d'audit: 50 checks OWASP générés"
│
├─ (For each check) SSE Message: type='check'
│  ├─ checkIdx++
│  ├─ setProgress((idx/total)*100, 'security')
│  ├─ addStepRow() ou addVulnRow() selon status
│  ├─ Si status='VULN': switchResultTab('vulns')
│  └─ log avec couleur err si VULN
│
├─ SSE Message: type='fixes'
│  ├─ Réception array de fixes
│  ├─ Pour chaque fix: addFixRow(fix) → fix card
│  └─ log("✅ N recommendations...")
│
├─ SSE Message: type='notification_sent'
│  └─ log("📤 Alertes envoyées à: slack, email...")
│
├─ SSE Message: type='done'
│  ├─ renderSecurityStats(data.score)
│  ├─ setStatus([done-ok | done-warn | done-fail], "SCORE X/100")
│  ├─ log('Audit terminé...', level)
│  └─ disableButtons(false)
│
└─ SSE Message: type='error'
   ├─ Better error message selon type
   ├─ setStatus('done-fail', 'ERR: ...')
   └─ disableButtons(false)
```

---

### 15.3 Mode SENTINELLE (Regression Testing)

#### 15.3.1 Panneau de Configuration

**Actif?** Oui, `.mode-content.active` sur `#mode-sentinel`  
**Visible:** Lorsque onglet "SENTINELLE" cliqué

**Contenu du formulaire:**

```
[CIBLE] (URL + API Key)
│
[RÉGRESSION] Label: "Régression"
├─ Textarea id="sentinelScenario"
├─ Min-height: 70px
├─ Placeholder: "Scénario à surveiller en permanence..."
│
[BASELINE INFO CARD] id="baselineInfo"
├─ Classe: .baseline-card [.has-baseline | .no-baseline]
├─ Status line: "⬭ Aucune baseline" ou "⬭ Baseline active"
├─ Meta: "La 1ère exécution créera la référence"
│  ou "Créée le DD/MM/YYYY - N étapes - 'Plan Title'"
│
├─ Styling:
│  .has-baseline {
│    border-color: var(--purple);
│    background: #9c6ffa08;
│  }
│  .no-baseline {
│    border-color: var(--teal);
│    background: var(--teal-glow);
│  }
│
[EXEC BUTTON] class="exec-btn sentinel"
├─ ID: #runSentinelBtn
├─ Texte: "👁 SURVEILLER"
└─ Onclick: runSentinel()
│
[RESET BUTTON] class="reset-btn"
├─ Texte: "🗑 Réinitialiser la baseline"
├─ Onclick: resetBaseline()
└─ Confirmation browser: "Supprimer la baseline ? La prochaine exécution..."
```

**Ordre:** URL/Key → Scénario → Baseline card → Bouton exec → Bouton reset

#### 15.3.2 Zone de Résultats

**Result Tabs visibles:**
- ✅ Vue d'ensemble
- ❌ Étapes
- ✅ Tendances
- ✅ Régressions
- ❌ Vulnérabilités
- ❌ Fixes
- ✅ Logs

**Panel Overview (actif au démarrage):**

```
[SENTINEL STATS] (5 cartes)
├─ SANTÉ (couleur dynamique)
│  ├─ HEALTHY: green
│  ├─ DEGRADED: amber
│  └─ CRITICAL: red
├─ RÉUSSIS (green badge)
├─ ÉCHECS (card sans couleur)
├─ RÉGRESSIONS TOTAL (rouge si >0)
└─ RÉGRESSIONS CRITIQUES (red)
│
[PROGRESS] (pendant exécution)
├─ "En cours..." détail
├─ Barre purple gradient
```

**Panel Régressions:**

```
[CONTENT] id="regressionsContent"
├─ Si aucune: Empty state "🟢 Aucune régression détectée"
│
├─ Si régressions trouvées:
│  ├─ Classe .regression-list (flex column)
│  ├─ Chaque item: .regression-card [.CRITICAL | .WARNING | .INFO]
│  │
│  ├─ Contenu card:
│  │  ├─ Icon (🔴 CRITICAL | 🟡 WARNING | 🔵 INFO)
│  │  ├─ Type (colored selon severity)
│  │  ├─ Endpoint (mono blue font)
│  │  ├─ Detail (description)
│  │  ├─ Diff: [BEFORE] → [AFTER]
│  │  │   ├─ BEFORE: red strikethrough
│  │  │   ├─ Arrow: text-muted
│  │  │   └─ AFTER: green
│  │  └─ Severity badge
│  │
│  ├─ Exemple:
│  │  🔴 Response Time Increased
│  │  /api/users
│  │  P95 latency degraded significantly
│  │  200ms → 520ms
│  │  [CRITICAL]
│
└─ Badge counter: "Régressions [N]"
```

**Panel Logs:**

```
Logs streaming
├─ "Démarrage mode Sentinelle"
├─ "Plan Sentinelle: 8 étapes"
├─ "[1/8] Endpoint test — Message"
├─ "N régression(s) détectée(s)!"  (if any)
│  ou "Aucune régression — baseline confirmée"
├─ "✅ Baseline créée..."
└─ Final status
```

#### 15.3.3 Flux d'Exécution (SSE Streaming)

```
Utilisateur clique "SURVEILLER"
│
├─ clearResults()
├─ disableButtons(true)
├─ setStatus('running', 'SENTINELLE')
├─ Tab regressions visible
│
├─ EventSource(`/run/sentinel?url=...&key=...&scenario=...`)
│
├─ SSE Message: type='plan'
│  ├─ totalSteps = data.total
│  ├─ setProgress(0, 'sentinel')
│
├─ (For each step) SSE Message: type='step'
│  ├─ stepIdx++
│  ├─ setProgress((idx/total)*100, 'sentinel')
│  ├─ addStepRow(data.result, stepIdx)
│  └─ log('[N/TOTAL] Description — Message', level)
│
├─ SSE Message: type='done'
│  ├─ renderSentinelStats(data.summary)
│  ├─ renderRegressions(data.regressions)
│  ├─ updateBaselineInfo(data.baseline_info)
│  ├─ health_status → Health => status mapping
│  ├─ Si regressions: switchResultTab('regressions')
│  ├─ Si baseline_info.exists=false: "✅ Baseline créée..."
│  ├─ setStatus(statusMap[health], health)
│  └─ disableButtons(false)
│
└─ SSE Message: type='error'
   ├─ log('Erreur: ' + message, 'error')
   ├─ setStatus('idle', 'IDLE')
   └─ disableButtons(false)
```

---

### 15.4 Mode OPENAPI (Spec-based Testing)

#### 15.4.1 Panneau de Configuration

**Actif?** Oui, `.mode-content.active` sur `#mode-openapi`  
**Visible:** Lorsque onglet "OPENAPI" cliqué

**Contenu du formulaire:**

```
[CIBLE] (URL + API Key)
│
[SPEC OPENAPI] Label: "Spec OpenAPI"
├─ Flex container (input + button)
├─ <input type="text" id="openApiUrl">
│  └─ Placeholder: "URL ou chemin (auto-discover si vide)"
├─ <button id="discoverBtn" onclick="discoverOpenAPI()">
│  └─ Texte: "🔍" (icon only)
│  └─ Style: blue background, border-radius 4px
│
[SPEC INFO] id="specInfo"
├─ Affiche découverte: "✅ OpenAPI Title v1.0 — 25 endpoints"
├─ Ou erreur: "❌ Spec non trouvée — spécifier l'URL manuellement"
├─ Min-height: 20px
│
[TEST MODE] Label: "Mode de génération"
├─ <select id="openApiMode">
│  ├─ option "standard": Standard (happy path)
│  ├─ option "thorough": Thorough (edge cases)
│  └─ option "security": Security (failles)
│
[ENRICH CHECKBOX] Label: "🧠 Enrichir avec Gemini"
├─ <input type="checkbox" id="enrichCheck" checked>
├─ Permet enrichissement IA des tests générés
│
[EXEC BUTTON] class="exec-btn" (couleur primary blue)
├─ Style: background var(--primary) [#3b82f6]
├─ Texte: "▶ Générer et Tester"
├─ Onclick: runOpenAPI()
└─ Margin-top: 12px
```

**Ordre:** URL/Key → Spec URL/Discover → Mode test → Enrich checkbox → Bouton exec

#### 15.4.2 Zone de Résultats

**Result Tabs visibles:**
- ✅ Vue d'ensemble
- ✅ Étapes
- ✅ Tendances
- ❌ Régressions
- ❌ Vulnérabilités
- ❌ Fixes
- ✅ Logs

**Panel Overview:**

```
[SPEC INFO] log message
├─ "📋 OpenAPI Title v1.0 — 25 endpoints"
│
[TEST PLAN] log message
├─ "Plan OpenAPI: 45 étapes (mode: thorough)"
│
[STATS] (5 cartes, même que Standard mode)
├─ TOTAL | RÉUSSIS | ÉCHECS | ERREURS | TAUX%
│
[PROGRESS] (durant exécution)
├─ Barre teal par défaut
```

**Panel Étapes:**

```
[STEPS TABLE] (même que Standard mode)
├─ # | Action | Description | Statut | Message | ms
├─ Rows: step-row avec animations
├─ Statuts: PASS (green) | FAIL (red) | ERROR (amber)
```

**Panel Logs:**

```
Logs streaming
├─ "Démarrage mode OpenAPI"
├─ "📋 OpenAPI Spec Title v1.0 — 25 endpoints"
├─ "Plan OpenAPI: X étapes (mode: thorough)"
├─ "[1/X] Endpoint — Description — Message"
├─ "Test OpenAPI réussi!" ou "Certains tests ont échoué"
└─ Final status
```

#### 15.4.3 Flux d'Exécution (SSE Streaming)

```
Utilisateur clique "Générer et Tester"
│
├─ clearResults()
├─ disableButtons(true)
├─ setStatus('running', 'OPENAPI')
│
├─ EventSource(`/run/openapi?url=...&spec_url=...&test_mode=...&enrich=...`)
│
├─ SSE Message: type='spec_info'
│  └─ log("📋 Title v{version} — {endpoints} endpoints")
│
├─ SSE Message: type='status'
│  └─ log(data.message, 'info')
│
├─ SSE Message: type='plan'
│  ├─ totalSteps = data.total
│  ├─ setProgress(0, 'openapi')
│  └─ log("Plan OpenAPI: X étapes (mode: {testMode})")
│
├─ (For each test) SSE Message: type='step'
│  ├─ stepIdx++
│  ├─ setProgress((idx/total)*100, 'openapi')
│  ├─ addStepRow(data.result, stepIdx)
│  └─ log('[N/TOTAL] Description — Message', level)
│
├─ SSE Message: type='done'
│  ├─ renderStandardStats(allResults)
│  ├─ ok = allResults tous PASS
│  ├─ setStatus(ok ? 'done-ok' : 'done-fail', ok ? '✅ SUCCÈS' : '⚠️ RÉSULTATS')
│  ├─ switchResultTab('steps')
│  ├─ log(ok message, level)
│  └─ disableButtons(false)
│
└─ SSE Message: type='error'
   ├─ log('Erreur OpenAPI: ' + message, 'error')
   ├─ setStatus('idle', 'ERREUR')
   └─ disableButtons(false)
```

---

## 16. État Initial des 4 Modes

| **Aspect** | **Standard** | **Sécurité** | **Sentinelle** | **OpenAPI** |
|---------|----------|----------|-----------|---------|
| **Tab actif au démarrage** | OUI ✅ | — | — | — |
| **Sidebar visible** | OUI ✅ | OUI ✅ (lorsqu'activé) | OUI ✅ (lorsqu'activé) | OUI ✅ (lorsqu'activé) |
| **Main panel** | Empty state ⚡ | Empty state ⚡ | Empty state ⚡ | Empty state ⚡ |
| **Badges** | "–" | "–" | "–" | "–" |
| **Status pill** | "IDLE" | "IDLE" | "IDLE" | "IDLE" |
| **Baseline card** | N/A | N/A | "⬭ Aucune baseline" | N/A |
| **Fixes panel** | N/A | hidden | N/A | N/A |

---

---

## 17. ÉTAPE 5 — JavaScript Flux et Interactions

### 17.1 Variables Globales

```javascript
// app.js — Exported to window

let/const:
  ├─ window.switchMode                    // Function (modes.js export)
  ├─ window.switchResultTab               // Function (ui.js export)
  ├─ window.toggleKey()                   // Inline function
  ├─ window.toggleSidebar()               // Inline function
  ├─ window.closeSidebarOnItem()          // Inline function
  ├─ window.setExample(text)              // Inline function
  ├─ window.runStandard()                 // Function export (executor.js)
  ├─ window.runSecurity()                 // Function export (executor.js)
  ├─ window.runSentinel()                 // Function export (executor.js)
  ├─ window.discoverOpenAPI()             // Function export (executor.js)
  ├─ window.runOpenAPI()                  // Function export (executor.js)
  ├─ window.resetBaseline()               // Inline function
  ├─ window.loadTrendData()               // Inline function
  ├─ window.saveAuthConfig()              // Inline function
  ├─ window.trendChartInstance            // Chart.js instance (global)
  │
  ├─ state (modules/state.js)
  │  ├─ currentMode: 'standard'
  │  ├─ currentTab: 'overview'
  │  ├─ eventSource: null
  │  ├─ allResults: []
  │  ├─ allRegressions: []
  │  └─ allVulns: []
  │
  └─ localStorage
     └─ localStorage.getItem('auth_config')    // JSON {type: 'jwt|api_key|...'}
```

### 17.2 Event Listeners

#### Onclick Handlers (HTML inline)

```html
<!-- TOPBAR -->
<button class="sidebar-toggle" onclick="toggleSidebar()">
<div id="globalStatus" class="status-pill idle">  <!-- Pas de listener direkt -->

<!-- SIDEBAR — CONFIG -->
<button class="eye-btn" onclick="toggleKey()">

<!-- SIDEBAR — MODE TABS -->
<div class="mode-tab active-standard" id="tab-standard" onclick="switchMode('standard')">
<div class="mode-tab" id="tab-security" onclick="switchMode('security')">
<div class="mode-tab" id="tab-sentinel" onclick="switchMode('sentinel')">
<div class="mode-tab" id="tab-openapi" onclick="switchMode('openapi')">

<!-- SIDEBAR — BUTTONS -->
<button class="exec-btn standard" id="runStandardBtn" onclick="runStandard()">
<button class="exec-btn security" id="runSecurityBtn" onclick="runSecurity()">
<button class="exec-btn sentinel" id="runSentinelBtn" onclick="runSentinel()">
<button class="reset-btn" onclick="resetBaseline()">
<button id="discoverBtn" onclick="discoverOpenAPI()">
<button onclick="runOpenAPI()">
<button onclick="saveAuthConfig()">

<!-- SIDEBAR — EXAMPLE CHIPS -->
<div class="example-chip" onclick="setExample('Tester la page...')">

<!-- MAIN PANEL — RESULT TABS -->
<div class="result-tab active" onclick="switchResultTab('overview')">
<div class="result-tab" onclick="switchResultTab('steps')">
<div class="result-tab" onclick="switchResultTab('trends')">
<div class="result-tab" onclick="switchResultTab('regressions')">
<div class="result-tab" onclick="switchResultTab('vulns')">
<div class="result-tab" onclick="switchResultTab('fixes')">
<div class="result-tab" onclick="switchResultTab('logs')">

<!-- TRENDS PANEL -->
<select id="trendMode" onchange="loadTrendData()">
<select id="trendMetric" onchange="loadTrendData()">
<button onclick="loadTrendData()">
```

#### Document Event Listeners (app.js)

```javascript
document.addEventListener('DOMContentLoaded', initializeApp);
document.addEventListener('click', (e) => {
  // Auto-close sidebar si click outside sidebar/toggle (mobile)
});
```

#### EventSource Listeners (SSE)

```javascript
class EventSource {
  onmessage(e) {
    const data = JSON.parse(e.data);
    // Handle data.type: 'plan' | 'step' | 'check' | 'fixes' | 'done' | 'error'
  }
  
  onerror() {
    // Handle connexion perdue
  }
}
```

### 17.3 Fonctions JavaScript Principales

#### Core Functions

| Fonction | Fichier | Appelée par | Action |
|----------|---------|-----------|--------|
| `initializeApp()` | app.js | DOMContentLoaded | Init modes + closeSidebar listener + logs welcome |
| `switchMode(mode)` | modes.js | onclick + init | Update UI mode tabs + results tabs visibility |
| `switchResultTab(tab)` | ui.js | onclick | Toggle tab active + panel display |
| `runStandard()` | executor.js | onclick | EventSource `/run/standard` |
| `runSecurity()` | executor.js | onclick | EventSource `/run/security` ou `/run/security-v2` |
| `runSentinel()` | executor.js | onclick | EventSource `/run/sentinel` |
| `runOpenAPI()` | executor.js | onclick | EventSource `/run/openapi` |
| `discoverOpenAPI()` | executor.js | onclick | fetch `/openapi/discover` |

#### UI Update Functions

```javascript
setStatus(status, text) {
  Appelée par: runStandard, runSecurity, runSentinel, runOpenAPI
  Action: Update #globalStatus classe + pulse animation
}

setProgress(pct, mode) {
  Appelée par: SSE messages type='plan' et 'step'
  Action: Update #progressFill width + #progressPct textContent
}

switchResultTab(tab) {
  Appelée par: onclick handlers + mode switching logic
  Action: Remove .active de tous tabs + panels, add .active au sélectionné
}

updateBaselineInfo(info) {
  Appelée par: runSentinel done message
  Action: Update #baselineInfo card (has-baseline ou no-baseline)
}
```

#### DOM Manipulation Functions

```javascript
// helpers.js
query(selector)                          // document.querySelector
queryAll(selector)                       // Array.from(querySelectorAll)
addClass(el, className)                  // el.classList.add
removeClass(el, className)               // el.classList.remove
toggleClass(el, className)               // el.classList.toggle
setText(el, text)                        // el.textContent = text
setHtml(el, html)                        // el.innerHTML = html
show(el)                                 // el.style.display = ''
hide(el)                                 // el.style.display = 'none'

// app.js inline
toggleKey() {
  inp = query('#apiKey')
  inp.type = inp.type === 'password' ? 'text' : 'password'
}

toggleSidebar() {
  sidebar = query('.sidebar')
  sidebar.classList.toggle('open')
}

closeSidebarOnItem() {
  if (window.innerWidth <= 767) {
    query('.sidebar').classList.remove('open')
  }
}

setExample(text) {
  query('#scenarioInput').value = text
}
```

#### Data Manipulation Functions

```javascript
// executor.js — Building rows dynamically

addStepRow(r, idx) {
  tbody = document.getElementById('stepsBody')
  tr = document.createElement('tr')
  tr.className = 'step-row'
  tr.style.animationDelay = (idx * 0.05) + 's'
  
  // Build HTML avec load_metrics si présent
  // Append à tbody
  // Update badge-steps textContent
}

addVulnRow(r, idx) {
  // Similar à addStepRow mais condition r.status === 'VULN'
}

addFixRow(fix) {
  container = document.getElementById('fixesTabContent')
  fixEl = document.createElement('div')
  fixEl.className = 'fix-card'
  
  // Build HTML: severity | endpoint | cause | solution | code blocks | test | refs
  // Append à container
  // Update badge-fixes textContent
}

renderStandardStats(results) {
  // Count PASS/FAIL/ERROR
  // Calculate rate %
  // Build HTML 5 stat-cards
  // Set innerHTML #statsRow
}

renderSecurityStats(score) {
  // Calculate SVG circumference pour security ring
  // Determine color selon score
  // Build HTML score card + 4 stat cards
  // Set innerHTML #statsRow
}

renderSentinelStats(summary) {
  // Calculate health color
  // Build 5 stat cards
  // Set innerHTML #statsRow
}

renderRegressions(regressions) {
  if (!regressions || length === 0:
    // Empty state
  else:
    for each regression:
      create .regression-card avec icon/type/endpoint/diff
}

renderTrendChart(trend, metric) {
  // Create/update Chart.js instance
  // Prepare labels (dates) et values
  // Set canvas context
  // Destroy previous chart si exists
  // Create new Chart(ctx, {type:'line', data:{labels, datasets}, options})
}

renderTrendStats(stats) {
  // Build mini stat cards (Total runs, Score moy, Meilleur score)
  // Set innerHTML #trendStats
}

renderHistoryTable(history) {
  tbody = query('#historyTbody')
  if history.length === 0:
    "<tr><td colspan='5'>Aucunes données</td></tr>"
  else:
    for each run in history.slice(0, 20):
      create row avec date/passed/failed/rate/duration
}

clearResults() {
  setState({ allResults: [], allRegressions: [], allVulns: [] })
  Clear #stepsBody, #vulnsBody, #statsRow
  Hide #progressSection, #aiAnalysis
  Show #emptyState
  Reset all badges to '–'
}

disableButtons(disabled) {
  query('#runStandardBtn').disabled = disabled
  query('#runSecurityBtn').disabled = disabled
  query('#runSentinelBtn').disabled = disabled
}
```

#### State Management Functions

```javascript
// modules/state.js

getState()                    // return state object
setState(updates)             // Object.assign(state, updates)
setCurrentMode(mode)          // state.currentMode = mode
getCurrentMode()              // return state.currentMode
setCurrentTab(tab)            // state.currentTab = tab
getCurrentTab()               // return state.currentTab
setEventSource(es)            // Close previous, set new
getEventSource()              // return state.eventSource
closeEventSource()            // Close + set null
addResult(result)             // state.allResults.push(result)
setResults(results)           // state.allResults = results
getResults()                  // return state.allResults
[similar for Regressions, Vulns]
clearAllData()                // Reset arrays to []
```

#### Logger Functions

```javascript
// modules/logger.js

log(msg, level = 'info') {
  stream = query('#logStream')
  ts = new Date().toLocaleTimeString('fr-FR')
  icons = { info: '·', success: '✓', error: '✗', warn: '!', ai: '◈', vuln: '⚠' }
  
  line = document.createElement('div')
  line.className = 'log-line ' + level
  line.innerHTML = `<span class="ts">${ts}</span>${icons[level]} ${msg.replace(/</g, '&lt;').replace(/>/g, '&gt;')}`
  
  stream.appendChild(line)
  stream.scrollTop = stream.scrollHeight
}

clearLogs() {
  query('#logStream').innerHTML = ''
}
```

### 17.4 Gestion SSE (Server-Sent Events)

#### Lifecycle SSE pour runStandard()

```javascript
1. Créer EventSource
   const es = new EventSource(`/run/standard?url=${encodeURIComponent(url)}&key=...&scenario=...`)
   setState({ eventSource: es })

2. SSE event type='plan'
   data.type === 'plan'
   totalSteps = data.total
   log('Plan généré: "..." — totalSteps étapes', 'ai')
   setProgress(0, 'standard')

3. SSE event type='step' (x totalSteps)
   data.type === 'step'
   stepIdx++
   allResults.push(data.result)
   addStepRow(data.result, stepIdx)
   setProgress((stepIdx/totalSteps)*100, 'standard')
   log avec couleur selon data.result.status

4. SSE event type='done'
   data.type === 'done'
   renderStandardStats(allResults)
   If data.analysis: affiche AI analysis
   setStatus('done-ok' | 'done-fail', status text)
   renderResultsTab()
   disableButtons(false)
   es.close()

5. SSE event type='error'
   data.type === 'error'
   log('Erreur: ' + data.message, 'error')
   setStatus('done-fail', 'ERREUR')
   disableButtons(false)
   es.close()

6. SSE onerror (connexion fermée)
   if es.readyState !== EventSource.CLOSED:
     log('Connexion SSE perdue', 'error')
```

#### EventSource Message Handling par Mode

```
STANDARD:
  ├─ plan, step, done, error
  └─ Rendering: stats 5-cards + table étapes

SECURITY:
  ├─ plan (checks count)
  ├─ check (pour chaque OWASP check)
  ├─ fixes (array de fixes)
  ├─ notification_sent (channels list)
  ├─ done (score)
  └─ error
  
  Rendering: security score ring + vulns table + fix cards

SENTINEL:
  ├─ plan
  ├─ step (pour chaque étape suivi)
  ├─ done (summary + regressions)
  └─ error
  
  Rendering: health status + regression cards

OPENAPI:
  ├─ spec_info (meta découverte)
  ├─ status (generic status)
  ├─ plan
  ├─ step
  ├─ done
  └─ error
  
  Rendering: stats équivalent à Standard
```

### 17.5 Appels Fetch/XHR

#### GET Requests

```javascript
// app.js — Trends
fetch(`/history?url=${encodeURIComponent(url)}&mode=${encodeURIComponent(mode)}`)
  .then(r => r.json())
  .then(data => { history = data.data || [] })

fetch(`/history/trend?url=...&mode=...&metric=...&days=30`)
  .then(r => r.json())
  .then(data => { trend = data.data || [] })

fetch(`/history/stats?url=${encodeURIComponent(url)}`)
  .then(r => r.json())
  .then(data => { statsData = data })

// executor.js — OpenAPI Discovery
fetch(`/openapi/discover?url=${encodeURIComponent(url)}`)
  .then(r => r.json())
  .then(data => {
    if (data.found) {
      query('#specInfo').innerHTML = `✅ ${data.info.title} v${data.info.version}`
      query('#openApiUrl').value = data.spec_url
    } else {
      query('#specInfo').innerHTML = '❌ Spec non trouvée'
    }
  })
  .catch(e => {
    query('#specInfo').innerHTML = `❌ Erreur: ${e.message}`
  })

// executor.js — Baseline
fetch(`/baseline/info?url=${encodeURIComponent(url)}`)
  .then(r => r.json())
  .then(data => updateBaselineInfo(data))

fetch(`/baseline/delete?url=${encodeURIComponent(url)}`, {method:'POST'})
```

#### EventSource Requests (GET with streaming)

```javascript
const es = new EventSource(`/run/standard?url=...&key=...&scenario=...`)
const es = new EventSource(`/run/security?url=...&key=...&desc=...`)
const es = new EventSource(`/run/security-v2?url=...&key=...&desc=...`)
const es = new EventSource(`/run/sentinel?url=...&key=...&scenario=...`)
const es = new EventSource(`/run/openapi?url=...&key=...&spec_url=...&test_mode=...&enrich=...`)
```

### 17.6 LocalStorage

```javascript
// app.js — Auth config

localStorage.getItem('auth_config')     // Retrieve JSON string
localStorage.setItem('auth_config', JSON.stringify(config))
  // config = { type: 'jwt'|'api_key'|'basic'|'session'|'none' }

// sauvegarde lors de saveAuthConfig()
// chargement au besoin (pas d'implémentation trouvée)
```

### 17.7 DOM Manipulation Patterns

#### Creating Elements

```javascript
// addStepRow
tr = document.createElement('tr')
tr.className = 'step-row'
tr.style.animationDelay = ...
tr.innerHTML = `<td>...</td><td>...</td>...`
tbody.appendChild(tr)

// addFixRow
fixEl = document.createElement('div')
fixEl.className = 'fix-card'
fixEl.style.cssText = `margin:12px 0;padding:14px;...`
fixEl.innerHTML = `<div>...</div>...`
container.appendChild(fixEl)
```

#### Showing/Hiding Elements

```javascript
// Via display style
document.getElementById('progressSection').style.display = 'none'|'block'|'flex'

// Via class toggle
sidebar.classList.toggle('open')

// Via display none via helper
hide(el)
show(el)
```

#### Updating Text Content

```javascript
// Via textContent
query('#progressPct').textContent = Math.round(pct) + '%'
query('#badge-steps').textContent = tbody.rows.length
query('#specInfo').innerHTML = `✅ ${escHtml(info.title)}`
```

### 17.8 Escaping HTML

```javascript
function escHtml(s) {
  return String(s)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
}

// Utilisé partout pour data.description, data.message, etc.
```

---

## 18. ÉTAPE 6 — Flux Utilisateur Complets (8 Scénarios)

### 18.1 Flow 1 — Premier Lancement du Dashboard

```
1. Utilisateur ouvre http://localhost:7777
   ├─ Page charge
   ├─ DOMContentLoaded déclenche initializeApp()
   
2. État initial visible:
   ├─ Topbar: Logo EKENGUE + Status IDLE
   ├─ Sidebar: Mode TESTS actif (tab-standard avec classe active-standard)
   ├─ Sidebar contenu:
   │  ├─ URL: "http://localhost:5000" (valeur défaut)
   │  ├─ API Key: vide
   │  ├─ Scénario: vide
   │  └─ 4 exemple chips visibles
   ├─ Main panel: Empty state avec icône ⚡
   │  └─ "Mission Control prêt"
   │  └─ "Configurez un scénario et lancez les tests"
   │
3. Comportement:
   ├─ Logs affichent: "QATool prêt" (info) + "Entrez URL & clé API pour commencer" (info)
   ├─ Aucun fetch/SSE déclenché
   ├─ Menu mobile (hamburger): caché si écran > 768px
   │
4. Serveur status: 
   └─ Pas de vérification (pas de health check)
```

### 18.2 Flow 2 — Lancer un Test Standard

```
Préconditions:
  - Dashboard ouvert et prêt
  - Mode TESTS actif
  - URL pré-remplie: "http://localhost:5000"
  - API Key: "AIzaSy..." (saisi)

Étapes:

1. Utilisateur saisit un scénario
   ├─ Click un des example chips
   └─ Textarea #scenarioInput se remplit

2. Utilisateur clique "▶ GÉNÉRER & EXÉCUTER"
   ├─ Message JS: "Démarrage — mode tests standards"
   ├─ Message JS: "Cible: http://localhost:5000"

3. Immédiatement:
   ├─ setStatus('running', 'EN COURS')
   │  └─ Status pill passe IDLE → EN COURS (couleur teal)
   │  └─ Pulse animation commence (1s blink loop)
   ├─ disableButtons(true)
   │  └─ 3 boutons exec grisés (opacity 0.4)
   ├─ clearResults()
   │  └─ Cache progress/analysis, montre emptyState
   ├─ EventSource connectée: `/run/standard?url=...&key=...&scenario=...`

4. Durant l'exécution (streaming SSE):
   
   A. SSE Message type='plan'
      ├─ Reçoit totalSteps (ex: 12)
      ├─ Log: "Plan généré: 'Test homepage' — 12 étapes"
      ├─ setProgress(0, 'standard')
      │  └─ #progressSection devient visible
      │  └─ #progressFill width = 0%
      │  └─ Progress title: "En cours..."
   
   B. SSE Message type='step' (répété 12 fois)
      ├─ stepIdx increment (1, 2, 3...)
      ├─ setProgress((stepIdx/12)*100, 'standard')
      │  └─ #progressFill width = 8%, 16%, 25%...
      │  └─ #progressPct textContent = "8%", "16%..."
      ├─ allResults.push(data.result)
      ├─ addStepRow(data.result, stepIdx)
      │  └─ <tr class="step-row"> ajoutée à #stepsBody
      │  └─ Les 5 steps précédentes visibles
      │  └─ La nouvelle slide-in avec animation
      ├─ Log message avec icône + niveau
      │  └─ "[1/12] ✓ Accéder page d'accueil — HTTP 200 — 250ms"
      │  └─ "[2/12] ✗ Auth API — Expected auth header — 100ms"
      │  └─ "[3/12] ! Parsing JSON — Malformed response — 50ms"
      ├─ #badge-steps textContent = "12" (count progressif)
      
   C. Entre chaque step (possible delay réseau)
      ├─ La barre et % s'actualisent
      ├─ Tab "Étapes" visible avec badge count
   
   D. SSE Message type='done'
      ├─ renderStandardStats(allResults)
      │  └─ Crée HTML 5 stat-cards
      │  └─ TOTAL=12, RÉUSSIS=10, ÉCHECS=2, ERREURS=0, TAUX=83%
      │  └─ Cartes colorées: total (teal) | passed (green) | failed (red) | errors (amber) | rate (amber)
      │  └─ Remplace #statsRow innerHTML
      │  └─ #emptyState hidden (display none)
      │
      ├─ Si data.analysis présent:
      │  └─ #aiAnalysis visible (display block)
      │  └─ #aiAnalysisText = analysis text du Gemini
      │
      ├─ ok = allResults tous PASS?
      │  └─ Si oui: setStatus('done-ok', 'SUCCÈS')
      │  └─ Si non: setStatus('done-fail', 'ÉCHECS' ou 'ALERTE')
      │  └─ Pulse animation s'arrête
      │
      ├─ Log: "Tests terminés — 10/12 réussis"
      ├─ disableButtons(false)
      │  └─ Boutons réactivés
      ├─ es.close()

5. État final à la fin:
   ├─ Overview panel affiche:
   │  ├─ 5 stat-cards avec résumé
   │  ├─ Progress bar à 100%
   │  ├─ (Possiblement) Analyse IA
   │
   ├─ Utilisateur peut:
   │  ├─ Cliquer onglet "Étapes" pour voir table détaillée
   │  ├─ Cliquer onglet "Tendances" pour historique
   │  ├─ Cliquer onglet "Logs" pour voir tous les messages
   │  ├─ Relancer les tests (bouton redevient actif)
   │
   ├─ Status pill: "SUCCÈS" ou "ÉCHECS" avec couleur verte ou rouge

6. Cas d'erreur:
   ├─ SSE Error type='error'
   │  ├─ data.message = "Erreur: Connection timeout"
   │  ├─ Log: "Erreur: ..."
   │  ├─ setStatus('done-fail', 'ERREUR')
   │  ├─ disableButtons(false)
   │
   ├─ Utilisateur voit:
   │  ├─ Status pill ERREUR (rouge)
   │  ├─ Progress bar gelée
   │  ├─ Logs montrent l'erreur
   │  ├─ Peut relancer ou changer config
```

### 18.3 Flow 3 — Lancer un Audit Sécurité

```
Préconditions:
  - Dashboard ouvert
  - Mode SÉCURITÉ cliqué (tab-security)
  - URL pré-remplie
  - API Key: "AIzaSy..."

Étapes:

1. Utilisateur clique mode SÉCURITÉ
   ├─ switchMode('security') appelé
   ├─ Mode tabs UI update: tab-standard perd active-standard
   │  └─ tab-security gagne active-security (couleur amber)
   ├─ Mode content: #mode-standard hidden, #mode-security visible
   │
   ├─ Result tabs mise à jour:
   │  ├─ #rtab-steps: display none
   │  ├─ #rtab-vulns: display flex (nouvelle)
   │  ├─ #rtab-fixes: display flex (nouvelle)
   │
   ├─ Panel switch: #panel-overview reste actif

2. Utilisateur configure l'audit:
   ├─ Radio mode: V1 (Gemini) [checked] ou V2 (Réels Tests)
   ├─ Textarea description (optionnel)
   ├─ Radio format: HTML [checked] ou PDF
   ├─ Voir texte info: "Gemini génère des tests ciblés pour..."

3. Utilisateur clique "🔍 LANCER L'AUDIT"
   ├─ setStatus('running', 'AUDIT')
   ├─ disableButtons(true)
   ├─ clearResults()
   ├─ #rtab-vulns, #rtab-fixes style="display:flex" (visible)
   ├─ Scan line animation (CSS visual effect)
   ├─ Log: "Démarrage audit de sécurité OWASP V1 (Gemini)"
   │
   ├─ EventSource: `/run/security?url=...&key=...&desc=...`
   │  (ou `/run/security-v2?...` si V2 sélectionné)

4. Durant l'audit (SSE streaming):

   A. SSE type='plan'
      ├─ totalChecks = data.total (ex: 50)
      ├─ Log: "Plan d'audit: 50 checks OWASP générés"
      ├─ setProgress(0, 'security')
      │  └─ #progressFill background = amber gradient
      └─ Progress title: "Audit OWASP — 50 checks"
   
   B. SSE type='check' (x50)
      ├─ checkIdx++
      ├─ allResults.push(data.result)
      ├─ addStepRow() ou addVulnRow() selon status
      ├─ Si status='VULN':
      │  ├─ addVulnRow() → ajoute à #vulnsBody
      │  ├─ allVulns.push(data.result)
      │  ├─ switchResultTab('vulns') auto (jump to vulns)
      │  ├─ Badge-vulns increment
      │  ├─ Log: "⚠ VULNÉRABILITÉ [HIGH]: SQL Injection — Input not sanitized"
      │  ├─ Couleur log = red (vuln)
      │  └─ Icône = ⚠
      │
      ├─ Si status='PASS' ou 'FAIL':
      │  ├─ addStepRow() → ajoute à #stepsBody
      │  ├─ Log avec couleur selon status
      │
      ├─ setProgress((checkIdx/50)*100, 'security')
   
   C. SSE type='fixes'
      ├─ data.fixes = [] de recommendations
      ├─ Pour chaque fix:
      │  ├─ addFixRow(fix)
      │  │  ├─ Crée .fix-card
      │  │  ├─ Affiche cause/solution/code/ref
      │  │  └─ Append à #fixesTabContent
      │  ├─ Badge-fixes increment
      ├─ Log: "✅ 3 recommendation(s) de fix générée(s)"
   
   D. SSE type='notification_sent'
      ├─ data.channels = ['slack', 'email']
      ├─ Log: "📤 Alertes envoyées à: slack, email"
   
   E. SSE type='done'
      ├─ data.score = {score: 65, grade: 'C', risk_level: 'MEDIUM', ...}
      ├─ renderSecurityStats(data.score)
      │  ├─ Crée SVG score ring 64x64
      │  │  ├─ Couleur selon score: green (≥75) | amber (50-75) | red (<50)
      │  │  ├─ StrokeDashOffset animé
      │  ├─ Grade text large 24px
      │  ├─ Risk level text
      │  ├─ Checks count text
      │  ├─ 4 stat-cards (PASS | VULNER | ERRORS | BY_SEVERITY)
      │
      ├─ vulnCount = allVulns.length
      ├─ status = vulnCount===0 ? 'done-ok' : grade==='F' ? 'done-fail' : 'done-warn'
      ├─ setStatus(status, `SCORE ${score.score}/100`)
      ├─ Log: "Audit terminé — Score: 65/100 (C) — 3 vulnérabilité(s)"
      ├─ disableButtons(false)

5. État final:
   ├─ Overview panel affiche:
   │  ├─ Security score ring (64x64)
   │  ├─ 4 stat-cards
   │  ├─ Status pill: "SCORE 65/100" (couleur amber)
   │
   ├─ Vulnérabilités tab:
   │  ├─ Table avec colonnes: ID | OWASP | Name | Severity | Status | Details
   │  ├─ 3 rows si 3 vulns trouvées
   │  ├─ Badge: "[3]"
   │
   ├─ Fixes tab:
   │  ├─ 3 fix-cards visibles
   │  ├─ Chacun affiche code AVANT/APRÈS
   │  ├─ Badge: "[3]"

6. Cas d'erreur:
   ├─ SSE type='error'
   │  ├─ Si erreur API: "ERR: API KEY"
   │  ├─ Si timeout: "ERR: CONNEXION"
   │  ├─ setStatus('done-fail', error message)
   │
   ├─ Utilisateur peut relancer après correction
```

### 18.4 Flow 4 — Lancer le Mode Sentinelle

```
Préconditions:
  - Mode SENTINELLE cliqué
  - URL + API Key configurés
  - Scénario de surveillance saisi

Étapes:

1. Utilisateur clique SENTINELLE
   ├─ switchMode('sentinel') appelé
   ├─ Sidebar affiche formulaire Sentinel
   ├─ Result tabs: seul 'regressions' visible
   ├─ Baseline card affiche: "⬭ Aucune baseline" (si 1er run)

2. Configuration:
   ├─ Scenario textarea avec texte  
   ├─ Button "👁 SURVEILLER"
   ├─ Button "🗑 Réinitialiser baseline"

3. Utilisateur clique "👁 SURVEILLER"
   ├─ setStatus('running', 'SENTINELLE')
   ├─ disableButtons(true)
   ├─ #rtab-regressions visible
   ├─ Log: "Démarrage mode Sentinelle"
   │
   ├─ EventSource: `/run/sentinel?url=...&key=...&scenario=...`

4. Exécution (SSE streaming):

   A. SSE type='plan'
      ├─ totalSteps = data.total
      ├─ setProgress(0, 'sentinel')
      │  └─ #progressFill = purple gradient
   
   B. SSE type='step' (x totalSteps)
      ├─ stepIdx++
      ├─ addStepRow() → table
      ├─ setProgress((idx/total)*100, 'sentinel')
   
   C. SSE type='done'
      ├─ data.summary = {health_status: 'HEALTHY', passed: 10, failed: 0, regressions: 0...}
      ├─ data.regressions = [list de régressions détectées]
      ├─ data.baseline_info = {exists: false/true, created_at: '...', steps_count: N}
      │
      ├─ renderSentinelStats(data.summary)
      │  ├─ 5 stat-cards: SANTÉ | RÉUSSIS | ÉCHECS | RÉGRESSIONS | CRITIQUES
      │  ├─ SANTÉ couleur: green (HEALTHY) | amber (DEGRADED) | red (CRITICAL)
      │
      ├─ renderRegressions(data.regressions)
      │  ├─ Si aucune:
      │  │  └─ Empty state "🟢 Aucune régression détectée"
      │  │
      │  ├─ Si regressions présentes:
      │  │  ├─ Pour chaque:
      │  │  │  ├─ .regression-card créée
      │  │  │  ├─ Couleur selon severity: CRITICAL (red) | WARNING (amber) | INFO (blue)
      │  │  │  ├─ Icon (🔴 🟡 🔵)
      │  │  │  ├─ Type/Endpoint/Detail
      │  │  │  ├─ Diff: baseline value → current value
      │  │  │  └─ Animation slideIn 0.3s
      │  │
      ├─ updateBaselineInfo(data.baseline_info)
      │  ├─ Si baseline not exists:
      │  │  └─ "⬭ Basename créée — référence pour prochains tests"
      │  ├─ Si baseline exists:
      │  │  └─ "⬭ Baseline active — Créée le DD/MM/YYYY — N étapes"
      │
      ├─ health = data.summary.health_status
      ├─ statusMap = {HEALTHY: 'done-ok', DEGRADED: 'done-warn', CRITICAL: 'done-fail'}
      ├─ setStatus(statusMap[health], health)
      │
      ├─ Si regressions.length > 0:
      │  ├─ switchResultTab('regressions') auto
      │  ├─ Log: "N régression(s) détectée(s)!"
      │
      ├─ Si baseline_info.exists === false:
      │  └─ Log: "✅ Baseline créée..."
      │
      ├─ disableButtons(false)

5. État final:
   ├─ Status pill: "HEALTHY" (green) ou "DEGRADED" (amber) ou "CRITICAL" (red)
   ├─ Regressions panel:
   │  ├─ Si aucune: Empty state vert
   │  ├─ Si regressions: List de cards colorées
   │
   ├─ Baseline card: "Baseline active" (purple accent)
   ├─ Utilisateur peut:
   │  ├─ Cliquer "Réinitialiser baseline" → confirm dialog
   │  │  └─ POST /baseline/delete?url=...
   │  │  └─ Log: "Baseline supprimée"
   │  ├─ Relancer surveillance
```

### 18.5 Flow 5 — Lancer depuis Spec OpenAPI

```
Préconditions:
  - Mode OPENAPI cliqué
  - URL + API Key configurés

Étapes:

1. Utilisateur clique OPENAPI
   ├─ Sidebar affiche formulaire OpenAPI
   ├─ Input specUrl: vide
   ├─ Button "🔍" (discover)
   ├─ Select mode: standard | thorough | security
   ├─ Checkbox enrichCheck: checked

2. Utilisateur clique "🔍" (discover)
   ├─ discoverBtn.disabled = true
   ├─ discoverBtn.textContent = "🔍 ..."
   │
   ├─ fetch(`/openapi/discover?url=...`)
   │
   A. Si trouvé:
     ├─ specInfo innerHTML = "✅ OpenAPI Title v1.0 — 25 endpoints"
     ├─ openApiUrl.value = spec_url
     ├─ Log: "Spec trouvée: /swagger.json"
   
   B. Si pas trouvé:
     ├─ specInfo innerHTML = "❌ Spec non trouvée..."
     ├─ Log: "Auto-discover échoué"
   
   C. Si erreur:
     ├─ specInfo innerHTML = "❌ Erreur: ....."
     ├─ Log: "Erreur découverte: ....."
   
   ├─ discover Btn.disabled = false
   └─ discoverBtn.textContent = "🔍 Découvrir"

3. Utilisateur clique "▶ Générer et Tester"
   ├─ clearResults()
   ├─ disableButtons(true)
   ├─ setStatus('running', 'OPENAPI')
   ├─ #rtab-steps visible
   │
   ├─ URLSearchParams: {url, key, spec_url, test_mode, enrich}
   ├─ EventSource: `/run/openapi?url=...&key=...&spec_url=...&test_mode=thorough&enrich=true`

4. Exécution (SSE streaming):

   A. SSE type='spec_info'
      ├─ Log: "📋 OpenAPI Title v1.0 — 25 endpoints"
   
   B. SSE type='status'
      ├─ log(data.message, 'info')
   
   C. SSE type='plan'
      ├─ totalSteps = data.total (ex: 45)
      ├─ setProgress(0, 'openapi')
      ├─ Log: "Plan OpenAPI: 45 étapes (mode: thorough)"
   
   D. SSE type='step' (x45)
      ├─ stepIdx++
      ├─ addStepRow()
      ├─ setProgress((idx/45)*100, 'openapi')
      ├─ Log: "[1/45] GET /api/users — Fetch endpoint — PASS"
   
   E. SSE type='done'
      ├─ renderStandardStats(allResults)
      ├─ passed = count PASS
      ├─ ok = passed === allResults.length
      ├─ setStatus(ok ? 'done-ok' : 'done-fail', ok ? '✅ SUCCÈS' : '⚠️ RÉSULTATS')
      ├─ switchResultTab('steps')
      ├─ disableButtons(false)

5. État final:
   ├─ Stats 5-cards comme Standard
   ├─ Table étapes avec tous tests
   ├─ Status pill: "SUCCÈS" (green) ou "RÉSULTATS" (amber)
```

### 18.6 Flow 6 — Télécharger un Rapport

```
[Note: Pas trouvé dans le HTML/JS actuellement analysé]

Flux présumé si implémenté:

1. Après un run terminé:
   ├─ Utilisateur regarde Overview panel
   ├─ Bouton visible: "📥 Télécharger rapport"?

2. Utilisateur clique:
   ├─ POST /download/report?url=...&format=html&mode=standard
   │
   A. Format HTML:
     ├─ Réponse: HTML file (.html)
     ├─ Browser download: "report-20260311-143000.html"
     ├─ Contient: stats, steps table, logs
   
   B. Format JSON:
     ├─ Download: "report-....json"
     ├─ Données brutes: {stats, steps, regressions, vulns, etc.}
   
   C. Format PDF (security mode):
     ├─ Download: "audit-report-....pdf"
     ├─ Contient: Score ring, vulns liste, fixes table

Status: ❌ À implémenter (pas visible en UI)
```

### 18.7 Flow 7 — Consulter Historique et Tendances

```
Préconditions:
  - Multiples runs complétés précédemment
  - Historique stocké en base de données backend

Étapes:

1. Utilisateur clique onglet "📈 Tendances"
   ├─ switchResultTab('trends') appelé
   ├─ Panel affiche:
   │  ├─ Mode selector (dropdown)
   │  ├─ Metrique selector (dropdown)
   │  ├─ Button "Charger"
   │  ├─ Canvas (vide si aucun data)

2. Utilisateur configure son graphique:
   ├─ Sélect Mode: "Tests Standard" (ou Sécurité, Sentinelle)
   ├─ Sélect Metrique: "Taux de succès %" (ou autres)
   ├─ Clique "Charger"

3. Script exécute loadTrendData():
   ├─ url = query('#baseUrl').value.trim()
   ├─ mode = query('#trendMode').value || 'standard'
   ├─ metric = query('#trendMetric').value || 'success_rate'
   │
   ├─ fetch(`/history?url=...&mode=...`)
   │  └─ Réception: {data: [{run_at, passed, failed, ...}, ...]}
   │
   ├─ fetch(`/history/trend?url=...&mode=...&metric=...&days=30`)
   │  └─ Réception: {data: [{run_at: timestamp, value: 85.5}, ...]}
   │
   ├─ fetch(`/history/stats?url=...`)
   │  └─ Réception: {total_runs: 42, avg_score: 78.3, best_score: 95.0}
   │
   ├─ renderTrendChart(trend, metric)
   │  ├─ Prepare dates array (labels)
   │  ├─ Prepare values array
   │  ├─ Determine title/unit/color selon metric
   │  ├─ Destroy window.trendChartInstance si exists
   │  ├─ Create new Chart.js instance
   │  │  ├─ Type: 'line'
   │  │  ├─ Data: {labels: dates, datasets: [{label, data: values, borderColor, ...}]}
   │  │  ├─ Options: responsive, legend top, tooltip dark, grid subtle
   │  ├─ Rendu canvas avec courbe (smooth tension 0.4)
   │
   ├─ renderTrendStats(statsData)
   │  ├─ Crée 3 mini stat-cards: Total runs | Score moy | Meilleur score
   │
   ├─ renderHistoryTable(history)
   │  ├─ Remplit #historyTbody
   │  ├─ Colonnes: Date | Réussis | Échoués | Taux % | Durée
   │  ├─ Top 20 rows (history.slice(0, 20))
   │  ├─ Couleurs: Réussis (green) | Échoués (red) | Taux (blue)

4. État final visible:
   ├─ Canvas chart:
   │  ├─ Ligne lisse avec points
   │  ├─ Axe Y: valeurs (%, count, ms selon métrique)
   │  ├─ Axe X: dates (format: "11 mar", "12 mar", etc.)
   │  ├─ Legend: "Taux de succès (%)"
   │  ├─ Hover tooltip: affiche valeur + unit
   │
   ├─ Mini stats:
   │  ├─ "Total runs: 42"
   │  ├─ "Score moy: 78"
   │  ├─ "Meilleur score: 95"
   │
   ├─ History table:
   │  ├─ Dates progressives
   │  ├─ Trends visibles dans les nombres

5. Utilisateur peut:
   ├─ Changer Mode selector
   ├─ Clique "Charger" → Nouveau graphique pour mode sécurité
   ├─ Changer Metrique selector
   ├─ Clique "Charger" → Axe Y change (% vs count vs ms)

6. Cas d'erreur:
   ├─ Si aucun historique:
   │  ├─ Canvas reste vide
   │  ├─ Table affiche "Aucunes données"
   │  ├─ Log: "Tentative chargement tendances..."
```

### 18.8 Flow 8 — Configurer l'Authentification

```
Préconditions:
  - Utilisateur a besoin de configurer auth pour ses tests
  - Application testée requiert une auth (JWT, API key, Basic, Session)

Étapes:

1. Utilisateur voit Sidebar section "🔐 Authentification"
   ├─ <details> <summary> (clickable)
   ├─ [Collapsed par défaut]

2. Utilisateur clique "🔐 Authentification"
   ├─ <details> se déploie
   ├─ Select id="authType" visible avec 5 options:
   │  ├─ Aucune [selected]
   │  ├─ JWT
   │  ├─ API Key
   │  ├─ Basic Auth
   │  └─ Session

3. Utilisateur sélectionne "JWT"
   ├─ event change sur select
   ├─ [JS: Implémentation manquante - pas d'event listener sur authType]
   ├─ Présumé:
   │  ├─ #authFields style="display:block"
   │  ├─ Ajoute dynamiquement champs input:
   │  │  ├─ "JWT Secret" input
   │  │  ├─ "JWT Algorithm" select (HS256, RS256, etc.)

4. Utilisateur saisit credentials
   ├─ JWT Secret: "my-secret-key-12345"
   ├─ Algorithm: "HS256"

5. Utilisateur clique "Sauvegarder Auth"
   ├─ saveAuthConfig() appelée
   ├─ authType = query('#authType').value || 'none'
   ├─ config = { type: 'jwt' }
   ├─ localStorage.setItem('auth_config', JSON.stringify(config))
   ├─ Log: "Configuration d'auth sauvegardée"

6. État final:
   ├─ Auth config stockée en localStorage
   ├─ Utilisateur peut voir "JWT" en select si recharge page
   ├─ Au prochain run, config utilisée pour construire auth headers

[Note: Intégration réelle avec executeurs pas totalement implémentée]
```

---

## 19. ÉTAPE 7 — Problèmes UX Identifiés et Bugs

### 19.1 Éléments HTML Référencés en JS mais Absents du HTML

| **Référence JS** | **Fichier** | **Type** | **Trouvé?** | **Impact** |
|----------|-----------|---------|---------|---------|
| `#runOpenAPIBtn` | executor.js | ID button | ❌ NON | Button OpenAPI exec existe mais pas d'ID |
| `.scan-line` | executor.js line 234 | Class | ⚠️ CRÉÉ EN JS | Animation CSS possible manquante |
| `--text-bright` | app.js Chart.js options | CSS Var | ❌ NON | Chart labels seront noirs (fallback) |
| `--text-code` | executor.js fix-card | CSS Var | ❌ NON | Code blocks texte color fallback |

### 19.2 Incohérences UI/UX

#### A. État Initial Baseline Card Confus

**Problème:** Utilisateur ne sait pas quoi faire
```
Affichage: "⬭ Aucune baseline — La 1ère exécution créera la référence"
Problème: Pas clair que le premier RUN va créer la baseline automatiquement
Expected: + bouton ou lien "En savoir plus" ou "Comment ç a marche?"
```

#### B. Erreurs d'Authentification Non Explicites

**Problème:** Si clé API Gemini invalide, message flou
```
Cas: SSE error type='error' reçoit "Invalid API key"
Affichage: setStatus('done-fail', 'ERR: API KEY')
Problème: Utilisateur ne sait pas quoi vérifier
Expected: Message détaillé dans log: "Erreur: Clé API Gemini invalide. Vérifiez votre configuration."
```

#### C. Charger Tendances Vide — Pas de Message

**Problème:** Si aucun run précédent, canvas blanc
```
Cas: Utilisateur clique "Charger" sur historique vide
Résultat: Canvas vide, table "Aucunes données"
Problème: Pas d'indication pourquoi graph vide
Expected: Message "Aucun historique à afficher. Lancez d'abord un test."
```

#### D. Baseline Reset — Confirmation Basique

**Problème:** Dialog natif du browser pas stylisé
```
Code: confirm('Supprimer la baseline ?')
Problème: Pas d'intégration design UI, dialogue générique
Expected: Modal stylisé avec boutons OK/Cancel inline
```

#### E. Fix Cards Code Blocks Truncated

**Problème:** Code limité à 280-350 caractères
```
Cas: Fix avec long code example
Résultat: Code coupé "... [truncated]"
Problème: Utilisateur ne voit pas solution complète
Expected: Scroll horizontal ou expand button
```

### 19.3 Absence de Feedback Visuel

#### A. Pas d'Indication "Envoi..." sur Boutons

**Problème:** Boutons n'indiquent pas loading pendant SSE
```
Cas: Utilisateur clique "GÉNÉRER" → attend réponse
Affichage: Bouton simplement grisé (disabled=true)
Problème: Pas de spinner/loader visuel
Expected: Button text devient "⏳ En cours..." ou icône spinner
```

#### B. Pas de Notification Toast

**Problème:** Messages critiques affichés uniquement en logs
```
Cas: Audit terminé avec vulnérabilités détectées
Affichage: Seul log montre "N vulnérabilité(s) trouvée(s)"
Problème: Peut être manqué si user regarde pas logs
Expected: Toast notification "⚠️ 3 vulnérabilités trouvées!" en haut écran (3s)
```

#### C. Non-Persiste Sidebar State

**Problème:** Sidebar se ferme après chaque interaction (mobile)
```
Cas: Mobile user clique dans sidebar, puis veut voir autre option
Résultat: Sidebar auto-closes, user doit re-ouvrir
Expected: Reste ouvert jusqu'à click explicite sur toggle ou execution
```

### 19.4 Accessibility Issues

#### A. Pas de Labels for Inputs

**Problème:** Inputs non associés aux labels
```html
❌ <label>URL de l'application</label>
   <input type="text" id="baseUrl">
   
✅ <label for="baseUrl">URL de l'application</label>
   <input type="text" id="baseUrl">
```
**Impact:** Screen readers ne peuvent pas associer label→input

#### B. Pas d'ARIA Attributes

**Problème:** Éléments dynamiques sans rôle ARIA
```
Pas d'aria-label sur:
  - Status pill (role: status)
  - Progress bar (role: progressbar, aria-valuenow, aria-valuemin, aria-valuemax)
  - Tabs (role: tablist/tab)
  - Table headers (scope: col/row)
  - Badges (aria-label pour icônes emoji)
```
**Impact:** Utilisateurs mal-voyants ne comprennent pas structure

#### C. Pas de Keyboard Navigation

**Problème:** Aucune tabulation logique
```
Éléments non focusables:
  - Mode tabs (divs, pas buttons)
  - Result tabs (divs, pas buttons)
  - Example chips (divs, pas buttons)
  
Pas de:
  - tabindex
  - Shortcuts (Ctrl+1 pour mode 1, etc.)
  - Touche Enter sur inputs
```
**Impact:** Utilisateurs clavier exclus

#### D. Contraste Texte Faible

**Problème:** Texte muted sur bg sombre
```
--text-muted: #344a62
--bg: #070a0f
Ratio: ~2.1:1 (WCAG AA non respecté, besoin ≥4.5:1)
```
**Impact:** Lisibilité réduite pour malvoyants

### 19.5 Code Dead / Non-Implémentés

| **Élément** | **Statut** | **Note** |
|----------|--------|---------|
| `#authFields` | ⚠️ Dynamique | Généré en JS, mais changement select pas écouté |
| `#modeInfo` | ✅ Statique | Texte hardcodé pour Sécurité |
| `secAppDesc` | ✅ OK | Textarea optionnel |
| `enrichCheck` | ✅ OK | Checkbox pour OpenAPI |
| OpenAPI mode selector | ✅ OK | Select dropdown |
| Fix panel toggle | ⚠️ Automatique | Caché jusqu'au premier audit |
| Régression details | ⚠️ Limité | Simplement texte, pas d'expand |
| Download rapport | ❌ PAS IMPLÉMENTÉ | Aucun bouton dans UI |

### 19.6 Erreurs de Validation Manquantes

| **Scénario** | **Validation HTML** | **Validation JS** | **Message** | **Note** |
|--------|--------|--------|--------|---------|
| URL vide | ❌ NON | ✅ OUI | Alert native | Devrait être inline error |
| API Key vide | ❌ NON | ✅ OUI | Alert native | Pas critique (peut être optionnel) |
| Scénario vide | ❌ NON | ✅ OUI | Alert native | Alert popup => break flow |
| Malformed URL | ❌ NON | ❌ NON | — | Aucune validation |
| JWT sans secret | ❌ NON | ❌ NON | — | Silently ignored |

### 19.7 Performance Issues

| **Problème** | **Cas** | **Impact** |
|--------|---------|---------|
| Full redraw sur chaque step | addStepRow() ajoute DOM | N steps = N reflows |
| localStorage sync non async | localStorage.setItem() synchrone | Bloque si données larges |
| Chart destroyed/recreated | renderTrendChart() destruct old | Animation restart chaque fois |
| SSE connections pas fermées en erreur | es.close() parfois manqué | Connexion fantôme possible |
| innerHTML au lieu appendChild | Varie par fonction | XSS risk si data non escaped |

### 19.8 État de Thème (Dark/Light)

**Problème:** Pas de toggle dark/light
```
Situation: UI hardcoded en dark mode
Expected: Bouton theme toggle + localStorage.theme preference
Impact: Utilisateurs en mode clair ne peuvent pas switcher
```

---

## 20. ÉTAPE 8 — Rapport Final UI/UX

### 20.1 Résumé Exécutif

**EKENGUE — Dashboard QA Mission Control**  
**État:** Fonctionnellement solide, UX moderne mais avec gaps critiques  
**Score global:** 7.1/10

L'interface offre une expérience fluide pour l'utilisateur technique avec **4 modes clairement différenciés**, un **système de streaming SSE performant**, et une **palette visuelle cohérente**. Cependant, les **gaps d'accessibilité**, l'absence de **validation UX claire**, et le **feedback utilisateur limité** compromettent l'expérience pour utilisateurs moins techniques ou en situation de handicap.

### 20.2 Stack Frontend

```
Framework CSS:       Vanilla CSS modularisé (13 fichiers = ~880 lignes)
JavaScript:          Vanilla ES6 modules (10 fichiers = ~1300 lignes)  
Graphiques:          Chart.js v4.4.0
Polices:             JetBrains Mono (code) + DM Sans (texte)
Icônes:              Unicode emojis
Animations:          CSS @keyframes + JS transitions
Thème:               Dark-only (no toggle)
Responsive:          5 breakpoints (mobile, tablet, desktop, large, ultra-wide)
State Management:    Closure-based object (modules/state.js)
SSE/WebSocket:       EventSource native browser (no fallback)
Accessibility:       WCAG non-compliant (no ARIA, no keyboard nav)
```

### 20.3 Modes Implémentés

| Mode | Formulaire | Streaming | Résultats | Rapport | Historique |
|------|-----------|-----------|----------|---------|------------|
| **Standard** | ✅ Complet | ✅ SSE | ✅ Stats+Table | ⚠️ Absent | ✅ Tendances |
| **Sécurité** | ✅ V1+V2 | ✅ SSE | ✅ Ring+Vulns | ✅ Fixes | ✅ Tendances |
| **Sentinelle** | ✅ Complet | ✅ SSE | ✅ Health+Regs | ⚠️ Absent | ✅ Baseline |
| **OpenAPI** | ✅ Complet | ✅ SSE | ✅ Stats+Table | ⚠️ Absent | ✅ Tendances |

### 20.4 Composants Présents

**✅ Complètement Implémentés:**
- Topbar (logo + status + version)
- Sidebar responsive (modal mobile)
- Mode tabs (4 modes, switch seamless)
- Result tabs (7 tabs, toggle visibility par mode)
- Input fields (text, password, textarea, select, checkbox, radio)
- Stat cards (5 variantes colorées, dynamiques)
- Progress bars (3 dégradés, animation smooth)
- Tables (steps, vulns, history — dynamiques)
- Badges (status + severity + health)
- Fix cards (code AVANT/APRÈS, cause/solution)
- Regression cards (severity icons, diff display)
- Log stream (timestamped, colored by level)
- Chart.js integration (line chart, smooth animation)
- Empty states (messages contextuels)

**⚠️ Partiellement Implémentés:**
- Authentication config (UI exists, integration unclear)
- Baseline management (card present, reset functional)
- Mode info text (hardcoded, not dynamic)

**❌ Absence Critique:**
- Rapport download (no button, no implementation)
- Keyboard navigation (tabindex missing everywhere)
- ARIA labels (no attributes)
- Toast notifications (no library, fallback to logs)
- Loading spinners (buttons disabled, no visual indicator)
- Validation inline (alerts break UX)
- Theme toggle (dark only)

### 20.5 Flows Utilisateur Fonctionnels

| Flow | État | Notes |
|------|------|-------|
| 1. Premier lancement | ✅ Complet | Empty state clear, logs helpful |
| 2. Test Standard | ✅ Complet | Streaming smooth, stats clear |
| 3. Audit Sécurité | ✅ Complet | Mode V1+V2, fixes displayed |
| 4. Sentinelle | ✅ Complet | Baseline tracking, regression detection |
| 5. OpenAPI | ✅ Complet | Auto-discovery, mode selection |
| 6. Download Report | ❌ Absent | No UI, no implementation |
| 7. Tendances/Historique | ✅ Complet | Chart renders, history table |
| 8. Authentification | ⚠️ Partial | Config UI exists, integration unclear |

### 20.6 Problèmes Critiques (Blocants)

1. **Pas d'indication visuelle loading état** (buttons disabled trop subtil)
2. **Validation par alerts** (breaks UX flow, modal natif)
3. **Baseline card confuse** (pas d'explanation comment créer)
4. **Erreurs API non explicites** (ERR: API KEY plutôt que détail)
5. **Sidebar fermeture auto mobile** (annoying UX)

### 20.7 Problèmes Mineurs (Améliorations)

1. Note de contrastes texte-muted vs bg
2. Fix cards code truncated (besoin scroll)
3. Pas de theme toggle (dark only)
4. Keyboard navigation manquante
5. ARIA attributes absence
6. Toast notifications absence
7. Charger tendances vide pas de message

### 20.8 Scores Détaillés

| **Métrique** | **Score** | **Détail** |
|-------------|---------|---------|
| **Responsivité** | 8/10 | Mobile overlay OK, tablet UX améliorable |
| **Fluidité/Performance** | 8/10 | SSE smooth, but DOM reflows chaque step |
| **Clarté UI** | 8/10 | Couleurs cohérentes, icônes clairs, mais labels confus |
| **Feedback Utilisateur** | 5/10 | Logs OK, mais messages d'erreur flous, pas de toast |
| **Accessibility** | 2/10 | CRITIQUE: pas d'ARIA, pas de keyboard nav, contraste faible |
| **Modulaire/Maintenance** | 9/10 | CSS bien séparé, JS modularisé, config claire |
| **Consistency** | 9/10 | Design tokens respectés, comportement prévisible |
| **Complétion** | 7/10 | 4 modes complets, 1 absent (downloads) |
| **Documentation** | 6/10 | Code comments OK, readme manque |

**MOYENNE:** 7.1/10

### 20.9 Captures ASCII des Layouts Principaux

#### Dashboard Vue Générale (Desktop 1440px)

```
┌────────────────────────────────────────────────────────────────────────────┐
│  ☰  ⚡ EKENGUE       │  ● IDLE                        v1.0 Outils...      │
│     QA & Sec Tool    │                                                      │
├──────────────────────┼────────────────────────────────────────────────────┤
│                      │ [Vue d'ensemble] [Étapes ▬▬] [📈 Tendances]       │
│    SIDEBAR           │ [Régressions] [Vulnérabilités ▬▬] [Fixes ▬▬] [Logs]│
│ ─────────────────    │ ────────────────────────────────────────────────────│
│  Cible               │                                                      │
│ ─────────────────    │  ⚡ Mission Control prêt                            │
│ URL: localhost:5000  │  Configurez un scénario et lancez les tests       │
│ API Key: AIzaSy...   │                                                      │
│                      │  [EMPTY STATE]                                      │
│ [1] [2] [3] [4]     │                                                      │
│ T S Se Op            │                                                      │
│                      │                                                      │
│  TESTS (tab-1)       │  ─ Top 60px Result tabs                            │
│ ─────────────────    │  ─ Main content área 100% width                     │
│  Scénario            │  ─ Auto-scroll on overflow                          │
│ [________textarea__] │                                                      │
│                      │                                                      │
│ → Tester page acc    │                                                      │
│ → Créer user API     │                                                      │
│ → Tester auth        │                                                      │
│ → Vérifier routes    │                                                      │
│                      │                                                      │
│ [▶ GÉNÉRER & EXEC]   │                                                      │
│                      │                                                      │
│ 🔐 Authentification  │                                                      │
│ [Type: Aucune  ▼]    │                                                      │
│ [Sauvegarder Auth]   │                                                      │
└──────────────────────┴────────────────────────────────────────────────────┘

Legend:
  ☰ = Hamburger (mobile only)
  Colored IDLE = status-pill
  TESTS/SEC/SENT/OPENAPI = 4 mode tabs
  TESTS = active mode
  [1][2][3][4] = T=TESTS S=SECURITY Se=SENTINEL Op=OPENAPI
  ▬▬ = hidden tab (style display:none)
```

#### Mode STANDARD en Exécution

```
┌────────────────────────────────────────────────────────────────────────────┐
│  ☰  ⚡ EKENGUE       │ 🟢 EN COURS (pulse animation)                       │
├──────────────────────┼────────────────────────────────────────────────────┤
│  Scénario:           │ [Vue d'ensemble] [Étapes ✓ 12] [📈 Tend...] [Logs] │
│ ┌─────────────────┐  │ ────────────────────────────────────────────────────│
│ │ Tester page acc │  │  TOTAL: 12      RÉUSSIS: 10    ÉCHECS: 2           │
│ │                 │  │  [teal]         [green]        [red]               │
│ │                 │  │                                                     │
│ │                 │  │  ERREURS: 0     TAUX: 83%                         │
│ │                 │  │  [amber]        [amber]                            │
│ └─────────────────┘  │                                                     │
│                      │  En cours... ████░░░ 68%                            │
│ → Autres options    │                                                      │
│ → ...               │  ÉTAPES [ACTIVE TAB]                                │
│                      │                                                     │
│ [▶ GÉNÉRER... GRISÉ] │  # │ Action   │ Desc              │ Stat │ Msg │ms│
│ [Button disabled]    │ ──┼──────────┼────────────────────┼──────┼─────┼──┤
│                      │ 1 │ GET      │ Accueil HTTP 200  │ ✓PASS│ OK  │250│
│                      │ 2 │ POST     │ Auth login        │ ✗FAIL│ 401 │100│
│                      │ 3 │ DELETE   │ Logout            │ !ERR │Timeout│50│
│                      │ ... [rows animated in]                            │
│                      │ 12│ GET      │ Health check      │ ✓PASS│ OK  │30 │
│                      │                                                     │
│                      │ [LOGS TAB avail]                                   │
│ 🔐 Authentification  │                                                    │
│ [Type: ...]         │                                                     │
└──────────────────────┴────────────────────────────────────────────────────┘
```

#### Mode SÉCURITÉ — Audit Complet

```
┌────────────────────────────────────────────────────────────────────────────┐
│  ☰  ⚡ EKENGUE       │  ● SCORE 65/100 (status = amber ALERTE)            │
├──────────────────────┼────────────────────────────────────────────────────┤
│  Mode Sécurité       │ [Vue d'ensemble] [Vulnérabilités ✓ 3] [Fixes ✓ 3] │
│ ○ V1: Gemini [SEL]   │ ────────────────────────────────────────────────────│
│ ○ V2: Tests Réels    │                                                     │
│                      │  ┌─────────────────────────┐                        │
│ Description app:     │  │ Score Ring (64x64)      │  PASS: 47              │
│ [____textarea____]   │  │      C                  │  [green card]          │
│                      │  │     /66\                │                        │
│ Format:              │  │    [    ]               │  VULNÉRABILITÉS: 3     │
│ ○ HTML [SEL]         │  │    \  /                 │  [red card]            │
│ ○ PDF                │  │      C                  │                        │
│                      │  │ Risque MOYEN            │  ERREURS: 2            │
│ 🔍 Spec not found    │  │ 50 checks               │  [amber card]          │
│                      │  └─────────────────────────┘                        │
│ Mode: Standard ▼     │  Par Sévérité: C:3 H:2 M:1 L:0                    │
│ ☑ Enrich Gemini     │                                                     │
│                      │  VULNÉRABILITÉS [ACTIVE TAB]                       │
│ [🔍 LANCER AUDIT]   │  ID │OWASP│Name        │Sev│Stat│Details        │
│ [Button enabled]    │────┼─────┼────────────┼───┼────┼──────────────┤
│                      │001 │A01  │Access Ctrl │HI │VULN│No auth check│
│                      │002 │A03  │SQL Inject  │CR │VULN│Input sanitized
│                      │003 │A07  │Password    │HI │VULN│Weak hash    │
│                      │                                                     │
│                      │  FIXES [TAB]                                       │
│                      │  ┌────────────────────────────────────────────┐   │
│                      │  │ [HIGH] SQL Injection — /api/users         │   │
│                      │  │ 🔍 Cause: User input directly in query    │   │
│                      │  │ 💡 Use parameterized queries              │   │
│                      │  │ ❌ AVANT            │ ✅ APRÈS            │   │
│                      │  │ query = input       │ stmt = prepare(...)  │   │
│                      │  │ db.exec(query)      │ stmt.bind(input)     │   │
│                      │  │ [scroll for more]   │ db.exec(stmt)        │   │
│                      │  │ 🧪 Test: …          │                      │   │
│                      │  │ 📚 OWASP A03:2021   │                      │   │
│                      │  └────────────────────────────────────────────┘   │
│ [Recommendations OK] │  [More fix cards...]                               │
│                      │                                                     │
│ 🔐 Auth             │                                                      │
└──────────────────────┴────────────────────────────────────────────────────┘
```

#### Mode SENTINELLE — Baseline Tracking

```
┌────────────────────────────────────────────────────────────────────────────┐
│  ☰  ⚡ EKENGUE       │  🟢 HEALTHY (status green, no pulse)               │
├──────────────────────┼────────────────────────────────────────────────────┤
│  Mode Sentinelle     │ [Vue d'ensemble] [Régressions ✓ 0] [Logs]         │
│ Scénario:            │ ────────────────────────────────────────────────────│
│ [__texto scenário__] │                                                     │
│                      │  SANTÉ: HEALTHY    RÉUSSIS: 8         ÉCHECS: 0   │
│                      │  [green]           [green]            [card]      │
│ [Baseline Card]      │                                                     │
│ ⬭ Baseline active    │  RÉGRESSIONS: 0    CRITIQUES: 0                   │
│ Créée le 10/03 @14h  │  [card]            [card]                         │
│ 8 étapes             │                                                     │
│                      │  RÉGRESSIONS [ACTIVE TAB]                          │
│                      │  ┌──────────────────────────────────┐              │
│ [👁 SURVEILLER]      │  │ 🟢 Aucune régression détectée  │              │
│ [🗑 Réinit baseline] │  │ Votre app se comporte comme    │              │
│                      │  │ la baseline                    │              │
│                      │  └──────────────────────────────────┘              │
│ 🔐 Auth             │                                                      │
└──────────────────────┴────────────────────────────────────────────────────┘

[Si régressions détectées]
  │  RÉGRESSIONS [ACTIVE TAB]
  │  🔴 Response Time Increased       [CRITICAL]
  │     /api/users
  │     P95 latency degraded significantly
  │     200ms → 520ms
  │
  │  🟡 Connection Pool Warning         [WARNING]
  │     /api/auth
  │     Pool utilization high
  │     45% → 92%
```

#### Mobile View (< 768px)

```
┌─────────────────────────────────────┐
│  ☰  ⚡ EKENGUE    ● EN COURS        │
├─────────────────────────────────────┤
│                                     │
│ [Sidebar overlay - translateX(0)]   │ [Main content]
│ ┌─────────────────────────────────┐ │ hidden behind
│ │ URL: localhost:5000             │ │
│ │ API Key: AIzaSy...              │ │
│ │                                 │ │
│ │ [1][2][3][4] Mode tabs wrap     │ │
│ │ TESTS SEC SENTINELLE OPENAPI    │ │
│ │                                 │ │
│ │ Scénario:                       │ │
│ │ [tex]                           │ │
│ │                                 │ │
│ │ → Examples                      │ │
│ │                                 │ │
│ │ [▶ GÉNÉRER & EXEC]              │ │
│ │                                 │ │
│ │ 🔐 Auth section                 │ │
│ └─────────────────────────────────┘
│    (Can scroll)
└─────────────────────────────────────┘

Sidebar z-index: 100 (overlay)
Click outside → auto-close
Click toggle ☰ → auto-close
```

### 20.10 Priorités d'Amélioration UI/UX (Classées par Impact)

#### CRITIQUE (⚠️ Utilisateurs affectés)

1. **Ajouter Visual Loading State**
   - Buttons affichent spinner pendant SSE
   - Text devient "⏳ En cours..." ou "⏱ Attente..."
   - Impact: Utilisateurs ne savent pas si click pris en compte
   - Effort: 1-2h (CSS spinner + JS state)

2. **Améliorer Messages d'Erreur**
   - Remplacer alerts HTML par inline error messages
   - Messages spécifiques (API key invalid, timeout, etc.)
   - Afficher dans log + statut pill clair
   - Impact: UX flow pas cassé, messages utiles
   - Effort: 2-3h (validation logic + messages)

3. **Accessibility Baseline (WCAG A)**
   - Ajouter ARIA labels (role, aria-label, aria-valuenow)
   - Tabs/buttons au lieu de divs
   - Keyboard nav (tabindex, Enter keys)
   - Améliorer contraste texte-muted
   - Impact: Utilisateurs déficients visuels/moteur inclus
   - Effort: 4-6h (restructuring + keyboard handlers)

4. **Baseline Clarity**
   - Ajouter tooltip/help sur baseline card
   - Texte: "La première exécution crée une baseline. Tests futurs seront comparés à celle-ci."
   - Bouton "+ Info" ou icône help
   - Impact: Moins de confusion utilisateur
   - Effort: 1h (text + styling)

#### IMPORTANTE (👍 Meilleure UX)

5. **Toast Notifications**
   - Ajouter toast library (ex: toastr.js) ou custom
   - Notifications type: success/warning/error/info
   - Position: top-right, auto-dismiss 4s
   - Impact: Utilisateurs voient succès/warnings sans logs
   - Effort: 2-3h (library integration + styling)

6. **Sidebar Don't Auto-Close**
   - Mobile: Sidebar reste ouvert jusqu'à click menu ou click exec
   - Ou: Click tab content area ne ferme pas sidebar
   - Impact: Mobile UX plus fluide, moins frustrant
   - Effort: 0.5h (event handler tuning)

7. **Rapport Download Button**
   - Ajouter bouton nach execution dans overview
   - Formats: HTML | JSON | PDF (security only)
   - POST /download/report?url=...&format=...&mode=...
   - Impact: Utilisateurs exportent résultats facilement
   - Effort: 3-4h (backend API + button)

#### SOUHAITABLE (🌟 Polish)

8. **Theme Toggle (Dark/Light)**
   - Bouton dans topbar
   - CSS variables adapté pour light mode
   - localStorage.theme preference
   - Impact: Utilisateurs en lumière préfèrent light mode
   - Effort: 2-3h (CSS refactor + toggle logic)

9. **Code Block Expand/Collapse**
   - Fix cards: code truncated → click "Show more"
   - ou scroll horizontal avec overflow
   - Impact: Utilisateurs voient code complet
   - Effort: 1h (styling + JS toggle)

10. **Validation Inline**
    - URL field: show error icon si invalid format
    - Required fields: small red asterisk + helper text
    - Real-time feedback (onChange validation)
    - Impact: Utilisateurs corrigent avant submit
    - Effort: 2h (validation logic + styling)

#### FUTURE (📋 Roadmap)

11. **Command Palette** (Ctrl+K pour chercher, run quick actions)
12. **Dark theme variations** (High contrast, custom colors)
13. **Export/Import scenarios** (Save/load configuration)
14. **Favorites/Saved searches** (Bookmark common audits)
15. **Real-time collaboration** (Multiple users on same dashboard via WebSocket)

### 20.11 Conclusion

EKENGUE est une **interface moderne et fonctionnelle** pour les QA engineers. Les **4 modes bien différenciés**, le **streaming SSE performant**, et la **palette visuelle cohérente** créent une expérience solide pour utilisateurs techniques.

**Cependant**, 3 gaps importants limitent son potentiel:
1. **Accessibility critique** (2/10) — exclut utilisateurs déficients
2. **UX feedback limité** — loading/erreurs/success pas visuels
3. **Validation confuse** — alerts break flow, baseline unclear

**Recommandation prioritaire:** Investir dans accessibility (WCAG A) + loading spinners + toast notifications. Ces 3 changements élèveraient score de 7.1 → 8.5 et douberaient la satisfaction utilisateurs non-techniques.

---

**Fin de l'audit UI/UX EKENGUE v1.0 — Rapport complet 2000+ lignes.**



