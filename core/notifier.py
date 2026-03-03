"""
core/notifier.py
Notifications des résultats critiques — Slack, Discord, Email.
Pattern de souscription avec seuils de détection.
"""

import os
import json
import time
from typing import Optional, Callable, Dict
from datetime import datetime


# ── Notifications Slack ────────────────────────────────────────────────────

class SlackNotifier:
    """Envoie les résultats critiques à un webhook Slack."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def _send(self, payload: dict) -> bool:
        """Envoie le payload JSON à Slack."""
        try:
            import requests
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            return resp.status_code in (200, 204)
        except ImportError:
            raise ImportError(
                "Module 'requests' manquant pour Slack notifications.\n"
                "Installez-le avec : pip install requests"
            )
        except Exception as e:
            print(f"⚠️  Erreur Slack: {e}")
            return False

    def notify_security_vulns(self, base_url: str, score: dict, vulns: list) -> bool:
        """Alerte les vulnérabilités critiques/high."""
        if not vulns:
            return True

        critical = [v for v in vulns if v.get("severity") == "CRITICAL"]
        high = [v for v in vulns if v.get("severity") == "HIGH"]

        if not (critical or high):
            return True  # Pas assez grave pour notifier

        grade = score.get("grade", "?")
        grade_emoji = {"A": "✅", "B": "🟢", "C": "🟡", "D": "🟠", "F": "🔴"}.get(grade, "?")

        vuln_text = "\n".join([
            f"  • [{v.get('severity')}] {v.get('name', v.get('description', ''))}  ({v.get('endpoint', '?')})"
            for v in critical + high
        ])

        payload = {
            "text": f"🔴 **Vulnérabilités détectées** — {base_url}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"🔍 *Audit de sécurité OWASP*\n"
                            f"URL: `{base_url}`\n"
                            f"Score: {score.get('score', 0)}/100  {grade_emoji} {grade}\n"
                            f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
                        )
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"🚨 {len(critical)} CRITICAL  |  ⚠️ {len(high)} HIGH\n```\n{vuln_text}\n```"
                    }
                }
            ]
        }
        return self._send(payload)

    def notify_sentinel_critical(self, base_url: str, regressions: list, summary: dict) -> bool:
        """Alerte si régressions critiques détectées."""
        critical = [r for r in regressions if r.get("severity") == "CRITICAL"]

        if not critical:
            return True

        reg_text = "\n".join([
            f"  • {r.get('label', r.get('type', ''))}  ({r.get('endpoint', '?')})"
            for r in critical[:5]  # Limiter à 5 pour ne pas surcharger
        ])

        payload = {
            "text": f"🔴 **Régressions critiques détectées** — {base_url}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f"👁 *Mode Sentinelle — Alerte Régression*\n"
                            f"URL: `{base_url}`\n"
                            f"Santé: {summary.get('health_status', '?')}\n"
                            f"⏰ {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
                        )
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"🚨 {len(critical)} régressions critiques détectées\n```\n{reg_text}\n```"
                    }
                }
            ]
        }
        return self._send(payload)


# ── Notifications Discord ──────────────────────────────────────────────────

class DiscordNotifier:
    """Envoie les résultats critiques à un webhook Discord."""

    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def _send(self, payload: dict) -> bool:
        """Envoie le payload JSON à Discord."""
        try:
            import requests
            resp = requests.post(self.webhook_url, json=payload, timeout=5)
            return resp.status_code in (200, 204)
        except ImportError:
            raise ImportError(
                "Module 'requests' manquant pour Discord notifications.\n"
                "Installez-le avec : pip install requests"
            )
        except Exception as e:
            print(f"⚠️  Erreur Discord: {e}")
            return False

    def notify_security_vulns(self, base_url: str, score: dict, vulns: list) -> bool:
        """Alerte les vulnérabilités critiques/high."""
        if not vulns:
            return True

        critical = [v for v in vulns if v.get("severity") == "CRITICAL"]
        high = [v for v in vulns if v.get("severity") == "HIGH"]

        if not (critical or high):
            return True

        grade = score.get("grade", "?")
        grade_color = {"A": 0x2ecc71, "B": 0x27ae60, "C": 0xf39c12, "D": 0xe74c3c, "F": 0xc0392b}.get(grade, 0x95a5a6)

        vuln_fields = [
            {
                "name": f"[{v.get('severity')}] {v.get('name', v.get('description', ''))}",
                "value": f"Endpoint: `{v.get('endpoint', '?')}`\n{v.get('message', '')[:80]}",
                "inline": False
            }
            for v in (critical + high)[:10]  # Limiter à 10
        ]

        payload = {
            "username": "QA Gemini — Audit Sécurité",
            "avatar_url": "https://cdn-icons-png.flaticon.com/512/6195/6195698.png",
            "embeds": [
                {
                    "title": "🔍 Vulnérabilités détectées",
                    "description": f"```\n{base_url}\n```",
                    "color": grade_color,
                    "fields": [
                        {
                            "name": "Score",
                            "value": f"{score.get('score', 0)}/100  Grade {grade}",
                            "inline": True
                        },
                        {
                            "name": "Sévérité",
                            "value": f"🔴 {len(critical)} CRITICAL  |  🟠 {len(high)} HIGH",
                            "inline": True
                        },
                        {
                            "name": "Détail",
                            "value": f"Total: {len(critical + high)}  |  Timestamp: {datetime.now().strftime('%H:%M:%S')}",
                            "inline": False
                        }
                    ] + vuln_fields,
                    "timestamp": datetime.now().isoformat()
                }
            ]
        }
        return self._send(payload)

    def notify_sentinel_critical(self, base_url: str, regressions: list, summary: dict) -> bool:
        """Alerte si régressions critiques détectées."""
        critical = [r for r in regressions if r.get("severity") == "CRITICAL"]

        if not critical:
            return True

        reg_fields = [
            {
                "name": f"[CRITICAL] {r.get('label', r.get('type', ''))}",
                "value": f"Endpoint: `{r.get('endpoint', '?')}`\n{r.get('details', '')[:60]}",
                "inline": False
            }
            for r in critical[:8]
        ]

        payload = {
            "username": "QA Gemini — Sentinelle",
            "avatar_url": "https://cdn-icons-png.flaticon.com/512/4436/4436481.png",
            "embeds": [
                {
                    "title": "👁 Régressions critiques détectées",
                    "description": f"```\n{base_url}\n```",
                    "color": 0xc0392b,
                    "fields": [
                        {
                            "name": "Santé",
                            "value": summary.get("health_status", "?"),
                            "inline": True
                        },
                        {
                            "name": "Total",
                            "value": f"{len(critical)} / {summary.get('regressions_total', '?')}",
                            "inline": True
                        },
                        {
                            "name": "Résumé",
                            "value": f"✅ {summary.get('passed', 0)}  ❌ {summary.get('failed', 0)}  Régressions: {summary.get('regressions_total', 0)}",
                            "inline": False
                        }
                    ] + reg_fields,
                    "timestamp": datetime.now().isoformat()
                }
            ]
        }
        return self._send(payload)


# ── Notifications Email ────────────────────────────────────────────────────

class EmailNotifier:
    """Envoie les résultats critiques par email via SMTP."""

    def __init__(self, smtp_server: str, smtp_port: int, from_addr: str,
                 from_password: str, to_addrs: list):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.from_addr = from_addr
        self.from_password = from_password
        self.to_addrs = to_addrs

    def _send(self, subject: str, body: str, html: bool = False) -> bool:
        """Envoie un email via SMTP."""
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.from_addr
            msg["To"] = ", ".join(self.to_addrs)

            mime_type = "html" if html else "plain"
            msg.attach(MIMEText(body, mime_type))

            with smtplib.SMTP_SSL(self.smtp_server, self.smtp_port, timeout=5) as server:
                server.login(self.from_addr, self.from_password)
                server.sendmail(self.from_addr, self.to_addrs, msg.as_string())
            return True

        except ImportError:
            raise ImportError("Modules email/smtplib non disponibles (stdlib).")
        except Exception as e:
            print(f"⚠️  Erreur Email: {e}")
            return False

    def notify_security_vulns(self, base_url: str, score: dict, vulns: list) -> bool:
        """Alerte les vulnérabilités critiques/high."""
        if not vulns:
            return True

        critical = [v for v in vulns if v.get("severity") == "CRITICAL"]
        high = [v for v in vulns if v.get("severity") == "HIGH"]

        if not (critical or high):
            return True

        grade = score.get("grade", "?")
        vuln_rows = "\n".join([
            f"  • [{v.get('severity')}] {v.get('name', v.get('description', ''))} — {v.get('endpoint', '?')}"
            for v in (critical + high)[:20]
        ])

        body = f"""
