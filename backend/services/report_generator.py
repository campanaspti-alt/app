"""PDF and CSV report generation with PTI branding."""
import io
import csv
from datetime import datetime
from typing import Optional
import pandas as pd


PDF_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');

* { font-family: 'Inter', Arial, sans-serif; margin: 0; padding: 0; box-sizing: border-box; }

body { background: #fff; color: #1a1a2e; font-size: 12px; }

.cover {
    background: #0A1628;
    color: white;
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 60px;
    text-align: center;
}
.cover .logo-dot { color: #E8A020; font-size: 48px; }
.cover .logo-text { color: white; font-size: 36px; font-weight: 700; }
.cover h1 { font-size: 28px; font-weight: 600; margin: 40px 0 20px; border-top: 2px solid #E8A020; padding-top: 20px; }
.cover .meta { font-size: 16px; color: #94a3b8; margin: 8px 0; }
.cover .meta strong { color: #E8A020; }

.page { padding: 40px; page-break-before: always; }

.page-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 2px solid #0A1628;
    padding-bottom: 12px;
    margin-bottom: 24px;
}
.page-header .logo-small { font-size: 14px; font-weight: 700; color: #0A1628; }
.page-header .logo-dot-small { color: #E8A020; }
.page-header .client-name { font-size: 13px; color: #64748b; }

h2 { font-size: 18px; font-weight: 700; color: #0A1628; margin: 24px 0 12px; }
h3 { font-size: 14px; font-weight: 600; color: #1B3A6B; margin: 16px 0 8px; }

table { width: 100%; border-collapse: collapse; margin: 12px 0; }
th { background: #0A1628; color: white; padding: 10px 12px; text-align: left; font-weight: 600; font-size: 11px; }
td { padding: 9px 12px; border-bottom: 1px solid #e2e8f0; font-size: 11px; }
tr:nth-child(even) td { background: #f8fafc; }

.kpi-grid { display: flex; gap: 16px; margin: 16px 0; flex-wrap: wrap; }
.kpi-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-top: 3px solid #E8A020;
    border-radius: 8px;
    padding: 16px;
    flex: 1;
    min-width: 120px;
}
.kpi-label { font-size: 10px; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em; }
.kpi-value { font-size: 22px; font-weight: 700; color: #0A1628; margin: 4px 0; }
.kpi-delta { font-size: 11px; }
.kpi-delta.positive { color: #2D7D46; }
.kpi-delta.negative { color: #C0392B; }

.insights { background: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; padding: 16px; margin: 16px 0; }
.insight-item { margin: 8px 0; padding: 8px; background: white; border-radius: 4px; }
.insight-title { font-weight: 600; color: #0A1628; }
.insight-desc { color: #475569; margin-top: 4px; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 10px; font-weight: 600; }
.badge-high { background: #fee2e2; color: #991b1b; }
.badge-medium { background: #fef9c3; color: #854d0e; }
.badge-low { background: #dcfce7; color: #166534; }

.footer {
    text-align: center;
    color: #94a3b8;
    font-size: 10px;
    border-top: 1px solid #e2e8f0;
    padding-top: 12px;
    margin-top: 32px;
}
"""


def generate_pdf(
    client_name: str,
    period_start: str,
    period_end: str,
    consultant_name: str,
    summary: dict,
    campaigns: list,
    ai_insights: Optional[dict] = None,
) -> bytes:
    try:
        from weasyprint import HTML, CSS
    except ImportError:
        return b""

    cover_html = f"""
    <div class="cover">
        <div>
            <span class="logo-dot">&#9679;</span>
            <span class="logo-text"> PTI Analytics</span>
        </div>
        <h1>Reporte de Performance Publicitario</h1>
        <p class="meta">Cliente: <strong>{client_name}</strong></p>
        <p class="meta">Período: <strong>{period_start} al {period_end}</strong></p>
        <p class="meta">Generado por: <strong>{consultant_name}</strong></p>
        <p class="meta">Fecha: <strong>{datetime.utcnow().strftime('%d/%m/%Y %H:%M UTC')}</strong></p>
    </div>
    """

    kpis = [
        ("Gasto Total", f"${summary.get('total_spend', 0):,.2f}", None),
        ("ROAS", f"{summary.get('roas', 0):.2f}x", None),
        ("Conversiones", f"{summary.get('conversions', 0):,.0f}", None),
        ("CTR", f"{summary.get('ctr', 0):.2f}%", None),
        ("Impresiones", f"{summary.get('impressions', 0):,}", None),
        ("Clics", f"{summary.get('clicks', 0):,}", None),
    ]

    kpi_html = "<div class='kpi-grid'>"
    for label, value, delta in kpis:
        kpi_html += f"""
        <div class='kpi-card'>
            <div class='kpi-label'>{label}</div>
            <div class='kpi-value'>{value}</div>
        </div>"""
    kpi_html += "</div>"

    camp_rows = ""
    for c in campaigns[:20]:
        camp_rows += f"""
        <tr>
            <td>{c.get('name', '')}</td>
            <td>{c.get('platform', '').upper()}</td>
            <td>{c.get('status', '')}</td>
            <td>${c.get('spend', 0):,.2f}</td>
            <td>{c.get('roas', 0):.2f}x</td>
            <td>{c.get('conversions', 0):,.0f}</td>
            <td>{c.get('ctr', 0):.2f}%</td>
        </tr>"""

    insights_html = ""
    if ai_insights:
        insights_html = "<div class='insights'><h2>Análisis IA</h2>"
        insights_html += f"<p>{ai_insights.get('summary', '')}</p>"
        for ins in ai_insights.get("top_insights", [])[:5]:
            badge = f"badge-{ins.get('impact', 'low')}"
            insights_html += f"""
            <div class='insight-item'>
                <div class='insight-title'>{ins.get('title', '')}
                    <span class='badge {badge}'>{ins.get('impact', '').upper()}</span>
                </div>
                <div class='insight-desc'>{ins.get('description', '')}</div>
            </div>"""
        insights_html += "</div>"

    page_header = f"""
    <div class='page-header'>
        <div class='logo-small'><span class='logo-dot-small'>&#9679;</span> PTI Analytics</div>
        <div class='client-name'>{client_name} | {period_start} — {period_end}</div>
    </div>"""

    footer = """
    <div class='footer'>
        PTI Analytics — pticonsultingpartner.com — contacto@pticonsultingpartner.com
    </div>"""

    full_html = f"""
    <!DOCTYPE html>
    <html>
    <head><meta charset='utf-8'></head>
    <body>
    {cover_html}
    <div class='page'>
        {page_header}
        <h2>Resumen de Performance</h2>
        {kpi_html}
        <h2>Tabla de Campañas</h2>
        <table>
            <tr>
                <th>Campaña</th><th>Plataforma</th><th>Estado</th>
                <th>Gasto</th><th>ROAS</th><th>Conversiones</th><th>CTR</th>
            </tr>
            {camp_rows}
        </table>
        {insights_html}
        {footer}
    </div>
    </body>
    </html>
    """

    pdf_bytes = HTML(string=full_html).write_pdf(
        stylesheets=[CSS(string=PDF_CSS)]
    )
    return pdf_bytes


def generate_csv(campaigns: list, summary: dict) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["PTI Analytics — Reporte de Campañas"])
    writer.writerow([])
    writer.writerow(["Resumen General"])
    writer.writerow(["Gasto Total", f"${summary.get('total_spend', 0):,.2f}"])
    writer.writerow(["ROAS", f"{summary.get('roas', 0):.2f}"])
    writer.writerow(["Conversiones", f"{summary.get('conversions', 0):,.0f}"])
    writer.writerow(["CTR", f"{summary.get('ctr', 0):.2f}%"])
    writer.writerow(["Impresiones", f"{summary.get('impressions', 0):,}"])
    writer.writerow(["Clics", f"{summary.get('clicks', 0):,}"])
    writer.writerow([])
    writer.writerow(["Detalle de Campañas"])
    writer.writerow([
        "Nombre", "Plataforma", "Estado", "Objetivo",
        "Gasto", "ROAS", "Conversiones", "CTR", "CPC", "CPM",
        "Impresiones", "Clics", "Compras", "Carrito", "Checkout", "Alcance"
    ])

    for c in campaigns:
        writer.writerow([
            c.get("name", ""),
            c.get("platform", ""),
            c.get("status", ""),
            c.get("objective", ""),
            c.get("spend", 0),
            c.get("roas", 0),
            c.get("conversions", 0),
            c.get("ctr", 0),
            c.get("cpc", 0),
            c.get("cpm", 0),
            c.get("impressions", 0),
            c.get("clicks", 0),
            c.get("purchases", 0),
            c.get("add_to_cart", 0),
            c.get("checkout_initiated", 0),
            c.get("reach", 0),
        ])

    writer.writerow([])
    writer.writerow(["Generado por PTI Analytics — pticonsultingpartner.com"])

    return output.getvalue().encode("utf-8-sig")
