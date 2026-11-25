# Estrategia de Optimización para la Migración al Cloud

<p align="center">
  <a href="README.md">Català</a> ·
  <a href="README.es.md"><strong>Español</strong></a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/logo_caixabanktech_light.png#gh-light-mode-only" alt="CaixaBank Tech" width="280" />
  <img src="assets/logo_caixabanktech_dark.png#gh-dark-mode-only" alt="CaixaBank Tech" width="280" />
</p>


**Student Lab – CaixaBank Tech**
Este repositorio contiene la solución técnica al reto de arquitectura de sistemas y optimización combinatoria propuesto por **CaixaBank Tech**. El objetivo es planificar la migración de una infraestructura tecnológica distribuida desde un entorno físico (*on-premise*) hacia una arquitectura en la nube (*cloud*), minimizando el número de fases de ejecución y garantizando la continuidad del servicio sin superar los umbrales críticos de latencia.

---

## 📌 Contexto y Descripción del Reto

En grandes sistemas corporativos, la migración a la nube no puede realizarse en una única intervención sin riesgo de interrupción del servicio. Los componentes deben trasladarse por etapas u oleadas (*migration waves*). Durante esta transición convive una arquitectura híbrida donde determinados servicios se ejecutan en la nube y otros en la infraestructura física local.

Cuando dos componentes situados en entornos diferentes se comunican, se introduce un retardo adicional de red por tráfico cruzado (*network tromboning*). Una planificación incorrecta puede disparar el número de cruces simultáneos en una misma transacción y degradar los tiempos de respuesta por encima de los acuerdos de nivel de servicio (SLA).

---

## ⚙️ Reglas y Restricciones de la Migración

El plan de migración generado debe cumplir estrictamente las siguientes condiciones:

1. **Estado final completo:** Todos los componentes deben acabar asignados a la arquitectura *cloud*, sin ningún componente restante en *on-premise*.
2. **Sentido único (sin rollback):** Una vez un componente se migra a *cloud*, no puede volver jamás a *on-premise*.
3. **Tamaño de lote por etapa ($c_{min}, c_{max}$):** En cada etapa del plan deben migrarse entre **$1$ y $5$ componentes**. Solo la última etapa puede contener un número inferior si quedan menos de $c_{min}$ componentes por trasladar.
4. **Umbral de latencia máxima por camino crítico ($l_{max}$):** Al finalizar cualquier etapa, ningún camino crítico del sistema puede superar una latencia de **$150\text{ ms}$**.
5. **Penalización por cambio de arquitectura ($l_{extra}$):** Toda invocación entre un método residente en *on-premise* y un método residente en *cloud* (o viceversa) recibe una penalización fija de **$30\text{ ms}$**.

---

## 📊 Datos de Entrada

Los archivos de datos se encuentran alojados en la carpeta `data/` (excluidos del control de versiones):

- **`nodes.csv`:** Registro de más de 210.000 métodos, su ubicación de infraestructura inicial (*on-prem* o *cloud*) y el componente al que pertenecen. Todos los métodos de un mismo componente comparten siempre la misma infraestructura.
- **`edges_with_time.csv`:** Relaciones de invocación entre métodos (`invoker` $\rightarrow$ `invoked`) junto con su tiempo de respuesta base en microsegundos (`avg_time`, convertido a milisegundos).
- **`paths.csv`:** Secuencias ordenadas de llamadas que forman las transacciones o caminos críticos de negocio que deben preservarse bajo el umbral $l_{max}$.

---

## 📁 Estructura del Proyecto

```text
caixabank-cloud-migration/
├── assets/                    # Logotipos y recursos gráficos
│   ├── logo_caixabanktech_dark.png
│   └── logo_caixabanktech_light.png
├── data/                      # Conjunto de datos originales (ignorado por Git)
│   ├── nodes.csv
│   ├── edges.csv
│   ├── edges_with_time.csv
│   └── paths.csv
├── output/
│   └── migration_plan.json    # Archivo de resultados final
├── src/
│   ├── __init__.py
│   ├── loader.py              # Ingesta y limpieza de nodos, aristas y caminos
│   ├── graph.py               # Contracción del grafo, compactación y mejores amigos
│   ├── metrics.py             # Evaluación de latencias y diagnóstico de SLA
│   ├── phase1.py              # Fase 1: Reparación voraz de violaciones de SLA
│   ├── phase2.py              # Fase 2: Migración crítica segura por afinidad
│   └── phase3.py              # Fase 3: Backfilling y drenaje de componentes aislados
├── main.py                    # Punto de entrada para ejecutar el pipeline completo
├── requirements.txt           # Dependencias del proyecto
├── Student Lab - Future Tech Skills.pdf
├── LICENSE                    # Licencia MIT
├── README.md                  # Documentación técnica (Català)
├── README.es.md               # Documentación técnica (Español)
└── README.en.md               # Documentación técnica (English)
```

---

## 🛠️ Instalación y Preparación del Entorno

### 1. Clonar el repositorio
```bash
git clone https://github.com/cescfeliu/CaixaBank-Cloud-Migration.git
cd CaixaBank-Cloud-Migration
```

### 2. Crear y activar el entorno virtual
En entornos Linux o macOS:
```bash
python3 -m venv venv
source venv/bin/activate
```

En entornos Windows (PowerShell):
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instalar las dependencias requeridas
```bash
pip install -r requirements.txt
```

### 4. Ubicación de los datos
Aseguraos de que los archivos `nodes.csv`, `edges_with_time.csv` y `paths.csv` estén guardados dentro del directorio local `data/`.

---

## 🚀 Ejecución

Para ejecutar el pipeline de evaluación y calcular el plan completo de etapas:

```bash
python main.py
```

La secuencia de etapas resultantes se exportará a `output/migration_plan.json` con la estructura requerida por el comité evaluador:

```json
{
  "metadata": {
    "project": "Student Lab - CaixaBank Tech",
    "kpis": {
      "total_stages": 2267,
      "theoretical_minimum": 2267,
      "efficiency": "100.00%"
    },
    "sla_performance": {
      "initial_max_latency_ms": 894.71,
      "final_max_latency_ms": 24.71,
      "initial_violations": 16,
      "final_violations": 0
    }
  },
  "stages": [
    {
      "stage": 1,
      "phase": "Phase 1 - SLA Repair",
      "components": ["C007569", "C007572", "C007568", "C010141", "C007571"],
      "max_latency_ms": 894.71
    }
  ]
}
```

---

## 👥 Miembros del Equipo
- **Cesc Feliu** ([@cescfeliu](https://github.com/cescfeliu))
- **Júlia Tobaruela** ([@juliatobaruelag](https://github.com/juliatobaruelag))
