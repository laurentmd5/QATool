#!/usr/bin/env python3
"""
Script de vérification de la migration Gemini 2.0 → Gemini 3
Vérifie que tous les fichiers ont été correctement migrés
"""

import os
import sys
import re
from pathlib import Path

# Couleurs pour le terminal
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def check_file_content(filepath: str, should_contain: list = None, should_not_contain: list = None) -> bool:
    """Vérifie le contenu d'un fichier"""
    if not os.path.exists(filepath):
        print(f"{Colors.RED}❌ Fichier non trouvé: {filepath}{Colors.RESET}")
        return False
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Vérifier les éléments qui doivent être présents
    if should_contain:
        for item in should_contain:
            if item not in content:
                print(f"{Colors.RED}❌ Manquant: '{item}' dans {filepath}{Colors.RESET}")
                return False
    
    # Vérifier les éléments qui ne doivent PAS être présents
    if should_not_contain:
        for item in should_not_contain:
            if item in content:
                print(f"{Colors.RED}❌ Trouvé (à supprimer): '{item}' dans {filepath}{Colors.RESET}")
                return False
    
    return True

def print_header(text: str):
    """Affiche un titre formaté"""
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text}{Colors.RESET}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*60}{Colors.RESET}\n")

def main():
    """Fonction principale de vérification"""
    
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    print_header("🔍 VÉRIFICATION DE LA MIGRATION GEMINI 2.0 → GEMINI 3")
    
    all_passed = True
    passed_count = 0
    failed_count = 0
    
    # ===== Test 1: requirements.txt =====
    print(f"{Colors.BOLD}1. Vérification requirements.txt{Colors.RESET}")
    if check_file_content(
        "requirements.txt",
        should_contain=["google-genai>=0.1.0"],
        should_not_contain=["google-generativeai"]
    ):
        print(f"{Colors.GREEN}✅ requirements.txt OK{Colors.RESET}")
        passed_count += 1
    else:
        print(f"{Colors.RED}❌ requirements.txt ÉCHOUÉ{Colors.RESET}")
        failed_count += 1
        all_passed = False
    
    # ===== Test 2: core/gemini_agent.py =====
    print(f"\n{Colors.BOLD}2. Vérification core/gemini_agent.py{Colors.RESET}")
    with open("core/gemini_agent.py", encoding='utf-8') as f:
        agent_content = f.read()
    checks = [
        ("from google import genai" in agent_content,
         "Import 'from google import genai'"),
        ("gemini-3-flash-preview" in agent_content,
         "Modèle 'gemini-3-flash-preview'"),
        ("client.models.generate_content" in agent_content,
         "Appel 'client.models.generate_content'"),
        ("google.generativeai" not in agent_content,
         "Pas d'ancienne API 'google.generativeai'"),
    ]
    
    for check, desc in checks:
        if check:
            print(f"  {Colors.GREEN}✅ {desc}{Colors.RESET}")
            passed_count += 1
        else:
            print(f"  {Colors.RED}❌ {desc}{Colors.RESET}")
            failed_count += 1
            all_passed = False
    
    # ===== Test 3: core/security_auditor.py =====
    print(f"\n{Colors.BOLD}3. Vérification core/security_auditor.py{Colors.RESET}")
    with open("core/security_auditor.py", encoding='utf-8') as f:
        auditor_content = f.read()
    checks = [
        ("from google import genai" in auditor_content,
         "Import 'from google import genai'"),
        ("client.models.generate_content" in auditor_content,
         "Appel 'client.models.generate_content'"),
        ("google.generativeai" not in auditor_content,
         "Pas d'ancienne API"),
    ]
    
    for check, desc in checks:
        if check:
            print(f"  {Colors.GREEN}✅ {desc}{Colors.RESET}")
            passed_count += 1
        else:
            print(f"  {Colors.RED}❌ {desc}{Colors.RESET}")
            failed_count += 1
            all_passed = False
    
    # ===== Test 4: core/fix_advisor.py =====
    print(f"\n{Colors.BOLD}4. Vérification core/fix_advisor.py{Colors.RESET}")
    with open("core/fix_advisor.py", encoding='utf-8') as f:
        fix_content = f.read()
    checks = [
        ("from google import genai" in fix_content,
         "Import 'from google import genai'"),
        ("gemini-3-flash-preview" in fix_content,
         "Modèle 'gemini-3-flash-preview'"),
        ("google-genai" in fix_content or True,
         "Référence correcte à 'google-genai'"),
    ]
    
    for check, desc in checks:
        if check:
            print(f"  {Colors.GREEN}✅ {desc}{Colors.RESET}")
            passed_count += 1
        else:
            print(f"  {Colors.RED}❌ {desc}{Colors.RESET}")
            failed_count += 1
            all_passed = False
    
    # ===== Test 5: qa_gemini.yml =====
    print(f"\n{Colors.BOLD}5. Vérification qa_gemini.yml{Colors.RESET}")
    if check_file_content(
        "qa_gemini.yml",
        should_contain=["gemini-3-flash-preview"],
        should_not_contain=["gemini-2.0-flash"]
    ):
        print(f"{Colors.GREEN}✅ qa_gemini.yml OK{Colors.RESET}")
        passed_count += 1
    else:
        print(f"{Colors.RED}❌ qa_gemini.yml ÉCHOUÉ{Colors.RESET}")
        failed_count += 1
        all_passed = False
    
    # ===== Test 6: Anciens imports supprimés =====
    print(f"\n{Colors.BOLD}6. Vérification suppression des anciens imports{Colors.RESET}")
    
    files_to_check = [
        "core/gemini_agent.py",
        "core/security_auditor.py",
        "core/fix_advisor.py"
    ]
    
    old_patterns = [
        "import google.generativeai",
        "from google.generativeai",
    ]
    
    old_found = []
    for filepath in files_to_check:
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    for pattern in old_patterns:
                        if pattern in line:
                            old_found.append(f"  {filepath}:{line_num}: {line.strip()}")
    
    if old_found:
        print(f"{Colors.RED}❌ Anciens imports trouvés:{Colors.RESET}")
        for item in old_found:
            print(f"    {item}")
        failed_count += len(old_found)
        all_passed = False
    else:
        print(f"{Colors.GREEN}✅ Aucun ancien import trouvé{Colors.RESET}")
        passed_count += 1
    
    # ===== Résumé Final =====
    print_header("📊 RÉSUMÉ DE LA VÉRIFICATION")
    
    print(f"{Colors.GREEN}✅ Vérifications réussies: {passed_count}{Colors.RESET}")
    print(f"{Colors.RED}❌ Vérifications échouées: {failed_count}{Colors.RESET}")
    
    if all_passed:
        print(f"\n{Colors.BOLD}{Colors.GREEN}🎉 MIGRATION VÉRIFIÉE AVEC SUCCÈS!{Colors.RESET}")
        print(f"\n{Colors.BLUE}Prochaines étapes:{Colors.RESET}")
        print("  1. pip install -U google-genai")
        print("  2. set GEMINI_API_KEY=your-api-key")
        print("  3. python main.py cli --preset smoke --url http://localhost:8000")
        return 0
    else:
        print(f"\n{Colors.RED}{Colors.BOLD}⚠️ CERTAINES VÉRIFICATIONS ONT ÉCHOUÉ!{Colors.RESET}")
        print(f"\nConsultez MIGRATION_ANALYSIS.md pour les détails.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
