"""
execution_agent.py — LANCAST Agent 4: Monitor de Ejecución
Activo SOLO después de firma de contrato PMR.

Funciones:
  1. Control presupuestal: avance real vs presupuesto aprobado
  2. Generador de estimaciones (facturas de avance)
  3. Alerta semanal de ejecución
  4. Reporte mensual para cliente

TRIGGER: Solo se activa cuando CONTRACT_SIGNED=true en .env
"""

import os
import json
import csv
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv(override=True)

# ── Contract Configuration (update after signing) ─────────────────────────────
CONTRACT_CONFIG = {
    'proyecto': 'Parque Memorial La Resurrección (PMR)',
    'contrato': 'PMR-2026-XXX',          # Número de contrato (llenar al firmar)
    'monto_total': 19_125_000,            # L — precio final acordado
    'monto_con_isv': 19_125_000 * 1.15,  # L — con ISV 15%
    'plazo_dias': 90,                     # días calendario
    'fecha_inicio': None,                 # datetime — llenar al firmar
    'anticipo_pct': 0.20,                 # 20% anticipo típico
    'retencion_pct': 0.05,               # 5% retención de garantía
}

# ── Budget breakdown by activity (from last PMR estimate) ─────────────────────
PRESUPUESTO_ITEMS = [
    # (codigo, descripcion, unidad, cantidad, precio_unitario)
    ('OP-001', 'Obras Preliminares y Limpieza', 'Global', 1, 450_000),
    ('MT-001', 'Movimiento de Tierras', 'm3', 3500, 200),
    ('MT-002', 'Conformación y Nivelación', 'm2', 15000, 45),
    ('CO-007', 'Bordillo de Concreto', 'ml', 1200, 394),
    ('CO-006', 'Acera Perimetral e=10cm', 'm2', 2500, 816),
    ('AC-006', 'Adoquín Ecológico', 'm2', 3200, 1094),
    ('JA-002', 'Grama Alfombra (Jardín 4 reducido)', 'm2', 4000, 198),
    ('JA-001', 'Tierra Orgánica e=10cm', 'm3', 400, 320),
    ('JA-003', 'Mingos para Jardín', 'unidad', 85, 356),
    ('HI-001', 'Red Hídrica Riego', 'ml', 800, 221),
    ('VI-002', 'Señalización y Pintura', 'Global', 1, 180_000),
    ('CO-007', 'Bordillo de Concreto Ornamental', 'ml', 600, 437),
    ('EL-002', 'Postes Metálicos Iluminación', 'unidad', 24, 2801),
    ('EL-003', 'Luminarias LED 150W', 'unidad', 24, 8913),
]


def calcular_presupuesto():
    """Calcula el presupuesto base con todos los factores."""
    items = []
    cd_total = 0
    for codigo, desc, unidad, cant, pu in PRESUPUESTO_ITEMS:
        total = cant * pu
        cd_total += total
        items.append({
            'codigo': codigo,
            'descripcion': desc,
            'unidad': unidad,
            'cantidad': cant,
            'precio_unitario': pu,
            'total_cd': total,
            'avance_pct': 0,
            'ejecutado': 0,
        })

    indirectos = cd_total * 0.10
    utilidad = cd_total * 0.12
    imprev = cd_total * 0.01
    precio_oferta = cd_total + indirectos + utilidad + imprev

    return {
        'items': items,
        'costo_directo': cd_total,
        'indirectos': indirectos,
        'utilidad': utilidad,
        'imprevistos': imprev,
        'precio_oferta': precio_oferta,
    }


def registrar_avance(codigo: str, avance_pct: float, notas: str = '') -> dict:
    """
    Registra avance de un ítem del presupuesto.
    avance_pct: 0-100 porcentaje de avance
    """
    db_path = os.path.join(os.path.dirname(__file__), 'avance_pmr.json')

    # Load existing data
    avances = {}
    if os.path.exists(db_path):
        with open(db_path) as f:
            avances = json.load(f)

    avances[codigo] = {
        'avance_pct': avance_pct,
        'fecha': datetime.now().isoformat(),
        'notas': notas,
    }

    with open(db_path, 'w') as f:
        json.dump(avances, f, ensure_ascii=False, indent=2)

    return avances


def cargar_avances() -> dict:
    """Carga el estado actual de avance del proyecto."""
    db_path = os.path.join(os.path.dirname(__file__), 'avance_pmr.json')
    if os.path.exists(db_path):
        with open(db_path) as f:
            return json.load(f)
    return {}


