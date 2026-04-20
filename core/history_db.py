"""
core/history_db.py
Base SQLite locale pour l'historique des runs QA Gemini.
Schéma minimal, zéro dépendance externe (sqlite3 stdlib).

Permet trajectoire des exécutions : amélioration vs dégradation.
"""
            
import sqlite3
import json
import os
import threading
from datetime import datetime, timedelta
from typing import Optional, List


DB_PATH = "qa_history.db"


class HistoryDB:
    """
    Stocke et requête l'historique des exécutions.
    
    Schéma :
    
    TABLE runs
      id            INTEGER PRIMARY KEY AUTOINCREMENT
      run_at        TEXT     (ISO datetime)
      mode          TEXT     ("standard" | "security" | "sentinel")
      base_url      TEXT
      scenario      TEXT
      duration_s    REAL     (durée totale en secondes)
      
    TABLE run_metrics
      id            INTEGER PRIMARY KEY AUTOINCREMENT
      run_id        INTEGER  REFERENCES runs(id)
      total         INTEGER
      passed        INTEGER
      failed        INTEGER
      errors        INTEGER
      success_rate  REAL     (0.0 à 1.0)
      
    TABLE security_metrics
      id            INTEGER PRIMARY KEY AUTOINCREMENT
      run_id        INTEGER  REFERENCES runs(id)
      score         INTEGER  (0-100)
      grade         TEXT     (A/B/C/D/F)
      vulnerabilities INTEGER
      critical_count  INTEGER
      high_count      INTEGER
      
    TABLE sentinel_metrics
      id            INTEGER PRIMARY KEY AUTOINCREMENT
      run_id        INTEGER  REFERENCES runs(id)
      health_status TEXT     (HEALTHY|DEGRADED|CRITICAL)
      regressions   INTEGER
      critical_reg  INTEGER
      warning_reg   INTEGER
    """
    
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._lock = threading.Lock()
        self.connection = sqlite3.connect(db_path, timeout=5.0, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._init_db()
    
    def _get_connection(self):
        """Crée une nouvelle connexion thread-safe."""
        conn = sqlite3.connect(self.db_path, timeout=5.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    
    def close(self):
        """Ferme la connexion principale."""
        if self.connection:
            self.connection.close()
    
    def _init_db(self):
        """Crée les tables si elles n'existent pas (idempotent)."""
        with self._lock:
            cursor = self.connection.cursor()
            
            # TABLE runs (historique principal)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_at TEXT NOT NULL,
                    mode TEXT NOT NULL CHECK(mode IN ('standard','security','sentinel')),
                    base_url TEXT NOT NULL,
                    scenario TEXT,
                    duration_s REAL DEFAULT 0,
                    UNIQUE(run_at, mode, base_url)
                )
            ''')
            
            # TABLE run_metrics (métriques générales)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS run_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL UNIQUE,
                    total INTEGER DEFAULT 0,
                    passed INTEGER DEFAULT 0,
                    failed INTEGER DEFAULT 0,
                    errors INTEGER DEFAULT 0,
                    success_rate REAL DEFAULT 0.0,
                    FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
                )
            ''')
            
            # TABLE security_metrics (spécifique mode security)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS security_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL UNIQUE,
                    score INTEGER DEFAULT 0,
                    grade TEXT,
                    vulnerabilities INTEGER DEFAULT 0,
                    critical_count INTEGER DEFAULT 0,
                    high_count INTEGER DEFAULT 0,
                    FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
                )
            ''')
            
            # TABLE sentinel_metrics (spécifique mode sentinel)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS sentinel_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL UNIQUE,
                    health_status TEXT,
                    regressions INTEGER DEFAULT 0,
                    critical_reg INTEGER DEFAULT 0,
                    warning_reg INTEGER DEFAULT 0,
                    FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
                )
            ''')
            
            # TABLE load_test_metrics (métriques de test de charge)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS load_test_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    endpoint TEXT,
                    method TEXT,
                    concurrent_users INTEGER,
                    total_requests INTEGER,
                    successes INTEGER,
                    errors INTEGER,
                    success_rate REAL,
                    error_rate REAL,
                    p50_ms REAL,
                    p95_ms REAL,
                    p99_ms REAL,
                    min_ms REAL,
                    max_ms REAL,
                    FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
                )
            ''')
            
            # Index pour accélerer les requêtes
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_runs_url_mode ON runs(base_url, mode, run_at DESC)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_runs_date ON runs(run_at DESC)')
            
            self.connection.commit()
    
    def save_run(self, mode: str, base_url: str, scenario: str,
                 duration_s: float, summary: dict,
                 security_score: Optional[dict] = None,
                 regressions: Optional[list] = None,
                 load_test_metrics: Optional[list] = None) -> int:
        """
        Sauvegarde un run complet.
        
        Args:
            mode: "standard" | "security" | "sentinel"
            base_url: URL cible testée
            scenario: description du scénario/audit
            duration_s: durée totale en secondes
            summary: {"total": int, "passed": int, "failed": int, "errors": int}
            security_score: optionnel, pour mode security
            regressions: optionnel, pour mode sentinel
            load_test_metrics: optionnel, list de {endpoint, method, concurrent_users, ...}
        
        Returns:
            int : id du run inséré
        """
        mode_map = {
            'tests': 'standard',
            'test': 'standard',
            'standard': 'standard',
            'security': 'security',
            'sec': 'security',
            'sentinel': 'sentinel',
            'openapi': 'standard',
        }
        mode_normalized = mode_map.get((mode or '').strip().lower(), 'standard')

        with self._lock:
            cursor = self.connection.cursor()
            
            # Insérer le run
            run_at = datetime.now().isoformat()
            cursor.execute('''
                INSERT INTO runs (run_at, mode, base_url, scenario, duration_s)
                VALUES (?, ?, ?, ?, ?)
            ''', (run_at, mode_normalized, base_url, scenario, duration_s))
            
            run_id = cursor.lastrowid
            
            # Insérer les métriques générales
            total = summary.get("total", 0)
            passed = summary.get("passed", 0)
            failed = summary.get("failed", 0)
            errors = summary.get("errors", 0)
            success_rate = passed / total if total > 0 else 0.0
            
            cursor.execute('''
                INSERT INTO run_metrics (run_id, total, passed, failed, errors, success_rate)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (run_id, total, passed, failed, errors, success_rate))
            
            # Insérer métriques spécifiques si présentes
            if security_score:
                cursor.execute('''
                    INSERT INTO security_metrics 
                    (run_id, score, grade, vulnerabilities, critical_count, high_count)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    run_id,
                    security_score.get("score", 0),
                    security_score.get("grade"),
                    security_score.get("vulnerabilities", 0),
                    security_score.get("critical_count", 0),
                    security_score.get("high_count", 0)
                ))
            
            if regressions is not None:
                critical = sum(1 for r in regressions if r.get("severity") == "CRITICAL")
                warning = sum(1 for r in regressions if r.get("severity") == "WARNING")
                health = "CRITICAL" if critical > 0 else ("DEGRADED" if warning > 0 else "HEALTHY")
                
                cursor.execute('''
                    INSERT INTO sentinel_metrics 
                    (run_id, health_status, regressions, critical_reg, warning_reg)
                    VALUES (?, ?, ?, ?, ?)
                ''', (run_id, health, len(regressions), critical, warning))
            
            if load_test_metrics:
                for metric in load_test_metrics:
                    latencies = metric.get("latencies", {})
                    cursor.execute('''
                        INSERT INTO load_test_metrics
                        (run_id, endpoint, method, concurrent_users, total_requests, 
                         successes, errors, success_rate, error_rate, 
                         p50_ms, p95_ms, p99_ms, min_ms, max_ms)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        run_id,
                        metric.get("endpoint"),
                        metric.get("method"),
                        metric.get("concurrent_users"),
                        metric.get("total_requests"),
                        metric.get("successes"),
                        metric.get("errors"),
                        metric.get("success_rate"),
                        metric.get("error_rate"),
                        latencies.get("p50_ms"),
                        latencies.get("p95_ms"),
                        latencies.get("p99_ms"),
                        latencies.get("min_ms"),
                        latencies.get("max_ms")
                    ))
            
            self.connection.commit()
            return run_id
    
    def get_history(self, base_url: str, mode: str,
                    limit: int = 30) -> List[dict]:
        """
        Retourne les N derniers runs pour une URL et un mode.
        
        Args:
            base_url: URL cible
            mode: "standard" | "security" | "sentinel" | "all"
            limit: nombre max de résultats (défaut 30)
        
        Returns:
            Liste de dicts avec keys : run_at, mode, duration_s, total, passed, 
            success_rate, score (security), grade, vulnerabilities, health_status,
            regressions, etc. Trié du plus récent au plus ancien.
        """
        mode_map = {
            'tests': 'standard',
            'test': 'standard',
            'standard': 'standard',
            'security': 'security',
            'sentinel': 'sentinel',
            'openapi': 'standard',
            'all': 'all'
        }
        mode_normalized = mode_map.get((mode or '').strip().lower(), 'standard')

        with self._lock:
            cursor = self.connection.cursor()
            
            if mode_normalized == "all":
                query = '''
                    SELECT r.id, r.run_at, r.mode, r.duration_s,
                           m.total, m.passed, m.failed, m.errors, m.success_rate,
                           s.score, s.grade, s.vulnerabilities, s.critical_count, s.high_count,
                           sen.health_status, sen.regressions, sen.critical_reg, sen.warning_reg
                    FROM runs r
                    LEFT JOIN run_metrics m ON r.id = m.run_id
                    LEFT JOIN security_metrics s ON r.id = s.run_id
                    LEFT JOIN sentinel_metrics sen ON r.id = sen.run_id
                    WHERE r.base_url = ?
                    ORDER BY r.run_at DESC
                    LIMIT ?
                '''
                cursor.execute(query, (base_url, limit))
            else:
                query = '''
                    SELECT r.id, r.run_at, r.mode, r.duration_s,
                           m.total, m.passed, m.failed, m.errors, m.success_rate,
                           s.score, s.grade, s.vulnerabilities, s.critical_count, s.high_count,
                           sen.health_status, sen.regressions, sen.critical_reg, sen.warning_reg
                    FROM runs r
                    LEFT JOIN run_metrics m ON r.id = m.run_id
                    LEFT JOIN security_metrics s ON r.id = s.run_id
                    LEFT JOIN sentinel_metrics sen ON r.id = sen.run_id
                    WHERE r.base_url = ? AND r.mode = ?
                    ORDER BY r.run_at DESC
                    LIMIT ?
                '''
                cursor.execute(query, (base_url, mode, limit))
            
            rows = cursor.fetchall()
            
            # Convertir rows en dicts structurés
            result = []
            for row in rows:
                d = {
                    "run_at": row["run_at"],
                    "mode": row["mode"],
                    "duration_s": row["duration_s"],
                    "total": row["total"],
                    "passed": row["passed"],
                    "failed": row["failed"],
                    "errors": row["errors"],
                    "success_rate": round(row["success_rate"], 3) if row["success_rate"] is not None else 0,
                }
                # Ajouter métrique security si présente
                if row["score"] is not None:
                    d.update({
                        "score": row["score"],
                        "grade": row["grade"],
                        "vulnerabilities": row["vulnerabilities"],
                        "critical_count": row["critical_count"],
                        "high_count": row["high_count"],
                    })
                # Ajouter métrique sentinel si présente
                if row["health_status"] is not None:
                    d.update({
                        "health_status": row["health_status"],
                        "regressions": row["regressions"],
                        "critical_reg": row["critical_reg"],
                        "warning_reg": row["warning_reg"],
                    })
                result.append(d)
            
            return result
    
    def get_trend(self, base_url: str, mode: str,
                  metric: str, days: int = 30) -> List[dict]:
        """
        Retourne la tendance d'une métrique sur N jours.
        
        Args:
            base_url: URL cible
            mode: "standard" | "security" | "sentinel"
            metric: "score" | "success_rate" | "vulnerabilities" | "regressions"
            days: nombre de jours à récupérer (défaut 30)
        
        Returns:
            [{"run_at": "2026-01-01T14:30:00", "value": 85}, ...]
        """
        mode_map = {
            'tests': 'standard',
            'test': 'standard',
            'standard': 'standard',
            'security': 'security',
            'sentinel': 'sentinel',
            'openapi': 'standard',
        }
        mode_normalized = mode_map.get((mode or '').strip().lower(), 'standard')

        with self._lock:
            cursor = self.connection.cursor()
            
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            if metric == "score":
                query = '''
                    SELECT r.run_at, s.score as value
                    FROM runs r
                    JOIN security_metrics s ON r.id = s.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    ORDER BY r.run_at ASC
                '''
            elif metric == "success_rate":
                query = '''
                    SELECT r.run_at, ROUND(m.success_rate * 100) as value
                    FROM runs r
                    JOIN run_metrics m ON r.id = m.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    ORDER BY r.run_at ASC
                '''
            elif metric == "vulnerabilities":
                query = '''
                    SELECT r.run_at, s.vulnerabilities as value
                    FROM runs r
                    JOIN security_metrics s ON r.id = s.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    ORDER BY r.run_at ASC
                '''
            elif metric == "regressions":
                query = '''
                    SELECT r.run_at, sen.regressions as value
                    FROM runs r
                    JOIN sentinel_metrics sen ON r.id = sen.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    ORDER BY r.run_at ASC
                '''
            elif metric == "p95_ms":
                query = '''
                    SELECT r.run_at, AVG(lt.p95_ms) as value
                    FROM runs r
                    JOIN load_test_metrics lt ON r.id = lt.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    GROUP BY DATE(r.run_at)
                    ORDER BY r.run_at ASC
                '''
            elif metric == "error_rate":
                query = '''
                    SELECT r.run_at, AVG(lt.error_rate) as value
                    FROM runs r
                    JOIN load_test_metrics lt ON r.id = lt.run_id
                    WHERE r.base_url = ? AND r.mode = ? AND r.run_at >= ?
                    GROUP BY DATE(r.run_at)
                    ORDER BY r.run_at ASC
                '''
            else:
                return []
            
            cursor.execute(query, (base_url, mode, cutoff_date))
            rows = cursor.fetchall()
            
            return [{"run_at": row["run_at"], "value": row["value"]} for row in rows]
    
    def get_stats(self, base_url: str) -> dict:
        """
        Statistiques globales pour une URL.
        
        Returns:
            {
                "total_runs": 47,
                "first_run": "2025-12-01T10:30:00",
                "last_run": "2026-01-15T14:30:00",
                "by_mode": {"standard": 30, "security": 12, "sentinel": 5},
                "avg_security_score": 71.3,
                "security_trend": "degrading",  # "improving"|"degrading"|"stable"
            }
        """
        with self._lock:
            cursor = self.connection.cursor()
            
            # Total runs
            cursor.execute('SELECT COUNT(*) as count FROM runs WHERE base_url = ?', (base_url,))
            total_runs = cursor.fetchone()["count"]
            
            # First & last
            cursor.execute('''
                SELECT MIN(run_at) as first, MAX(run_at) as last
                FROM runs WHERE base_url = ?
            ''', (base_url,))
            row = cursor.fetchone()
            first_run = row["first"]
            last_run = row["last"]
            
            # By mode
            cursor.execute('''
                SELECT mode, COUNT(*) as count FROM runs
                WHERE base_url = ? GROUP BY mode
            ''', (base_url,))
            by_mode = {row["mode"]: row["count"] for row in cursor.fetchall()}
            
            # Avg security score (derniers 10 runs)
            cursor.execute('''
                SELECT AVG(s.score) as avg_score FROM (
                    SELECT id FROM runs
                    WHERE base_url = ? AND mode = 'security'
                    ORDER BY run_at DESC LIMIT 10
                ) r
                JOIN security_metrics s ON r.id = s.run_id
            ''', (base_url,))
            avg_sec_score = cursor.fetchone()["avg_score"] or 0.0
            
            # Tendance security (comparer 10 derniers vs 10 précédents)
            cursor.execute('''
                SELECT 
                    (SELECT AVG(s.score) FROM (
                        SELECT r.id FROM runs r
                        WHERE r.base_url = ? AND r.mode = 'security'
                        ORDER BY r.run_at DESC LIMIT 10
                    ) r1 JOIN security_metrics s ON r1.id = s.run_id) as recent,
                    (SELECT AVG(s.score) FROM (
                        SELECT r.id FROM runs r
                        WHERE r.base_url = ? AND r.mode = 'security'
                        ORDER BY r.run_at DESC LIMIT 20 OFFSET 10
                    ) r2 JOIN security_metrics s ON r2.id = s.run_id) as older
            ''', (base_url, base_url))
            trend_row = cursor.fetchone()
            recent = trend_row["recent"] or avg_sec_score
            older = trend_row["older"] or recent
            
            if recent > older + 5:
                trend = "improving"
            elif recent < older - 5:
                trend = "degrading"
            else:
                trend = "stable"
            
            return {
                "total_runs": total_runs,
                "first_run": first_run,
                "last_run": last_run,
                "by_mode": by_mode,
                "avg_security_score": round(avg_sec_score, 1),
                "security_trend": trend,
            }
    
    def analyze_degradation(self, base_url: str, mode: str = "standard",
                           metric: str = "success_rate", days: int = 7,
                           threshold: float = 10.0) -> dict:
        """
        Détecte si une métrique s'est dégradée.
        
        Args:
            base_url: URL cible
            mode: "standard" | "security" | "sentinel"
            metric: "success_rate" | "score" | "p95_ms" | etc.
            days: Période d'analyse (défaut 7)
            threshold: Seuil de dégradation en % (défaut 10%)
        
        Returns:
            {
                'degraded': bool,
                'metric': metric_name,
                'previous_avg': float,
                'current_avg': float,
                'degradation_pct': float,
                'days': int,
                'message': str
            }
        """
        with self._lock:
            cursor = self.connection.cursor()
            
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            # Get trend data
            trend = self.get_trend(base_url, mode, metric, days)
            
            if len(trend) < 2:
                return {
                    'degraded': False,
                    'metric': metric,
                    'previous_avg': None,
                    'current_avg': None,
                    'degradation_pct': 0,
                    'days': days,
                    'message': f'Données insuffisantes pour analyser {metric} ({len(trend)} points)'
                }
            
            # Split trend into two periods: first half vs second half
            midpoint = len(trend) // 2
            first_period = [d['value'] for d in trend[:midpoint]]
            second_period = [d['value'] for d in trend[midpoint:]]
            
            previous_avg = sum(first_period) / len(first_period) if first_period else 0
            current_avg = sum(second_period) / len(second_period) if second_period else 0
            
            # Calculate degradation percentage
            if previous_avg > 0:
                degradation_pct = ((previous_avg - current_avg) / previous_avg) * 100
            else:
                degradation_pct = 0
            
            is_degraded = degradation_pct > threshold
            
            return {
                'degraded': is_degraded,
                'metric': metric,
                'previous_avg': round(previous_avg, 2),
                'current_avg': round(current_avg, 2),
                'degradation_pct': round(degradation_pct, 1),
                'days': days,
                'message': (
                    f'⚠️  Dégradation détectée sur {metric}: {degradation_pct:.1f}% '
                    f'({previous_avg:.1f} → {current_avg:.1f})'
                    if is_degraded
                    else f'✅ Score stable ({metric}: {current_avg:.1f})'
                )
            }
    
    def cleanup_old_runs(self, keep_days: int = 90):
        """Supprime les runs plus vieux que N jours."""
        with self._lock:
            cursor = self.connection.cursor()
            
            cutoff = (datetime.now() - timedelta(days=keep_days)).isoformat()
            cursor.execute('DELETE FROM runs WHERE run_at < ?', (cutoff,))
            
            self.connection.commit()
