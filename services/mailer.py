"""E-posta gönderimi (Gmail SMTP, uygulama şifresiyle). Standart kütüphane; ek paket gerekmez.

Gizli ayarlar (.streamlit/secrets.toml veya hosting panelinde):
[email]
smtp_host = "smtp.gmail.com"
smtp_port = 465
username  = "planlama.hesabi@gmail.com"
password  = "uygulama-sifresi-16-karakter"
sender    = "Personel Planlama <planlama.hesabi@gmail.com>"
"""
import smtplib
from email.message import EmailMessage
from typing import Callable, Optional


def make_sender(cfg: dict, smtp_factory: Optional[Callable] = None) -> Callable[[str, str, str], None]:
    """(alıcı, konu, metin) -> None. smtp_factory test için değiştirilebilir."""
    factory = smtp_factory or smtplib.SMTP_SSL
    required = ("smtp_host", "smtp_port", "username", "password", "sender")
    missing = [k for k in required if not cfg.get(k)]
    if missing:
        raise ValueError(f"E-posta ayarları eksik: {', '.join(missing)}")

    def send(to: str, subject: str, body: str) -> None:
        msg = EmailMessage()
        msg["From"] = cfg["sender"]
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        with factory(cfg["smtp_host"], int(cfg["smtp_port"])) as smtp:
            smtp.login(cfg["username"], cfg["password"])
            smtp.send_message(msg)
    return send
