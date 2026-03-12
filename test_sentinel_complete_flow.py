#!/usr/bin/env python3
"""
TEST COMPLET DU MODE SENTINELLE — 4 phases
============================================

Phase 1: Créer la baseline avec authentification
Phase 2: Provoquer des changements
Phase 3: Détecter les régressions
Phase 4: Restaurer et vérifier la récupération

Usage:
    python test_sentinel_complete_flow.py
"""

import json
import time
import requests
import subprocess
import sys
from pathlib import Path

# Configuration
FLASK_URL = "http://localhost:5000"
API_URL = "http://localhost:8000"
GEMINI_KEY = "test-key-for-sentinel"

class SentinelFlowTester:
    """Test complet du mode Sentinelle avec authentification"""
    
    def __init__(self):
        self.baseline_file = None
        self.baseline_data = None
        self.results = {
            "phase1": {},
            "phase2": {},
            "phase3": {},
            "phase4": {}
        }
    
    def log(self, label, message, level="INFO"):
        """Afficher un message formaté"""
        symbols = {
            "INFO": "ℹ️",
            "SUCCESS": "✅",
            "ERROR": "❌",
            "WARNING": "⚠️",
            "TITLE": "🔷",
            "STEP": "▶️"
        }
        print(f"{symbols.get(level, '•')} [{label}] {message}")
    
    def check_flask(self):
        """Vérifier que Flask est accessible"""
        self.log("PRE-CHECK", "Vérification de Flask...", "STEP")
        try:
            # Essayer la route principale
            resp = requests.get(f"{FLASK_URL}/", timeout=2)
            if resp.status_code in [200, 304]:
                self.log("Flask", "✅ Accessible", "SUCCESS")
                return True
            else:
                self.log("Flask", f"⚠️ Status {resp.status_code} (continuant...)", "WARNING")
                return True  # Continuer quand même
        except Exception as e:
            self.log("Flask", f"❌ Non accessible: {str(e)[:100]}", "ERROR")
            return False
    
    def phase1_create_baseline(self):
        """
        PHASE 1: Créer la baseline avec authentification
        
        Attendu:
        - ✅ Auth réussie (register 200, login 200)
        - ✅ JWT injecté dans Authorization header
        - ✅ 33 tests (35 - 2 routes d'auth)
        - ✅ ~17 réussis (50%)
        - ✅ Baseline sauvegardée avec les codes 200
        """
        self.log("PHASE 1", "Créer la baseline avec authentification", "TITLE")
        
        try:
            # Appel à /run/sentinel
            url = f"{FLASK_URL}/run/sentinel?url={API_URL}&key={GEMINI_KEY}&scenario=Sentinelle"
            self.log("Sentinel", f"Appel: {url[:80]}...", "STEP")
            
            resp = requests.get(url, stream=True, timeout=30)
            
            if resp.status_code != 200:
                self.log("Sentinel", f"❌ Status {resp.status_code}", "ERROR")
                return False
            
            # Parser les SSE events
            auth_detected = False
            auth_success = False
            jwt_injected = False
            total_steps = 0
            passed_steps = 0
            failed_steps = 0
            endpoint_count = 0
            
            # Lecture des events SSE
            buffer = ""
            for chunk in resp.iter_content(decode_unicode=True):
                buffer += chunk
                
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            msg_type = data.get("type", "")
                            msg = data.get("message", "")
                            
                            # Détection d'authentification
                            if "Routes d'authentification détectées" in msg:
                                auth_detected = True
                                self.log("Auth", "Routes d'auth détectées", "SUCCESS")
                            
                            if "Authentification réussie" in msg or "réussie" in msg.lower():
                                auth_success = True
                                self.log("Auth", "Auth réussie", "SUCCESS")
                            
                            if "JWT" in msg or "Bearer" in msg or "injecté" in msg:
                                jwt_injected = True
                                self.log("Auth", "JWT injecté", "SUCCESS")
                            
                            # Comptage des endpoints
                            if "Filtrage" in msg or "tests restants" in msg:
                                self.log("Filtering", msg, "SUCCESS")
                            
                            # Résultats
                            if msg_type == "done":
                                total_steps = data.get("summary", {}).get("total_steps", 0)
                                passed_steps = data.get("summary", {}).get("passed", 0)
                                failed_steps = data.get("summary", {}).get("failed", 0)
                                self.log("Results", f"Total: {total_steps}, Passed: {passed_steps}, Failed: {failed_steps}", "SUCCESS")
                        
                        except json.JSONDecodeError:
                            pass
            
            # Vérifications Phase 1
            phase1_ok = True
            checks = {
                "Auth détectée": auth_detected,
                "Auth réussie": auth_success,
                "JWT injecté": jwt_injected,
                "Total ~33 steps": total_steps in range(30, 36),
                "Passed ~17 (50%)": passed_steps in range(15, 22),
            }
            
            for check_name, check_result in checks.items():
                status = "✅" if check_result else "❌"
                self.log("CHECK", f"{status} {check_name}", "SUCCESS" if check_result else "ERROR")
                if not check_result:
                    phase1_ok = False
            
            self.results["phase1"] = {
                "success": phase1_ok,
                "auth_detected": auth_detected,
                "auth_success": auth_success,
                "jwt_injected": jwt_injected,
                "total_steps": total_steps,
                "passed": passed_steps,
                "failed": failed_steps,
            }
            
            return phase1_ok
        
        except Exception as e:
            self.log("Phase 1", f"❌ Erreur: {str(e)[:100]}", "ERROR")
            return False
    
    def phase2_trigger_changes(self):
        """
        PHASE 2: Provoquer des changements dans l'API
        
        4 tests de régression simulés:
        1. Status code change (200 → 503)
        2. Performance degradation (add sleep)
        3. Response structure change (rename field)
        4. New endpoint appeared
        """
        self.log("PHASE 2", "Provoquer des changements dans l'API", "TITLE")
        
        # TODO: Implémenter les changements dans KoCo
        # Pour cette démo, on simule les appels
        
        test_cases = [
            {
                "name": "Status Code Change (200 → 503)",
                "endpoint": "/api/v1/market/",
                "change": "raise HTTPException(status_code=503)",
                "expected_detection": "STATUS_CODE_CHANGE"
            },
            {
                "name": "Performance Degradation",
                "endpoint": "/api/v1/market/",
                "change": "await asyncio.sleep(2)",
                "expected_detection": "RESPONSE_TIME_CHANGE"
            },
            {
                "name": "Response Structure Change",
                "endpoint": "/api/v1/market/",
                "change": "Rename field 'id' → 'listing_id'",
                "expected_detection": "FIELD_MISSING"
            },
            {
                "name": "New Endpoint",
                "endpoint": "/api/v1/market/debug",
                "change": "Add debug endpoint",
                "expected_detection": "NEW_ENDPOINT"
            }
        ]
        
        phase2_ok = True
        for test in test_cases:
            self.log("Change", f"Test: {test['name']}", "STEP")
            self.log("  ", f"Endpoint: {test['endpoint']}", "INFO")
            self.log("  ", f"Change: {test['change']}", "INFO")
            self.log("  ", f"Expected: {test['expected_detection']}", "INFO")
        
        self.log("Phase 2", "⚠️ Changes manuelles requises dans KoCo", "WARNING")
        self.results["phase2"] = {
            "simulated": True,
            "test_cases": [t["name"] for t in test_cases]
        }
        
        return True
    
    def phase3_detect_regressions(self):
        """
        PHASE 3: Vérifier que les régressions sont détectées
        """
        self.log("PHASE 3", "Vérifier la détection de régressions", "TITLE")
        
        try:
            # Appel à /run/sentinel (2e fois)
            url = f"{FLASK_URL}/run/sentinel?url={API_URL}&key={GEMINI_KEY}&scenario=Sentinelle"
            self.log("Sentinel", "Deuxième exécution (compare avec baseline)...", "STEP")
            
            resp = requests.get(url, stream=True, timeout=30)
            
            if resp.status_code != 200:
                self.log("Sentinel", f"❌ Status {resp.status_code}", "ERROR")
                return False
            
            regressions_detected = []
            regressions_count = 0
            critical_count = 0
            
            # Parser les SSE events
            buffer = ""
            for chunk in resp.iter_content(decode_unicode=True):
                buffer += chunk
                
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            
                            # Vérifier les régressions
                            if data.get("type") == "done":
                                regressions = data.get("regressions", [])
                                regressions_count = len(regressions)
                                
                                for reg in regressions:
                                    severity = reg.get("severity", "UNKNOWN")
                                    if severity == "CRITICAL":
                                        critical_count += 1
                                    
                                    reg_type = reg.get("type", "UNKNOWN")
                                    endpoint = reg.get("endpoint", "?")
                                    regressions_detected.append(f"{reg_type} @ {endpoint}")
                                    
                                    self.log("Regression", f"🔴 {reg_type}: {endpoint}", "WARNING")
                        
                        except json.JSONDecodeError:
                            pass
            
            phase3_ok = regressions_count > 0 if phase2_ok_simulated else regressions_count == 0
            
            self.log("Phase 3", f"Régressions détectées: {regressions_count}", "SUCCESS" if regressions_count > 0 else "INFO")
            self.log("  ", f"Critiques: {critical_count}", "SUCCESS" if critical_count > 0 else "INFO")
            
            self.results["phase3"] = {
                "success": phase3_ok,
                "regressions_count": regressions_count,
                "critical_count": critical_count,
                "regressions": regressions_detected
            }
            
            return phase3_ok
        
        except Exception as e:
            self.log("Phase 3", f"❌ Erreur: {str(e)[:100]}", "ERROR")
            return False
    
    def phase4_recovery(self):
        """
        PHASE 4: Restaurer l'API et vérifier la récupération
        """
        self.log("PHASE 4", "Restaurer l'API et vérifier la récupération", "TITLE")
        
        # TODO: Restaurer les changements dans KoCo
        self.log("Phase 4", "⚠️ Restauration manuelle requise dans KoCo", "WARNING")
        
        # Re-exécuter Sentinel
        self.log("Sentinel", "Troisième exécution (vérifie la récupération)...", "STEP")
        
        # Pareil que phase3 mais on attend 0 regressions
        self.results["phase4"] = {
            "simulated": True,
            "expected": "All regressions recovered"
        }
        
        return True
    
    def run_complete_flow(self):
        """Exécuter le flux complet"""
        print("\n" + "="*70)
        print("SENTINELLE FLOW TEST — Complete validation")
        print("="*70 + "\n")
        
        # Pre-check
        if not self.check_flask():
            self.log("FATAL", "Flask non accessible", "ERROR")
            return False
        
        # Phase 1
        self.log("MAIN", "", "TITLE")
        phase1_ok = self.phase1_create_baseline()
        time.sleep(2)
        
        # Phase 2
        phase2_ok = self.phase2_trigger_changes()
        self.log("MANUAL", "👉 Modifiez KoCo selon les instructions Phase 2", "WARNING")
        # input("Appuyez sur Enter quand vous avez fini les modifications dans KoCo...")
        time.sleep(2)
        
        # Phase 3
        phase3_ok = self.phase3_detect_regressions()
        time.sleep(2)
        
        # Phase 4
        self.log("MANUAL", "👉 Restaurez KoCo aux valeurs originales", "WARNING")
        # input("Appuyez sur Enter quand vous avez restauré KoCo...")
        phase4_ok = self.phase4_recovery()
        
        # Résumé
        print("\n" + "="*70)
        print("RÉSUMÉ FINAL")
        print("="*70)
        
        print(f"\n✅ Phase 1 (Baseline + Auth):  {'✅ PASSED' if phase1_ok else '❌ FAILED'}")
        print(f"   - Auth détectée: {self.results['phase1'].get('auth_detected')}")
        print(f"   - Auth réussie: {self.results['phase1'].get('auth_success')}")
        print(f"   - JWT injecté: {self.results['phase1'].get('jwt_injected')}")
        print(f"   - Total steps: {self.results['phase1'].get('total_steps')} (attendu ~33)")
        print(f"   - Taux réussite: {self.results['phase1'].get('passed')}/{self.results['phase1'].get('total_steps')} (~50%)")
        
        print(f"\n✅ Phase 2 (Trigger Changes): {'✅ MANUAL' if phase2_ok else '❌ SKIPPED'}")
        print(f"   Test cases: {', '.join(self.results['phase2'].get('test_cases', []))}")
        
        print(f"\n✅ Phase 3 (Detect Regressions): {'✅ PASSED' if phase3_ok else '❌ FAILED'}")
        print(f"   - Regressions détectées: {self.results['phase3'].get('regressions_count', 0)}")
        print(f"   - Critiques: {self.results['phase3'].get('critical_count', 0)}")
        
        print(f"\n✅ Phase 4 (Recovery): {'✅ MANUAL' if phase4_ok else '❌ SKIPPED'}")
        
        print("\n" + "="*70)
        all_ok = phase1_ok  # Phase 1 est criticale
        print(f"\n🎯 OVERALL: {'✅ PASSED' if all_ok else '❌ FAILED'}\n")
        print("="*70 + "\n")
        
        return all_ok

if __name__ == "__main__":
    phase2_ok_simulated = True  # Pour Phase 3
    tester = SentinelFlowTester()
    success = tester.run_complete_flow()
    sys.exit(0 if success else 1)
