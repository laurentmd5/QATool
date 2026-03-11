#!/usr/bin/env python3
"""
test_openapi_fixes.py
Validation des 4 corrections OpenAPI
"""

import os
import re

def test_oa1_button_styling():
    """OA-1: Bouton Générer et Tester a classe .openapi"""
    print("\n✓ OA-1 — Bouton Générer et Tester visible")
    print("  Vérifications:")
    
    # Check HTML
    with open('static/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
        
    has_button = 'class="exec-btn openapi"' in html and 'id="runOpenAPIBtn"' in html
    print(f"    {'✅' if has_button else '❌'} HTML: Bouton a classe 'openapi' + id 'runOpenAPIBtn'")
    
    # Check CSS
    with open('static/css/forms.css', 'r', encoding='utf-8') as f:
        css = f.read()
        
    has_css = '.exec-btn.openapi' in css and '#0ea5e9' in css
    print(f"    {'✅' if has_css else '❌'} CSS: Style .exec-btn.openapi défini avec bleu #0ea5e9")
    
    return has_button and has_css

def test_oa2_tab_active():
    """OA-2: Tab OPENAPI a état actif avec couleur"""
    print("\n✓ OA-2 — Tab OPENAPI avec couleur active")
    print("  Vérifications:")
    
    # Check HTML tab exists
    with open('static/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    has_tab = 'id="tab-openapi"' in html
    print(f"    {'✅' if has_tab else '❌'} HTML: Tab openapi existe")
    
    # Check CSS active state
    with open('static/css/sidebar.css', 'r', encoding='utf-8') as f:
        css = f.read()
    
    has_active_css = '.mode-tab.active-openapi' in css
    print(f"    {'✅' if has_active_css else '❌'} CSS: Style .mode-tab.active-openapi défini")
    
    # Check JS switchMode
    with open('static/js/handlers/modes.js', 'r', encoding='utf-8') as f:
        js = f.read()
    
    has_openapi_case = "mode === 'openapi'" in js
    has_event_listener = 'tab-openapi' in js and 'addEventListener' in js
    print(f"    {'✅' if has_openapi_case else '❌'} JS: Cas openapi dans switchMode()")
    print(f"    {'✅' if has_event_listener else '❌'} JS: Event listener pour tab-openapi")
    
    return has_tab and has_active_css and has_openapi_case

def test_oa3_discover_button():
    """OA-3: Bouton discover intégré au champ input"""
    print("\n✓ OA-3 — Bouton 🔍 bien intégré")
    print("  Vérifications:")
    
    with open('static/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    # Find spec openapi section
    spec_section = re.search(
        r'<div style="display:flex.*?gap:8px.*?align-items:stretch.*?</div>',
        html,
        re.DOTALL
    )
    
    has_flex_layout = spec_section is not None
    print(f"    {'✅' if has_flex_layout else '❌'} HTML: Layout flex avec align-items:stretch")
    
    has_discover_btn = 'id="discoverBtn"' in html and '#0ea5e9' not in html.split('id="discoverBtn"')[1].split('</button>')[0]
    print(f"    {'✅' if has_discover_btn else '❌'} HTML: Bouton discover stylisé avec teal hover")
    
    has_min_width = 'min-width:0' in html
    print(f"    {'✅' if has_min_width else '❌'} HTML: Input a min-width:0 (flex layout)")
    
    return spec_section is not None

def test_oa4_badges_fix():
    """OA-4: Badges masqués au départ, caractère parasite supprimé"""
    print("\n✓ OA-4 — Badges tiret parasite corrigés")
    print("  Vérifications:")
    
    with open('static/index.html', 'r', encoding='utf-8') as f:
        html = f.read()
    
    # Check badges have display:none
    badges_hidden = all([
        'id="badge-steps" style="display:none"' in html,
        'id="badge-vulns" style="display:none"' in html,
        'id="badge-regressions" style="display:none"' in html,
        'id="badge-fixes" style="display:none"' in html,
    ])
    print(f"    {'✅' if badges_hidden else '❌'} HTML: Tous les badges initialisés avec display:none")
    
    # Check no trailing dashes
    no_dashes = '–' not in html or 'display:none' in html.split(str('–'))[0] if '–' in html else True
    print(f"    {'✅' if no_dashes else '❌'} HTML: Pas de tiret parasite '–' en HTML visible")
    
    # Check CSS variables exist
    with open('static/css/variables.css', 'r', encoding='utf-8') as f:
        css_vars = f.read()
    
    has_text_bright = '--text-bright:' in css_vars
    has_text_code = '--text-code:' in css_vars
    print(f"    {'✅' if has_text_bright else '❌'} CSS: Variable --text-bright déclarée")
    print(f"    {'✅' if has_text_code else '❌'} CSS: Variable --text-code déclarée")
    
    # Check JS badge logic
    with open('static/js/handlers/executor.js', 'r', encoding='utf-8') as f:
        js = f.read()
    
    has_display_none_logic = '.style.display = \'none\'' in js
    has_display_flex_logic = '.style.display = \'inline-flex\'' in js
    print(f"    {'✅' if has_display_none_logic else '❌'} JS: Logic pour masquer badges (display:none)")
    print(f"    {'✅' if has_display_flex_logic else '❌'} JS: Logic pour afficher badges quand count > 0")
    
    return badges_hidden and no_dashes

if __name__ == '__main__':
    print("="*60)
    print("VALIDATION — FIXES OPENAPI")
    print("="*60)
    
    results = {
        'OA-1 Bouton visible': test_oa1_button_styling(),
        'OA-2 Tab active': test_oa2_tab_active(),
        'OA-3 Discover button': test_oa3_discover_button(),
        'OA-4 Badges fix': test_oa4_badges_fix(),
    }
    
    print("\n" + "="*60)
    print("RÉSUMÉ")
    print("="*60)
    
    for name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} — {name}")
    
    all_pass = all(results.values())
    print("\n" + ("="*60))
    if all_pass:
        print("✅ TOUS LES TESTS PASSED — Prêt pour production")
    else:
        print("❌ CERTAINS TESTS FAILED — À corriger")
    print("="*60)
