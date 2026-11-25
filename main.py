import json
import os
import sys
import time
from datetime import datetime

# Assegurem que el directori arrel estigui al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.loader import load_dataset
from src.graph import build_contracted_graph
from src.phase1 import compute_path_latency, phase1_repair_violations
from src.phase2 import phase2_migrate_critical
from src.phase3 import phase3_migrate_isolated


def main(
    c_max: int = 5,
    c_min: int = 1,
    sla_limit_ms: float = 150.0,
    crossing_penalty_ms: float = 30.0,
):
    """
    Executa el pipeline complet de migració al cloud.
    Tots els paràmetres són configurables des de fora mitjançant arguments de la funció.
    """
    start_time = time.time()

    print("=" * 65)
    print("🚀 PIPELINE D'OPTIMITZACIÓ PER A LA MIGRACIÓ AL CLOUD")
    print("   CaixaBank Tech - Student Lab")
    print("=" * 65)

    print("\n Carregant fitxers de dades")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()
    total_onprem_inicial = sum(1 for arch in comp_to_arch.values() if arch == "on-prem")
    min_teoric = (total_onprem_inicial + c_max - 1) // c_max

    print(f"  • Components inicials a on-premise: {total_onprem_inicial}")
    print(f"  • Total camins crítics: {len(paths)}")
    print(f"  • Mínim teòric d'etapes possibles (c_max={c_max}): {min_teoric}")

    print("\n Contraient el graf i classificant components")
    graph_data = build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths)
    compacted_paths = graph_data["compacted_paths"]
    critical_comps = graph_data["critical_comps"]
    isolated_comps = graph_data["isolated_comps"]
    best_friends = graph_data["best_friends"]

    print(f"  • Components crítics on-prem: {len(critical_comps)}")
    print(f"  • Components aïllats on-prem: {len(isolated_comps)}")

    # Diagnòstic inicial d'SLA
    initial_latencies = [compute_path_latency(p, comp_to_arch, crossing_penalty_ms) for p in compacted_paths]
    initial_max_lat = max(initial_latencies) if initial_latencies else 0.0
    initial_violations = sum(1 for lat in initial_latencies if lat > sla_limit_ms)
    print(f"  • Estat SLA inicial: {initial_violations} violacions (>{sla_limit_ms} ms) | Latència màxima: {initial_max_lat:.2f} ms")

    print("\n Executant la migració...")

    # Fase 1: Sanejament d'SLA
    plan, comp_to_arch = phase1_repair_violations(
        compacted_paths,
        comp_to_arch,
        isolated_comps=isolated_comps,
        max_wave_size=c_max,
        sla_limit_ms=sla_limit_ms,
        penalty_ms=crossing_penalty_ms,
    )
    etapes_fase1 = len(plan)
    print(f"  Fase 1 completada: {etapes_fase1} etapes")

    # Fase 2: Migració crítica segura amb farciment d'aïllats
    plan, comp_to_arch = phase2_migrate_critical(
        compacted_paths,
        critical_comps,
        best_friends,
        comp_to_arch,
        plan,
        isolated_comps,
        max_wave_size=c_max,
        sla_limit_ms=sla_limit_ms,
        penalty_ms=crossing_penalty_ms,
    )
    etapes_fase2 = len(plan) - etapes_fase1
    print(f"  Fase 2 completada: {etapes_fase2} etapes")

    # Fase 3: Backfilling a buits previs i drenatge massiu dels aïllats
    plan, comp_to_arch = phase3_migrate_isolated(
        compacted_paths,
        isolated_comps,
        comp_to_arch,
        plan,
        max_wave_size=c_max,
        penalty_ms=crossing_penalty_ms,
    )
    etapes_fase3 = len(plan) - etapes_fase1 - etapes_fase2
    print(f"  Fase 3 completada: {etapes_fase3} etapes noves")

    etapes_totals = len(plan)
    
    # Diagnòstic final d'SLA
    final_latencies = [compute_path_latency(p, comp_to_arch, crossing_penalty_ms) for p in compacted_paths]
    final_max_lat = max(final_latencies) if final_latencies else 0.0
    final_violations = sum(1 for lat in final_latencies if lat > sla_limit_ms)

    print(f"\n• Latència màxima final: {final_max_lat:.2f} ms (Llindar: {sla_limit_ms} ms) -> {'✓ OK' if final_violations == 0 else '❌ ERROR'}")
    print(f"• Etapes totals aconseguides: {etapes_totals} vs {min_teoric} (mínim teòric)")

    eficiencia = (min_teoric / etapes_totals) * 100.0
    print(f"• Eficiència teòrica de l'algorisme: {eficiencia:.2f}%")

    # Exportació del fitxer de resultats a output/
    os.makedirs("output", exist_ok=True)
    output_path = "output/migration_plan.json"
    execution_time = round(time.time() - start_time, 2)

    result_data = {
        "metadata": {
            "project": "Student Lab - CaixaBank Tech",
            "authors": ["Francesc X. Feliu Pedrós", "Júlia Tobaruela García"],
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "kpis": {
                "total_stages": etapes_totals,
                "theoretical_minimum": min_teoric,
                "efficiency": f"{eficiencia:.2f}%",
            },
            "constraints": {
                "sla_limit_ms": sla_limit_ms,
                "crossing_penalty_ms": crossing_penalty_ms,
                "min_wave_size": c_min,
                "max_wave_size": c_max,
            },
            "sla_performance": {
                "initial_max_latency_ms": round(initial_max_lat, 2),
                "final_max_latency_ms": round(final_max_lat, 2),
                "initial_violations": initial_violations,
                "final_violations": final_violations,
            },
            "phase_breakdown": {
                "phase1": etapes_fase1,
                "phase2": etapes_fase2,
                "phase3": etapes_fase3,
            },
            "execution_time_seconds": execution_time,
        },
        "stages": plan,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result_data, f, indent=2)

    print(f"\n Fitxer de resultats desat a: {output_path}")
    print(f"\n PROCÉS FINALITZAT AMB ÈXIT EN {execution_time} SEGONS")

    return result_data


if __name__ == "__main__":
    main()
