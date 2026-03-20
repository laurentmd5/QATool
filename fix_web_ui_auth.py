#!/usr/bin/env python3
"""
Fix web_ui.py auth error logging - move JWT injection out of else block
"""

import re

# Read the file
with open('interfaces/web_ui.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Pattern to find the problematic section
old_pattern = r"""if auth_result\['success'\]:
                                # Streamer les résultats du login
                                if auth_result\.get\('login_result'\):
                                    login = auth_result\['login_result'\]
                                    login_status = login\.get\('response_status', '\?'\)
                                    yield sse_event\(\{
                                        "type": "auth_step",
                                        "result": \{
                                            'step': 'login',
                                            'status': 'PASS',
                                            'message': f"POST \{auth_routes\['login'\]\['path'\]\} → \{login_status\}",
                                            'status_code': login_status
                                        \}
                                    \}\)
                            else:
                                # Auth failed — log explicit error details
                                error_detail = auth_result\.get\('error', 'Raison inconnue'\)
                                login_path = auth_routes\.get\('login', \{\}\)\.get\('path', '/auth/token/'\)
                                yield sse_event\(\{
                                    "type": "auth_warning",
                                    "message": f"⚠️ Login échoué \(\{login_path\}\): \{error_detail\}"
                                \}\)
                                
                                yield sse_event\(\{
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu → injecté comme Bearer"
                                \}\)
                                try:
                                    auth_scheme = parser\.detect_auth_scheme\(spec\)
                                    injection_result = executor\.inject_token\(
                                        token=auth_result\['token'\],
                                        auth_scheme=auth_scheme
                                    \)
                                    yield sse_event\(\{
                                        "type": "status",
                                        "message": f"🔑 \{injection_result\['message'\]\}"
                                    \}\)
                                except Exception as inject_err:
                                    # _inject_bearer_token\(\) déjà appelé par _try_auth_once\(\) — fallback OK
                                    pass"""

new_replacement = """if auth_result['success']:
                                # Streamer les résultats du login
                                if auth_result.get('login_result'):
                                    login = auth_result['login_result']
                                    login_status = login.get('response_status', '?')
                                    yield sse_event({
                                        "type": "auth_step",
                                        "result": {
                                            'step': 'login',
                                            'status': 'PASS',
                                            'message': f"POST {auth_routes['login']['path']} → {login_status}",
                                            'status_code': login_status
                                        }
                                    })
                                
                                yield sse_event({
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu → injecté comme Bearer"
                                })
                                try:
                                    auth_scheme = parser.detect_auth_scheme(spec)
                                    injection_result = executor.inject_token(
                                        token=auth_result['token'],
                                        auth_scheme=auth_scheme
                                    )
                                    yield sse_event({
                                        "type": "status",
                                        "message": f"🔑 {injection_result['message']}"
                                    })
                                except Exception as inject_err:
                                    # _inject_bearer_token() déjà appelé par _try_auth_once() — fallback OK
                                    pass
                            else:
                                # Auth failed — log explicit error details
                                error_detail = auth_result.get('error', 'Raison inconnue')
                                login_path = auth_routes.get('login', {}).get('path', '/auth/token/')
                                yield sse_event({
                                    "type": "auth_warning",
                                    "message": f"⚠️ Login échoué ({login_path}): {error_detail}"
                                })"""

#Simple string replace (non-regex)
old_section_simple = '''                            if auth_result['success']:
                                # Streamer les résultats du login
                                if auth_result.get('login_result'):
                                    login = auth_result['login_result']
                                    login_status = login.get('response_status', '?')
                                    yield sse_event({
                                        "type": "auth_step",
                                        "result": {
                                            'step': 'login',
                                            'status': 'PASS',
                                            'message': f"POST {auth_routes['login']['path']} → {login_status}",
                                            'status_code': login_status
                                        }
                                    })
                            else:
                                # Auth failed — log explicit error details
                                error_detail = auth_result.get('error', 'Raison inconnue')
                                login_path = auth_routes.get('login', {}).get('path', '/auth/token/')
                                yield sse_event({
                                    "type": "auth_warning",
                                    "message": f"⚠️ Login échoué ({login_path}): {error_detail}"
                                })
                                
                                yield sse_event({
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu → injecté comme Bearer"
                                })
                                try:
                                    auth_scheme = parser.detect_auth_scheme(spec)
                                    injection_result = executor.inject_token(
                                        token=auth_result['token'],
                                        auth_scheme=auth_scheme
                                    )
                                    yield sse_event({
                                        "type": "status",
                                        "message": f"🔑 {injection_result['message']}"
                                    })
                                except Exception as inject_err:
                                    # _inject_bearer_token() déjà appelé par _try_auth_once() — fallback OK
                                    pass'''

new_section = '''                            if auth_result['success']:
                                # Streamer les résultats du login
                                if auth_result.get('login_result'):
                                    login = auth_result['login_result']
                                    login_status = login.get('response_status', '?')
                                    yield sse_event({
                                        "type": "auth_step",
                                        "result": {
                                            'step': 'login',
                                            'status': 'PASS',
                                            'message': f"POST {auth_routes['login']['path']} → {login_status}",
                                            'status_code': login_status
                                        }
                                    })
                                
                                yield sse_event({
                                    "type": "auth_success",
                                    "message": f"✅ JWT obtenu → injecté comme Bearer"
                                })
                                try:
                                    auth_scheme = parser.detect_auth_scheme(spec)
                                    injection_result = executor.inject_token(
                                        token=auth_result['token'],
                                        auth_scheme=auth_scheme
                                    )
                                    yield sse_event({
                                        "type": "status",
                                        "message": f"🔑 {injection_result['message']}"
                                    })
                                except Exception as inject_err:
                                    # _inject_bearer_token() déjà appelé par _try_auth_once() — fallback OK
                                    pass
                            else:
                                # Auth failed — log explicit error details
                                error_detail = auth_result.get('error', 'Raison inconnue')
                                login_path = auth_routes.get('login', {}).get('path', '/auth/token/')
                                yield sse_event({
                                    "type": "auth_warning",
                                    "message": f"⚠️ Login échoué ({login_path}): {error_detail}"
                                })'''

if old_section_simple in content:
    content = content.replace(old_section_simple, new_section)
    print("✅ Fix applied successfully to web_ui.py")
    
    # Write back
    with open('interfaces/web_ui.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ File saved")
else:
    print("❌ Pattern not found - checking file content...")
    # Try to find the pattern
    if "if auth_result['success']:" in content:
        print("✓ Found auth_result check")
        idx = content.find("if auth_result['success']:")
        print("Context (500 chars around match):")
        print(content[max(0, idx-250):idx+500])
