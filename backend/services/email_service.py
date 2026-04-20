import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
import aiosmtplib
from config import settings

logger = logging.getLogger(__name__)


async def send_email(
    to: list[str],
    subject: str,
    html_body: str,
    attachments: list[dict] | None = None,
):
    msg = MIMEMultipart("mixed")
    msg["From"] = settings.SMTP_USER
    msg["To"] = ", ".join(to)
    msg["Subject"] = subject

    msg.attach(MIMEText(html_body, "html"))

    if attachments:
        for att in attachments:
            part = MIMEApplication(att["data"], Name=att["filename"])
            part["Content-Disposition"] = f'attachment; filename="{att["filename"]}"'
            msg.attach(part)

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USER,
            password=settings.SMTP_PASSWORD,
            start_tls=True,
        )
    except Exception as e:
        logger.error(f"Failed to send email to {to}: {e}")
        raise


async def send_invite_email(email: str, name: str, token: str, client_name: str):
    invite_url = f"{settings.FRONTEND_URL}/auth/accept-invite/{token}"
    html = f"""
    <div style="font-family: Inter, Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #0A1628; padding: 24px; text-align: center;">
            <span style="color: #E8A020; font-size: 24px;">●</span>
            <span style="color: white; font-size: 20px; font-weight: 700;"> PTI Analytics</span>
        </div>
        <div style="padding: 32px; background: #f8fafc;">
            <h2 style="color: #0A1628;">Hola {name},</h2>
            <p style="color: #475569; margin: 16px 0;">
                Fuiste invitado/a a acceder al dashboard de <strong>{client_name}</strong>
                en PTI Analytics, la plataforma de análisis publicitario de
                PTI Consulting Partner.
            </p>
            <a href="{invite_url}"
               style="display: inline-block; background: #E8A020; color: white;
                      padding: 12px 24px; border-radius: 6px; text-decoration: none;
                      font-weight: 600; margin: 16px 0;">
                Activar mi cuenta
            </a>
            <p style="color: #94a3b8; font-size: 12px; margin-top: 24px;">
                Este link expira en 48 horas. Si no lo solicitaste, podés ignorar este correo.
            </p>
        </div>
        <div style="text-align: center; padding: 16px; color: #94a3b8; font-size: 11px;">
            PTI Analytics — pticonsultingpartner.com — contacto@pticonsultingpartner.com
        </div>
    </div>
    """
    await send_email([email], "Invitación a PTI Analytics", html)


async def send_sync_alert_email(admin_emails: list[str], client_name: str, platform: str, error: str):
    html = f"""
    <div style="font-family: Inter, Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #C0392B; padding: 24px; text-align: center;">
            <span style="color: white; font-size: 20px; font-weight: 700;">⚠ PTI Analytics — Alerta de Sync</span>
        </div>
        <div style="padding: 32px;">
            <h3 style="color: #C0392B;">Fallo de sincronización detectado</h3>
            <p><strong>Cliente:</strong> {client_name}</p>
            <p><strong>Plataforma:</strong> {platform}</p>
            <p><strong>Error:</strong> {error}</p>
            <p style="color: #64748b; margin-top: 16px;">
                El sync falló 2 veces consecutivas. Por favor revisá las credenciales OAuth
                o el estado de la API en el panel de admin.
            </p>
        </div>
        <div style="text-align: center; padding: 16px; color: #94a3b8; font-size: 11px;">
            PTI Analytics — pticonsultingpartner.com
        </div>
    </div>
    """
    await send_email(admin_emails, f"⚠ Alerta: Sync fallido — {client_name} ({platform})", html)


async def send_report_email(emails: list[str], client_name: str, report_name: str, pdf_bytes: bytes | None = None):
    html = f"""
    <div style="font-family: Inter, Arial, sans-serif; max-width: 600px; margin: 0 auto;">
        <div style="background: #0A1628; padding: 24px; text-align: center;">
            <span style="color: #E8A020; font-size: 24px;">●</span>
            <span style="color: white; font-size: 20px; font-weight: 700;"> PTI Analytics</span>
        </div>
        <div style="padding: 32px;">
            <h2 style="color: #0A1628;">Reporte programado: {report_name}</h2>
            <p style="color: #475569;">
                Se adjunta el reporte de performance publicitario de <strong>{client_name}</strong>
                generado por PTI Analytics.
            </p>
        </div>
        <div style="text-align: center; padding: 16px; color: #94a3b8; font-size: 11px;">
            PTI Analytics — pticonsultingpartner.com — contacto@pticonsultingpartner.com
        </div>
    </div>
    """
    attachments = None
    if pdf_bytes:
        attachments = [{"data": pdf_bytes, "filename": f"reporte_{report_name}.pdf"}]
    await send_email(emails, f"Reporte PTI Analytics: {report_name} — {client_name}", html, attachments)
