# Estratègia d'Optimització per a la Migració al Cloud

<p align="center">
  <a href="README.md"><strong>Català</strong></a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.en.md">English</a>
</p>

<p align="center">
  <img src="assets/logo_caixabanktech_light.png#gh-light-mode-only" alt="CaixaBank Tech" width="280" />
  <img src="assets/logo_caixabanktech_dark.png#gh-dark-mode-only" alt="CaixaBank Tech" width="280" />
</p>


**Student Lab – CaixaBank Tech**
Aquest repositori conté la solució tècnica al repte d'arquitectura de sistemes i optimització combinatòria proposat per **CaixaBank Tech**. L'objectiu és planificar la migració d'una infraestructura tecnològica distribuïda des d'un entorn físic (*on-premise*) cap a una arquitectura de núvol (*cloud*), minimitzant el nombre de fases d'execució i garantint la continuïtat de servei sense superar els llindars crítics de latència.

---

## 📌 Context i Descripció del Repte

En grans sistemes corporatius, la migració al núvol no es pot realitzar en una única intervenció sense risc d'interrupció del servei. Els components s'han de traslladar per etapes o onades (*migration waves*). Durant aquesta transició conviu una arquitectura híbrida on determinats serveis s'executen al núvol i d'altres a la infraestructura física local.

Quan dos components situats en entorns diferents es comuniquen, s'introdueix un retard addicional de xarxa per trànsit creuat (*network tromboning*). Una planificació incorrecta pot disparar el nombre de creuaments simultanis en una mateixa transacció i degradar els temps de resposta per sobre dels acords de nivell de servei (SLA).

---

## ⚙️ Regles i Restriccions de la Migració

El pla de migració generat ha de complir estrictament les següents condicions:

1. **Estat final complet:** Tots els components han d'acabar assignats a l'arquitectura *cloud*, sense cap component romanent a *on-premise*.
2. **Sentit únic (sense rollback):** Un cop un component es migra a *cloud*, no pot retornar mai a *on-premise*.
3. **Mida de lot per etapa ($c_{min}, c_{max}$):** A cada etapa del pla s'han de migrar entre **$1$ i $5$ components**. Només l'última etapa pot contenir un nombre inferior si queden menys de $c_{min}$ components per traslladar.
4. **Llindar de latència màxima per camí crític ($l_{max}$):** En finalitzar qualsevol etapa, cap camí crític del sistema pot superar una latència de **$150\text{ ms}$**.
5. **Penalització per canvi d'arquitectura ($l_{extra}$):** Tota invocació entre un mètode resident a *on-premise* i un mètode resident a *cloud* (o a la inversa) rep una penalització fixa de **$30\text{ ms}$**.

---

## 📊 Dades d'Entrada

Els fitxers de dades es troben allotjats a la carpeta `data/` (exclosos del control de versions):

- **`nodes.csv`:** Registre de més de 210.000 mètodes, la seva ubicació d'infraestructura inicial (*on-prem* o *cloud*) i el component al qual pertanyen. Tots els mètodes d'un mateix component comparteixen sempre la mateixa infraestructura.
- **`edges_with_time.csv`:** Relacions d'invocació entre mètodes (`invoker` $\rightarrow$ `invoked`) juntament amb el seu temps de resposta base en microsegons (`avg_time`, convertit a mil·lisegons).
- **`paths.csv`:** Seqüències ordenades de crides que formen les transaccions o camins crítics de negoci que cal preservar sota el llindar $l_{max}$.

---

## 📁 Estructura del Projecte

```text
caixabank-cloud-migration/
├── assets/                    # Logotips i recursos gràfics
│   ├── logo_caixabanktech_dark.png
│   └── logo_caixabanktech_light.png
├── data/                      # Conjunt de dades originals (ignorat per Git)
│   ├── nodes.csv
│   ├── edges.csv
│   ├── edges_with_time.csv
│   └── paths.csv
├── output/
│   └── migration_plan.json    # Fitxer de resultats final
├── src/
│   ├── __init__.py
│   ├── loader.py              # Ingestió i neteja de nodes, arestes i camins
│   ├── graph.py               # Contracció del graf, compactació i millors amics
│   ├── metrics.py             # Avaluació de latències i diagnòstic d'SLA
│   ├── phase1.py              # Fase 1: Reparació voraç de violacions d'SLA
│   ├── phase2.py              # Fase 2: Migració crítica segura per afinitat
│   └── phase3.py              # Fase 3: Backfilling i drenatge de components aïllats
├── main.py                    # Punt d'entrada per executar el pipeline complet
├── requirements.txt           # Dependències del projecte
├── Student Lab - Future Tech Skills.pdf
├── LICENSE                    # Llicència MIT
├── README.md                  # Documentació tècnica (Català)
├── README.es.md               # Documentació tècnica (Español)
└── README.en.md               # Documentació tècnica (English)
```

---

## 🛠️ Instal·lació i Preparació de l'Entorn

### 1. Clonar el repositori
```bash
git clone https://github.com/cescfeliu/CaixaBank-Cloud-Migration.git
cd CaixaBank-Cloud-Migration
```

### 2. Crear i activar l'entorn virtual
En entorns Linux o macOS:
```bash
python3 -m venv venv
source venv/bin/activate
```

En entorns Windows (PowerShell):
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Instal·lar les dependències requerides
```bash
pip install -r requirements.txt
```

### 4. Ubicació de les dades
Assegureu-vos que els arxius `nodes.csv`, `edges_with_time.csv` i `paths.csv` estiguin desats dins del directori local `data/`.

---

## 🚀 Execució

Per executar el pipeline d'avaluació i calcular el pla complet d'etapes:

```bash
python main.py
```

La seqüència d'etapes resultants s'exportarà a `output/migration_plan.json` amb l'estructura requerida pel comitè avaluador:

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

## 👥 Membres de l'Equip
- **Cesc Feliu** ([@cescfeliu](https://github.com/cescfeliu))
- **Júlia Tobaruela** ([@juliatobaruelag](https://github.com/juliatobaruelag))
