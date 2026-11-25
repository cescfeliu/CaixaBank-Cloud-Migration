# Cloud Migration Optimization Strategy

<p align="center">
  <a href="README.md">Català</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.en.md"><strong>English</strong></a>
</p>

<p align="center">
  <img src="assets/logo_caixabanktech_light.png#gh-light-mode-only" alt="CaixaBank Tech" width="280" />
  <img src="assets/logo_caixabanktech_dark.png#gh-dark-mode-only" alt="CaixaBank Tech" width="280" />
</p>


**Student Lab – CaixaBank Tech**
This repository contains the technical solution to the systems architecture and combinatorial optimization challenge proposed by **CaixaBank Tech**. The objective is to plan the migration of a distributed technology infrastructure from a physical environment (*on-premise*) to a cloud architecture (*cloud*), minimizing the number of execution phases and guaranteeing service continuity without exceeding critical latency thresholds.

---

## 📌 Context and Challenge Description

In large corporate systems, migrating to the cloud cannot be performed in a single intervention without risking service interruption. Components must be moved in stages or waves (*migration waves*). During this transition, a hybrid architecture coexists where certain services run in the cloud while others remain on local physical infrastructure.

When two components located in different environments communicate, an additional network delay is introduced due to cross-environment traffic (*network tromboning*). Poor planning can spike the number of simultaneous crossings within a single transaction and degrade response times beyond Service Level Agreements (SLA).

---

## ⚙️ Migration Rules and Constraints

The generated migration plan must strictly satisfy the following conditions:

1. **Complete final state:** All components must end up assigned to the *cloud* architecture, with zero components remaining *on-premise*.
2. **One-way only (no rollback):** Once a component is migrated to the *cloud*, it can never return to *on-premise*.
3. **Batch size per stage ($c_{min}, c_{max}$):** Each stage of the plan must migrate between **$1$ and $5$ components**. Only the last stage may contain fewer if fewer than $c_{min}$ components remain to be moved.
4. **Maximum latency threshold per critical path ($l_{max}$):** At the end of any stage, no critical path in the system may exceed a latency of **$150\text{ ms}$**.
5. **Cross-architecture penalty ($l_{extra}$):** Every invocation between a method residing *on-premise* and a method residing in the *cloud* (or vice versa) incurs a fixed penalty of **$30\text{ ms}$**.

---

## 📊 Input Data

The data files are stored in the `data/` directory (excluded from version control):

- **`nodes.csv`:** Registry of over 210,000 methods, their initial infrastructure location (*on-prem* or *cloud*), and the component they belong to. All methods of a given component always share the same infrastructure.
- **`edges_with_time.csv`:** Invocation relationships between methods (`invoker` $\rightarrow$ `invoked`) together with their base response time in microseconds (`avg_time`, converted to milliseconds).
- **`paths.csv`:** Ordered call sequences forming the business transactions or critical paths that must be preserved under the $l_{max}$ threshold.

---

## 📁 Project Structure

```text
caixabank-cloud-migration/
├── assets/                    # Logos and graphic assets
│   ├── logo_caixabanktech_dark.png
│   └── logo_caixabanktech_light.png
├── data/                      # Original dataset (ignored by Git)
│   ├── nodes.csv
│   ├── edges.csv
│   ├── edges_with_time.csv
│   └── paths.csv
├── output/
│   └── migration_plan.json    # Final output plan file
├── src/
│   ├── __init__.py
│   ├── loader.py              # Ingestion and cleaning of nodes, edges, and paths
│   ├── graph.py               # Graph contraction, path compaction, and best friends
│   ├── metrics.py             # Latency evaluation and SLA diagnostics
│   ├── phase1.py              # Phase 1: Greedy SLA violation repair
│   ├── phase2.py              # Phase 2: Safe critical migration via affinity
│   └── phase3.py              # Phase 3: Backfilling and isolated component packing
├── main.py                    # Entry point to run the full pipeline
├── requirements.txt           # Project dependencies
├── Student Lab - Future Tech Skills.pdf
├── LICENSE                    # MIT License
├── README.md                  # Technical documentation (Català)
├── README.es.md               # Technical documentation (Español)
└── README.en.md               # Technical documentation (English)
```

---

## 🛠️ Installation and Environment Setup

### 1. Clone the repository
```bash
git clone https://github.com/cescfeliu/CaixaBank-Cloud-Migration.git
cd CaixaBank-Cloud-Migration
```

### 2. Create and activate the virtual environment
On Linux or macOS:
```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows (PowerShell):
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install required dependencies
```bash
pip install -r requirements.txt
```

### 4. Data placement
Make sure that `nodes.csv`, `edges_with_time.csv`, and `paths.csv` are saved inside the local `data/` directory.

---

## 🚀 Execution

To run the evaluation pipeline and compute the complete stage plan:

```bash
python main.py
```

The resulting stage sequence will be exported to `output/migration_plan.json` with the structure required by the evaluation committee:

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

## 👥 Team Members
- **Cesc Feliu** ([@cescfeliu](https://github.com/cescfeliu))
- **Júlia Tobaruela** ([@juliatobaruelag](https://github.com/juliatobaruelag))
