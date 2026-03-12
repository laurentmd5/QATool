#!/usr/bin/env python3
"""
DEBUG: Vérifier ce qui se passe dans /run/sentinel
"""

import json
import requests
from pathlib import Path

FLASK_URL = "http://localhost:5000"
API_URL = "http://localhost:8000"
GEMINI_KEY = "test-key-for-sentinel"

print("\n" + "="*70)
print("DEBUG: /run/sentinel SSE stream")
print("="*70 + "\n")

# Appel à /run/sentinel
url = f"{FLASK_URL}/run/sentinel?url={API_URL}&key={GEMINI_KEY}&scenario=Sentinelle"
print(f"📍 URL: {url}\n")

try:
    resp = requests.get(url, stream=True, timeout=30)
    print(f"Status: {resp.status_code}\n")
    
    if resp.status_code != 200:
        print(f"❌ Erreur HTTP {resp.status_code}")
        print("Body:", resp.text[:500])
    else:
        # Parser les SSE events
        buffer = ""
        event_count = 0
        
        for chunk in resp.iter_content(decode_unicode=True):
            buffer += chunk
            
            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                
                if line.startswith("data: "):
                    try:
                        data = json.loads(line[6:])
                        event_count += 1
                        
                        # Afficher chaque event de manière lisible
                        print(f"\n--- Event {event_count} ---")
                        print(f"Type: {data.get('type')}")
                        
                        if "message" in data:
                            print(f"Message: {data['message']}")
                        
                        if "title" in data:
                            print(f"Title: {data['title']}")
                            print(f"Total: {data.get('total')}")
                        
                        if "result" in data:
                            result = data["result"]
                            print(f"Step {result.get('step')}: {result.get('endpoint')} → {result.get('status')}")
                        
                        if "error" in data:
                            print(f"❌ ERROR: {data['error']}")
                        
                        if data.get("type") == "done":
                            print(f"\n✅ DONE EVENT:")
                            print(f"Summary: {json.dumps(data.get('summary', {}), indent=2)}")
                            print(f"Regressions: {len(data.get('regressions', []))} detected")
                    
                    except json.JSONDecodeError as e:
                        print(f"JSON Parse Error: {str(e)}")
                        print(f"Line: {line[6:][:100]}")
        
        print(f"\n\n📊 Total events received: {event_count}")
        
        if event_count == 0:
            print("⚠️ No SSE events! This indicates /run/sentinel has an issue.")

except requests.exceptions.Timeout:
    print(f"❌ Timeout after 30s — Flask or API not responding")
except requests.exceptions.ConnectionError as e:
    print(f"❌ Connection Error: {str(e)}")
except Exception as e:
    print(f"❌ Error: {str(e)}")

print("\n" + "="*70 + "\n")