def generar_estimacion(numero_estimacion: int) -> dict:
    """
    Genera una estimación (factura de avance) basada en el avance registrado.
    """
    presupuesto = calcular_presupuesto()
    avances = cargar_avances()
    config = CONTRACT_CONFIG

    items_estimacion = []
    total_estimacion = 0

    for item in presupuesto['items']:
        codigo = item['codigo']
        avance = avances.get(codigo, {}).get('avance_pct', 0)

        if avance > 0:
            monto_item = item['total_cd'] * (avance / 100)
            items_estimacion.append({
                'codigo': codigo,
                'descripcion': item['descripcion'],
                'unidad': item['unidad'],
                'cantidad_contrato': item['cantidad'],
                'precio_unitario': item['precio_unitario'],
                'avance_pct': avance,
                'cantidad_estimacion': item['cantidad'] * (avance / 100),
                'monto': monto_item,
            })
            total_estimacion += monto_item

    # Apply factors
    total_con_factores = total_estimacion * 1.23  # CD * 1.10 * 1.12 * 1.01 ≈ 1.23
    isv = total_con_factores * 0.15
    retencion = total_con_factores * config['retencion_pct']
    neto_a_pagar = total_con_factores + isv - retencion

    return {
        'numero': numero_estimacion,
        'fecha': datetime.now().strftime('%d/%m/%Y'),
        'contrato': config['contrato'],
        'proyecto': config['proyecto'],
        'monto_total_contrato': config['monto_total'],
        'items': items_estimacion,
        'subtotal_cd': total_estimacion,
        'total_con_factores': total_con_factores,
        'isv': isv,
        'retencion': retencion,
        'neto_a_pagar': neto_a_pagar,
        'avance_global_pct': round(total_estimacion / presupuesto['costo_directo'] * 100, 1),
    }


def generar_reporte_semanal() -> dict:
    """Genera reporte semanal de ejecución."""
    presupuesto = calcular_presupuesto()
    avances = cargar_avances()
    config = CONTRACT_CONFIG

    # Calculate progress
    ejecutado_total = 0
    items_reporte = []
    alertas = []

    for item in presupuesto['items']:
        codigo = item['codigo']
        avance_data = avances.get(codigo, {})
        avance_pct = avance_data.get('avance_pct', 0)
        ejecutado = item['total_cd'] * (avance_pct / 100)
        ejecutado_total += ejecutado

        items_reporte.append({
            **item,
            'avance_pct': avance_pct,
            'ejecutado': ejecutado,
            'pendiente': item['total_cd'] - ejecutado,
        })

        # Alert if overdue based on planned schedule
        if avance_pct == 0 and item['codigo'] in ['OP-001', 'MT-001', 'MT-002']:
            alertas.append(f"⚠️ {item['descripcion']}: 0% avance — verificar inicio")

    avance_global = ejecutado_total / presupuesto['costo_directo'] * 100 if presupuesto['costo_directo'] > 0 else 0

    # Days elapsed
    dias_transcurridos = 0
    dias_restantes = config['plazo_dias']
    if config['fecha_inicio']:
        delta = datetime.now() - config['fecha_inicio']
        dias_transcurridos = delta.days
        dias_restantes = max(0, config['plazo_dias'] - dias_transcurridos)

    # Planned vs actual
    avance_planificado = min(100, (dias_transcurridos / config['plazo_dias'] * 100)) if config['plazo_dias'] > 0 else 0
    desviacion = avance_global - avance_planificado

    if desviacion < -10:
        alertas.append(f"🔴 ATRASO: {abs(desviacion):.1f}% por debajo del plan")
    elif desviacion < 0:
        alertas.append(f"🟡 Leve atraso: {abs(desviacion):.1f}% por debajo del plan")

    return {
        'fecha': datetime.now().strftime('%d/%m/%Y'),
        'proyecto': config['proyecto'],
        'contrato': config['contrato'],
        'avance_global_pct': round(avance_global, 1),
        'avance_planificado_pct': round(avance_planificado, 1),
        'desviacion_pct': round(desviacion, 1),
        'dias_transcurridos': dias_transcurridos,
        'dias_restantes': dias_restantes,
        'ejecutado_lps': ejecutado_total,
        'monto_total': config['monto_total'],
        'items': items_reporte,
        'alertas': alertas,
    }