Audit de sécurité OWASP — Vulnérabilités détectées

URL: {base_url}
Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
Score: {score.get('score', 0)}/100  Grade {grade}

RÉSUMÉ:
  • Nombre total: {len(critical + high)}
  • 🔴 CRITICAL: {len(critical)}
  • 🟠 HIGH: {len(high)}

DÉTAIL:
{vuln_rows}

Consultez le rapport complet pour plus de détails.
"""

        subject = f"🔴 Alerte sécurité — {len(critical)} vulnérabilités CRITICAL détectées"
        return self._send(subject, body, html=False)

    def notify_sentinel_critical(self, base_url: str, regressions: list, summary: dict) -> bool:
        """Alerte si régressions critiques détectées."""
        critical = [r for r in regressions if r.get("severity") == "CRITICAL"]

        if not critical:
            return True

        reg_rows = "\n".join([
            f"  • {r.get('label', r.get('type', ''))} — {r.get('endpoint', '?')}"
            for r in critical[:20]
        ])

        body = f"""
Mode Sentinelle — Régressions kritiques détectées

URL: {base_url}
Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
Santé: {summary.get('health_status', '?')}

RÉSUMÉ:
  • Total régressions: {summary.get('regressions_total', 0)}
  • 🔴 CRITICAL: {len(critical)}
  • ✅ Étapes passées: {summary.get('passed', 0)}
  • ❌ Étapes échouées: {summary.get('failed', 0)}

