"""
run_execution.py — LANCAST Agent 4 Runner
ACTIVO SOLO después de firma de contrato PMR.

Uso:
  python run_execution.py --status          # Reporte semanal
  python run_execution.py --estimacion 1   # Genera estimación #1
  python run_execution.py --avance OP-001 50 "Obras preliminares al 50%"
  python run_execution.py --test           # Test con datos simulados
"""

import os, sys, json, argparse
from datetime import datetime
from dotenv import load_dotenv
load_dotenv(override=True)

from execution_agent import (
    calcular_presupuesto,
    registrar_avance,
    cargar_avances,
    generar_estimacion,
    generar_reporte_semanal,
    CONTRACT_CONFIG,
)


def send_report_email(subject: str, html: str, text: str):
    import urllib.request, urllib.error
    key = os.environ.get("SENDGRID_API_KEY")
    from_email = os.environ.get("GMAIL_ADDRESS")
    to_email = os.environ.get("ALERT_EMAIL", "gerencia@lancast.biz")
    if not key:
        print(text)
        return
    payload = json.dumps({
        "personalizations": [{"to": [{"email": to_email}]}],
        "from": {"email": from_email, "name": "LANCAST Ejecucion PMR"},
        "subject": subject,
        "content": [{"type": "text/plain", "value": text}, {"type": "text/html", "value": html}]
    }).encode()
    req = urllib.request.Request("https://api.sendgrid.com/v3/mail/send",
        data=payload,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            print(f"[Agent4] Email enviado HTTP {r.status}")
    except urllib.error.HTTPError as e:
        print(f"[Agent4] Error email: {e.code}")


def format_reporte_html(r: dict) -> str:
    def lps(n):
        try: return f"L {float(n):,.2f}"
        except: return "N/A"

    # Traffic light color
    des = r.get('desviacion_pct', 0)
    semaforo = '#22c55e' if des >= 0 else ('#f59e0b' if des >= -10 else '#ef4444')
    semaforo_label = '🟢 En tiempo' if des >= 0 else ('🟡 Leve atraso' if des >= -10 else '🔴 Atraso crítico')

    alertas_html = ''.join([f"<li style='font-size:12px;'>{a}</li>" for a in r.get('alertas', [])])

    rows = ''
    for it in r.get('items', []):
        avance = it.get('avance_pct', 0)
        bar_color = '#22c55e' if avance >= 80 else ('#f59e0b' if avance >= 40 else '#ef4444')
        rows += f"""<tr>
          <td style='padding:5px 8px;border:1px solid #ddd;font-size:11px;'>{it['descripcion']}</td>
          <td style='padding:5px 8px;border:1px solid #ddd;font-size:11px;text-align:right;'>{lps(it['total_cd'])}</td>
          <td style='padding:5px 8px;border:1px solid #ddd;font-size:11px;'>
            <div style='background:#eee;border-radius:4px;height:14px;'>
              <div style='background:{bar_color};width:{avance}%;height:14px;border-radius:4px;'></div>
            </div>
            <span style='font-size:10px;'>{avance}%</span>
          </td>
          <td style='padding:5px 8px;border:1px solid #ddd;font-size:11px;text-align:right;'>{lps(it['ejecutado'])}</td>
        </tr>"""

    return f"""<html><body style="font-family:Arial,sans-serif;max-width:750px;margin:0 auto;">
<div style="background:#1a5c2a;padding:20px;border-radius:8px 8px 0 0;">
  <h2 style="color:white;margin:0;">🏗️ LANCAST — Reporte Ejecución PMR</h2>
  <p style="color:#a7d7b0;margin:4px 0 0;font-size:13px;">{r['fecha']} | {r['proyecto']}</p>
</div>
<div style="padding:20px;background:#fafafa;border:1px solid #e0e0e0;border-radius:0 0 8px 8px;">
  <div style="display:flex;gap:12px;margin-bottom:16px;">
    <div style="flex:1;background:#e8f5e9;padding:12px;border-radius:6px;text-align:center;">
      <div style="font-size:28px;font-weight:bold;color:#1a5c2a;">{r['avance_global_pct']}%</div>
      <div style="font-size:11px;color:#555;">Avance Real</div>
    </div>
    <div style="flex:1;background:#e3f2fd;padding:12px;border-radius:6px;text-align:center;">
      <div style="font-size:28px;font-weight:bold;color:#1565c0;">{r['avance_planificado_pct']}%</div>
      <div style="font-size:11px;color:#555;">Avance Planificado</div>
    </div>
    <div style="flex:1;background:#fff3e0;padding:12px;border-radius:6px;text-align:center;">
      <div style="font-size:28px;font-weight:bold;color:#e65100;">{r['dias_restantes']}</div>
      <div style="font-size:11px;color:#555;">Días Restantes</div>
    </div>
    <div style="flex:1;padding:12px;border-radius:6px;text-align:center;background:{semaforo}22;border:2px solid {semaforo};">
      <div style="font-size:14px;font-weight:bold;color:{semaforo};">{semaforo_label}</div>
      <div style="font-size:11px;color:#555;">Desviación: {r['desviacion_pct']:+.1f}%</div>
    </div>
  </div>
  <div style="background:#e8f5e9;padding:10px;border-radius:6px;margin-bottom:16px;">
    <strong>Ejecutado:</strong> {lps(r['ejecutado_lps'])} de {lps(r['monto_total'])}
    ({r['avance_global_pct']}%)
  </div>
  {'<div style="background:#fff3e0;padding:10px;border-radius:6px;margin-bottom:16px;"><strong>⚠️ Alertas:</strong><ul>' + alertas_html + '</ul></div>' if r.get('alertas') else ''}
  <h4 style="color:#1a5c2a;border-bottom:2px solid #8dc641;padding-bottom:4px;">Avance por Actividad</h4>
  <table style="width:100%;border-collapse:collapse;">
    <thead><tr style="background:#1a5c2a;color:white;">
      <th style="padding:6px 8px;font-size:11px;text-align:left;">Actividad</th>
      <th style="padding:6px 8px;font-size:11px;text-align:right;">Presupuesto</th>
      <th style="padding:6px 8px;font-size:11px;">Avance</th>
      <th style="padding:6px 8px;font-size:11px;text-align:right;">Ejecutado</th>
    </tr></thead>
    <tbody>{rows}</tbody>
  </table>
  <p style="color:#999;font-size:11px;border-top:1px solid #eee;padding-top:10px;margin:0;">
    LANCAST Agent 4 Ejecución PMR | Powered by Claude AI
  </p>
</div></body></html>"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--status', action='store_true', help='Reporte semanal de ejecucion')
    parser.add_argument('--estimacion', type=int, help='Genera estimacion numero N')
    parser.add_argument('--avance', nargs=3, metavar=('CODIGO', 'PCT', 'NOTAS'), help='Registra avance')
    parser.add_argument('--test', action='store_true', help='Test con datos simulados')
    parser.add_argument('--no-email', action='store_true')
    args = parser.parse_args()

    if args.test:
        print("[Agent4] Simulando avances de prueba...")
        avances_test = [
            ('OP-001', 100, 'Obras preliminares completadas'),
            ('MT-001', 60, 'Movimiento de tierras en progreso'),
            ('MT-002', 45, 'Conformacion avanzando'),
            ('CO-007', 30, 'Bordillos sector norte'),
        ]
        for codigo, pct, notas in avances_test:
            registrar_avance(codigo, pct, notas)
            print(f"  {codigo}: {pct}%")

        reporte = generar_reporte_semanal()
        print(f"\n[Agent4] REPORTE SEMANAL PMR:")
        print(f"  Avance real: {reporte['avance_global_pct']}%")
        print(f"  Avance planificado: {reporte['avance_planificado_pct']}%")
        print(f"  Ejecutado: L {reporte['ejecutado_lps']:,.0f} de L {reporte['monto_total']:,.0f}")
        print(f"  Dias restantes: {reporte['dias_restantes']}")
        for a in reporte.get('alertas', []):
            print(f"  {a}")

        if not args.no_email:
            html = format_reporte_html(reporte)
            text = f"Reporte PMR | Avance: {reporte['avance_global_pct']}% | L {reporte['ejecutado_lps']:,.0f} ejecutado"
            send_report_email(f"LANCAST Ejecucion PMR | {reporte['avance_global_pct']}% avance | {reporte['fecha']}", html, text)

    elif args.status:
        reporte = generar_reporte_semanal()
        print(f"Avance: {reporte['avance_global_pct']}% | Dias restantes: {reporte['dias_restantes']}")
        if not args.no_email:
            html = format_reporte_html(reporte)
            text = f"Reporte PMR | {reporte['avance_global_pct']}%"
            send_report_email(f"LANCAST PMR Semana | {reporte['avance_global_pct']}%", html, text)

    elif args.avance:
        codigo, pct, notas = args.avance[0], float(args.avance[1]), args.avance[2]
        registrar_avance(codigo, pct, notas)
        print(f"[Agent4] Avance registrado: {codigo} = {pct}%")

    elif args.estimacion:
        est = generar_estimacion(args.estimacion)
        print(f"[Agent4] Estimacion #{args.estimacion}")
        print(f"  Avance global: {est['avance_global_pct']}%")
        print(f"  Neto a pagar: L {est['neto_a_pagar']:,.2f}")

    else:
        parser.print_help()
