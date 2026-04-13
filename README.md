# LANCAST Agent 4 — Monitor de Ejecución PMR 🏗️

**ACTIVAR SOLO después de firma de contrato PMR.**

## Qué hace

- **Control presupuestal** — avance real vs presupuesto aprobado por actividad
- **Estimaciones** — genera facturas de avance automáticamente
- **Alerta semanal** — reporte con semáforo (🟢🟡🔴) a gerencia@lancast.biz
- **Seguimiento** — días restantes, desviación del plan, ejecutado vs total

## Activación (cuando PMR esté firmado)

1. Edita `execution_agent.py` — actualiza `CONTRACT_CONFIG`:
   ```python
   'contrato': 'PMR-2026-XXX',        # Número real del contrato
   'monto_total': 19_125_000,         # Monto final acordado
   'fecha_inicio': datetime(2026, 5, 1),  # Fecha de acta de inicio
   ```

2. Clona en PythonAnywhere:
   ```bash
   cd ~
   git clone https://github.com/LANCASTHND/lancast-execution-agent.git
   cd lancast-execution-agent
   cp ~/lancast-estimator/.env .env
   ```

3. Agrega a PythonAnywhere Tasks (lunes 7AM):
   ```
   python /home/LANCASTHND/lancast-execution-agent/run_execution.py --status
   ```

## Uso diario

```bash
# Registrar avance de una actividad
python run_execution.py --avance OP-001 100 "Obras preliminares completadas"
python run_execution.py --avance MT-001 60 "Movimiento tierras en progreso"

# Ver reporte semanal + enviar email
python run_execution.py --status

# Generar estimación #1
python run_execution.py --estimacion 1

# Test con datos simulados
python run_execution.py --test
```

## Códigos de actividades PMR

| Código | Actividad |
|--------|-----------|
| OP-001 | Obras Preliminares |
| MT-001 | Movimiento de Tierras |
| MT-002 | Conformación y Nivelación |
| CO-007 | Bordillo de Concreto |
| CO-006 | Acera Perimetral |
| AC-006 | Adoquín Ecológico |
| JA-002 | Grama Alfombra Jardín 4 |
| JA-001 | Tierra Orgánica |
| EL-002 | Postes Iluminación |
| EL-003 | Luminarias LED |

## Stack LANCAST

- ✅ Agent 1: Monitor HonduCompras
- ✅ Agent 2: Estimador automático
- ✅ Agent 3: Meeting Intelligence
- ✅ **Agent 4: Monitor Ejecución PMR (este)**
