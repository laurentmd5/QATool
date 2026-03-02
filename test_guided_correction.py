#!/usr/bin/env python3
"""
test_guided_correction.py
Script de test rapide du mode "Correction Guidée"

Usage:
  python test_guided_correction.py
"""

import json
from core.fix_advisor import FixAdvisor

def test_fix_generation():
    """Test la génération de fixes."""
    print("🧪 Test du mode 'Correction Guidée'\n")
    print("=" * 70)
    
    # Mock une vulnérabilité
    vuln = {
        "check_id": "A01-001",
        "name": "Accès sans authentification à /admin",
        "severity": "CRITICAL",
        "endpoint": "/admin",
        "description": "La route /admin est accessible sans authentification",
        "message": "Accès non autorisé ! HTTP 200 — la ressource est exposée",
        "vuln_details": "Page d'admin retournée sans validation de rôle"
    }
    
    print(f"\n📋 Vulnérabilité détectée:")
    print(f"   Endpoint: {vuln['endpoint']}")
    print(f"   Sévérité: {vuln['severity']}")
    print(f"   Description: {vuln['description']}")
    
    print("\n" + "=" * 70)
    print("🔧 Génération d'une fix par Gemini...")
    print("=" * 70)
    
    # Note: requiert GEMINI_API_KEY configurée
    advisor = FixAdvisor()
    
    if not advisor.is_configured():
        print("\n⚠️  GEMINI_API_KEY non configurée")
        print("   Configurez d'abord : export GEMINI_API_KEY='AIzaSy...'")
        print("\n📝 Exemple de structure fix (sans appel Gemini):\n")
        
        # Affiche un exemple
        example_fix = {
            "fix_id": "FIX-A01-001",
            "vulnerability_type": "Broken Access Control",
            "severity": "CRITICAL",
            "endpoint": "/admin",
            "root_cause": "Pas de vérification de rôle utilisateur",
            "affected_code": """@app.route('/admin')
def admin_panel():
    return render_template('admin.html')  # ❌ Pas d'auth""",
            "fixed_code": """from functools import wraps
def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get('user_id') or session.get('role') != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return wrapper

@app.route('/admin')
@admin_required
def admin_panel():
    return render_template('admin.html')  # ✅ Protégé""",
            "explanation": "Ajouter un décorateur Flask pour vérifier le rôle utilisateur avant d'accorder l'accès à la route",
            "test_case": "Accéder à /admin sans token admin → doit retourner 403 Forbidden",
            "references": ["OWASP A01:2021", "Flask Security Best Practices"]
        }
        
        print("Exemple de réponse FixAdvisor:")
        print(json.dumps(example_fix, indent=2, ensure_ascii=False))
        
        print("\n" + "=" * 70)
        print("📊 Structure d'une fix générée:\n")
        print("fix_id          : ID unique de la fix")
        print("vulnerability_type : Type de vuln (ex: 'Broken Access Control')")
        print("severity        : CRITICAL, HIGH, MEDIUM, LOW")
        print("endpoint        : Route Flask/Django vulnérable")
        print("root_cause      : Cause racine du problème")
        print("affected_code   : Code vulnérable (AVANT)")
        print("fixed_code      : Code corrigé (APRÈS)")
        print("explanation     : Explique la solution")
        print("test_case       : Comment tester que la vuln est corrigée")
        print("references      : Références OWASP/Best practices")
        
    else:
        # Appel réel à Gemini (si configuré)
        try:
            fix = advisor.generate_fix(vuln, app_framework="flask")
            print("\n✅ Fix générée avec succès:\n")
            print(json.dumps(fix, indent=2, ensure_ascii=False))
        except Exception as e:
            print(f"\n❌ Erreur: {e}")
    
    print("\n" + "=" * 70)
    print("💡 Affichage CLI (exemple):\n")
    
    example_cli_output = """
════════════════════════════════════════════════════════════════════════════════
📋 Guide de Remédiation — Code Corrigé
════════════════════════════════════════════════════════════════════════════════

  [RED]█[/RED] 1. [RED]CRITICAL[/RED] Broken Access Control
     Endpoint: /admin
     Cause: Pas de vérification de rôle utilisateur
     
     ┌─ ❌ AVANT (Vulnérable) ─────────────────────────────────────┐
     │ @app.route('/admin')                                        │
     │ def admin_panel():                                          │
     │     return render_template('admin.html')  # ❌ VULN         │
     └─────────────────────────────────────────────────────────────┘
     
     ┌─ ✅ APRÈS (Corrigé) ───────────────────────────────────────┐
     │ from functools import wraps                                 │
     │ def admin_required(f):                                      │
     │     @wraps(f)                                               │
     │     def wrapper(*args, **kwargs):                           │
     │         if not session.get('role') == 'admin':             │
     │             abort(403)                                      │
     │         return f(*args, **kwargs)                           │
     │     return wrapper                                          │
     │                                                              │
     │ @app.route('/admin')                                        │
     │ @admin_required                                             │
     │ def admin_panel():                                          │
     │     return render_template('admin.html')  # ✅ OK           │
     └─────────────────────────────────────────────────────────────┘
     
     [dim]💡 Explication: Ajouter un décorateur pour vérifier...[/dim]
     [dim]🧪 Test: Accès sans token admin → doit retourner 403[/dim]
     [dim]📚 OWASP A01:2021 • Flask Security Best Practices[/dim]
"""
    print(example_cli_output)
    
    print("\n" + "=" * 70)
    print("✅ Processus complet du mode 'Correction Guidée':\n")
    print("1. Audit de sécurité détecte vulnérabilités")
    print("2. FixAdvisor appelle Gemini pour générer des fixes")
    print("3. CLI affiche le 'Guide de Remédiation' (vs terminal)")
    print("4. PDF report inclut la section 'Guide de Remédiation'")
    print("5. Web UI affiche onglet 'Fixes' avec code avant/après")
    print("\n" + "=" * 70)
    print("🎯 Résultat: Rapport d'audit → Actions concrètes (code exact)")
    print("=" * 70)

if __name__ == "__main__":
    test_fix_generation()