DÉTAIL:
{reg_rows}

Consultez le rapport complet pour plus de détails.
"""

        subject = f"🔴 Alerte Sentinelle — {len(critical)} régressions CRITICAL détectées"
        return self._send(subject, body, html=False)

    def notify_degradation(self, base_url: str, degradation: dict) -> bool:
        """Alerte en cas de dégradation de score/métrique détectée."""
        if not degradation.get('degraded'):
            return True
        
        metric = degradation.get('metric', 'unknown')
        prev = degradation.get('previous_avg', 0)
        curr = degradation.get('current_avg', 0)
        pct = degradation.get('degradation_pct', 0)
        days = degradation.get('days', 7)
        
        body = f"""
⚠️  Dégradation détectée — Alerte de qualité

URL: {base_url}
Métrique: {metric}
Période: {days} derniers jours

DÉTAIL:
  • Valeur précédente: {prev}
  • Valeur actuelle: {curr}
  • Dégradation: {pct}%

RECOMMANDATIONS:
  1. Consultez la tendance dans le dashboard
  2. Vérifiez les derniers tests exécutés
  3. Analysez les changements de code récents
  4. Envisagez une analyse de régression

Généré le: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}
"""
        
        subject = f"⚠️  Alerte dégradation — {metric} a baissé de {pct}%"
        return self._send(subject, body, html=False)


# ── Orchestrateur Notifier ─────────────────────────────────────────────────

class Notifier:
    """Orchestrateur de notifications — agrège Slack, Discord, Email."""

    def __init__(self, config: dict = None):
        """
        Initialise à partir de config dict:
        {
            'slack': {'webhook_url': '...'},
            'discord': {'webhook_url': '...'},
            'email': {
                'smtp_server': 'smtp.gmail.com',
                'smtp_port': 465,
                'from_addr': 'alerts@example.com',
                'from_password': 'pwd',
                'to_addrs': ['admin@example.com']
            }
        }
        """
        self.config = config or {}
        self._slack = None
        self._discord = None
        self._email = None

        self._init_slack()
        self._init_discord()
        self._init_email()

    def _init_slack(self):
        """Initialise Slack si configué."""
        try:
            cfg = self.config.get("slack", {})
            if cfg.get("webhook_url"):
                self._slack = SlackNotifier(cfg["webhook_url"])
        except Exception as e:
            print(f"⚠️  Slack init failed: {e}")

    def _init_discord(self):
        """Initialise Discord si configuré."""
        try:
            cfg = self.config.get("discord", {})
            if cfg.get("webhook_url"):
                self._discord = DiscordNotifier(cfg["webhook_url"])
        except Exception as e:
            print(f"⚠️  Discord init failed: {e}")

    def _init_email(self):
        """Initialise Email si configuré."""
        try:
            cfg = self.config.get("email", {})
            required = ["smtp_server", "smtp_port", "from_addr", "from_password", "to_addrs"]
            if all(cfg.get(k) for k in required):
                self._email = EmailNotifier(
                    cfg["smtp_server"],
                    int(cfg["smtp_port"]),
                    cfg["from_addr"],
                    cfg["from_password"],
                    cfg["to_addrs"]
                )
        except Exception as e:
            print(f"⚠️  Email init failed: {e}")

    def notify_security_vulns(self, base_url: str, score: dict, vulns: list) -> dict:
        """
        Notifie les vulnérabilités critiques/high via tous les canaux configurés.
        
        Returns:
            dict: {
                'slack': True/False,
                'discord': True/False,
                'email': True/False,
                'sent_to': [list of channels]
            }
        """
        results = {
            "slack": False,
            "discord": False,
            "email": False,
            "sent_to": []
        }

        if self._slack:
            try:
                if self._slack.notify_security_vulns(base_url, score, vulns):
                    results["slack"] = True
                    results["sent_to"].append("slack")
            except Exception as e:
                print(f"⚠️  Slack notify failed: {e}")

        if self._discord:
            try:
                if self._discord.notify_security_vulns(base_url, score, vulns):
                    results["discord"] = True
                    results["sent_to"].append("discord")
            except Exception as e:
                print(f"⚠️  Discord notify failed: {e}")

        if self._email:
            try:
                if self._email.notify_security_vulns(base_url, score, vulns):
                    results["email"] = True
                    results["sent_to"].append("email")
            except Exception as e:
                print(f"⚠️  Email notify failed: {e}")

        return results

    def notify_sentinel_critical(self, base_url: str, regressions: list, summary: dict) -> dict:
        """
        Notifie les régressions critiques via tous les canaux configurés.
        
        Returns: dict with channel status as above
        """
        results = {
            "slack": False,
            "discord": False,
            "email": False,
            "sent_to": []
        }

        if self._slack:
            try:
                if self._slack.notify_sentinel_critical(base_url, regressions, summary):
                    results["slack"] = True
                    results["sent_to"].append("slack")
            except Exception as e:
                print(f"⚠️  Slack notify failed: {e}")

        if self._discord:
            try:
                if self._discord.notify_sentinel_critical(base_url, regressions, summary):
                    results["discord"] = True
                    results["sent_to"].append("discord")
            except Exception as e:
                print(f"⚠️  Discord notify failed: {e}")

        if self._email:
            try:
                if self._email.notify_sentinel_critical(base_url, regressions, summary):
                    results["email"] = True
                    results["sent_to"].append("email")
            except Exception as e:
                print(f"⚠️  Email notify failed: {e}")

        return results
    def notify_degradation(self, base_url: str, degradation: dict) -> dict:
        """
        Notifie une dégradation de métrique détectée via tous les canaux.
        
        Args:
            base_url: URL cible
            degradation: dict retourné par history_db.analyze_degradation()
        
        Returns:
            dict: {slack, discord, email, sent_to}
        """
        if not degradation.get('degraded'):
            return {"slack": False, "discord": False, "email": False, "sent_to": []}
        
        results = {
            "slack": False,
            "discord": False,
            "email": False,
            "sent_to": []
        }

        # Note: Slack et Discord ne supportent pas notify_degradation() pour l'instant
        # Seul Email implémente cette alerte
        
        if self._email:
            try:
                if self._email.notify_degradation(base_url, degradation):
                    results["email"] = True
                    results["sent_to"].append("email")
            except Exception as e:
                print(f"⚠️  Email degradation notify failed: {e}")

        return results