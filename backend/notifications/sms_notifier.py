"""
Google Voice SMS notifier via email gateway.
Google Voice forwards emails sent to {10digit}@txt.voice.google.com as SMS.

Requirements:
  - GV_SENDER_EMAIL: your Gmail address
  - GV_SENDER_PASS:  Gmail App Password (NOT your login password)
    → Gmail Settings > Security > 2-Step Verification > App Passwords
  - GV_PHONE_NUMBER: your 10-digit Google Voice number (digits only)
"""
import smtplib
from email.mime.text import MIMEText
from config import (
    GV_SMTP_HOST, GV_SMTP_PORT,
    GV_SENDER_EMAIL, GV_SENDER_PASS, GV_PHONE_NUMBER
)
from db.models import StrategyCard

GV_GATEWAY = "txt.voice.google.com"


def _can_send_sms() -> bool:
    return bool(GV_SENDER_EMAIL and GV_SENDER_PASS and GV_PHONE_NUMBER)


def send_sms_alert(card: StrategyCard) -> bool:
    """
    Send a short SMS alert for a high-scoring strategy card.
    Google Voice SMS max length ~160 chars, so we keep it tight.
    """
    if not _can_send_sms():
        print("[SMS] Google Voice credentials not configured — skipping")
        return False

    # Compact message: fits in 1-2 SMS segments
    score_label = "🔥HIGH" if card.total_score >= 0.80 else "📊MED"
    message = (
        f"[AlgoResearch {score_label}]\n"
        f"{card.strategy_type.upper()} | {card.asset_class}\n"
        f"{card.title[:80]}\n"
        f"Score:{card.total_score:.2f} | {card.source_url[:50]}"
    )

    to_addr = f"{GV_PHONE_NUMBER}@{GV_GATEWAY}"

    try:
        msg = MIMEText(message)
        msg["Subject"] = ""          # GV ignores subject for SMS
        msg["From"]    = GV_SENDER_EMAIL
        msg["To"]      = to_addr

        with smtplib.SMTP(GV_SMTP_HOST, GV_SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(GV_SENDER_EMAIL, GV_SENDER_PASS)
            server.sendmail(GV_SENDER_EMAIL, [to_addr], msg.as_string())

        print(f"[SMS] Alert sent to {GV_PHONE_NUMBER}")
        return True

    except smtplib.SMTPAuthenticationError:
        print("[SMS] Auth failed — check Gmail App Password (not your regular password)")
        return False
    except Exception as e:
        print(f"[SMS] Failed: {e}")
        return False


def send_sms_summary(new_cards: int) -> bool:
    """Send a brief scan summary SMS."""
    if not _can_send_sms() or new_cards == 0:
        return False

    message = f"[AlgoResearch] Scan complete: {new_cards} new strategy cards. Check dashboard."
    to_addr = f"{GV_PHONE_NUMBER}@{GV_GATEWAY}"

    try:
        msg = MIMEText(message)
        msg["Subject"] = ""
        msg["From"]    = GV_SENDER_EMAIL
        msg["To"]      = to_addr

        with smtplib.SMTP(GV_SMTP_HOST, GV_SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(GV_SENDER_EMAIL, GV_SENDER_PASS)
            server.sendmail(GV_SENDER_EMAIL, [to_addr], msg.as_string())
        return True
    except Exception as e:
        print(f"[SMS] Summary failed: {e}")
        return False
