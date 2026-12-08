import json
import os
import sys
import time
from datetime import datetime

# Ensure project root is importable when executed directly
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
    """Execute the full three-phase cloud migration optimization pipeline."""
    start_time = time.time()

    print("=" * 65)
    print("CLOUD MIGRATION OPTIMIZATION PIPELINE")
    print("   CaixaBank Tech - Student Lab")
    print("=" * 65)

    print("\nLoading dataset...")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()
    initial_onprem_count = sum(1 for arch in comp_to_arch.values() if arch == "on-prem")
    theoretical_min = (initial_onprem_count + c_max - 1) // c_max

    print(f"  • Initial on-premise components: {initial_onprem_count}")
    print(f"  • Total critical paths: {len(paths)}")
    print(f"  • Theoretical minimum stages (c_max={c_max}): {theoretical_min}")

    print("\nContracting graph and classifying components...")
    graph_data = build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths)
    compacted_paths = graph_data["compacted_paths"]
    critical_comps = graph_data["critical_comps"]
    isolated_comps = graph_data["isolated_comps"]
    best_friends = graph_data["best_friends"]

    print(f"  • Critical on-prem components: {len(critical_comps)}")
    print(f"  • Isolated on-prem components: {len(isolated_comps)}")

    initial_latencies = [compute_path_latency(p, comp_to_arch, crossing_penalty_ms) for p in compacted_paths]
    initial_max_lat = max(initial_latencies) if initial_latencies else 0.0
    initial_violations = sum(1 for lat in initial_latencies if lat > sla_limit_ms)
    print(f"  • Initial SLA status: {initial_violations} violations (>{sla_limit_ms} ms) | Max latency: {initial_max_lat:.2f} ms")

    print("\nRunning migration optimization...")

    plan, comp_to_arch = phase1_repair_violations(
        compacted_paths,
        comp_to_arch,
        isolated_comps=isolated_comps,
        max_wave_size=c_max,
        sla_limit_ms=sla_limit_ms,
        penalty_ms=crossing_penalty_ms,
    )
    phase1_stages = len(plan)
    print(f"  Phase 1 completed: {phase1_stages} stages")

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
    phase2_stages = len(plan) - phase1_stages
    print(f"  Phase 2 completed: {phase2_stages} stages")

    plan, comp_to_arch = phase3_migrate_isolated(
        compacted_paths,
        isolated_comps,
        comp_to_arch,
        plan,
        max_wave_size=c_max,
        penalty_ms=crossing_penalty_ms,
    )
    phase3_stages = len(plan) - phase1_stages - phase2_stages
    print(f"  Phase 3 completed: {phase3_stages} new stages")

    total_stages = len(plan)

    final_latencies = [compute_path_latency(p, comp_to_arch, crossing_penalty_ms) for p in compacted_paths]
    final_max_lat = max(final_latencies) if final_latencies else 0.0
    final_violations = sum(1 for lat in final_latencies if lat > sla_limit_ms)

    print(f"\n• Final max latency: {final_max_lat:.2f} ms (Threshold: {sla_limit_ms} ms) -> {'✓ OK' if final_violations == 0 else '❌ ERROR'}")
    print(f"• Total stages achieved: {total_stages} vs {theoretical_min} (theoretical minimum)")

    efficiency = (theoretical_min / total_stages) * 100.0
    print(f"• Theoretical algorithm efficiency: {efficiency:.2f}%")

    os.makedirs("output", exist_ok=True)
    output_path = "output/migration_plan.json"
    execution_time = round(time.time() - start_time, 2)

    result_data = {
        "metadata": {
            "project": "Student Lab - CaixaBank Tech",
            "authors": ["Francesc X. Feliu Pedrós", "Júlia Tobaruela García"],
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "kpis": {
                "total_stages": total_stages,
                "theoretical_minimum": theoretical_min,
                "efficiency": f"{efficiency:.2f}%",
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
                "phase1": phase1_stages,
                "phase2": phase2_stages,
                "phase3": phase3_stages,
            },
            "execution_time_seconds": execution_time,
        },
        "stages": plan,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result_data, f, indent=2)

    print(f"\nResults saved to: {output_path}")
    print(f"\nPROCESS COMPLETED SUCCESSFULLY IN {execution_time} SECONDS")

    return result_data


if __name__ == "__main__":
    main()
