from src.loader import load_dataset
from src.graph import build_contracted_graph
from src.phase1 import (
    MAX_WAVE_SIZE,
    CROSSING_PENALTY_MS,
    compute_path_latency,
    phase1_repair_violations,
)
from src.phase2 import phase2_migrate_critical


def phase3_migrate_isolated(
    compacted_paths: list[dict],
    isolated_comps: list[str],
    comp_to_arch: dict[str, str],
    migration_plan: list[dict] | None = None,
    max_wave_size: int = MAX_WAVE_SIZE,
    penalty_ms: float = CROSSING_PENALTY_MS,
) -> tuple[list[dict], dict[str, str]]:
    """Fase 3: Rellena huecos (< max_wave_size) en etapas previas y empaqueta el resto de max_wave_size en max_wave_size."""
    if migration_plan is None:
        migration_plan = []

    # Filtrem només els components aïllats que encara són a on-prem
    remaining_isolated = [
        c for c in isolated_comps if comp_to_arch.get(c) == "on-prem"
    ]

    if not remaining_isolated:
        return migration_plan, comp_to_arch

    # 1. BACKFILLING: Rellenar etapas previas (Fase 1 y Fase 2) con menos de max_wave_size componentes
    idx = 0
    for stage in migration_plan:
        if idx >= len(remaining_isolated):
            break

        free_slots = max_wave_size - len(stage["components"])
        if free_slots > 0:
            fillers = remaining_isolated[idx : idx + free_slots]
            stage["components"].extend(fillers)
            for c in fillers:
                comp_to_arch[c] = "cloud"
            idx += len(fillers)

    # 2. BATCH PACKING: Empaquetar los aislados que aún queden en nuevas ondas de max_wave_size
    leftover_isolated = remaining_isolated[idx:]
    if leftover_isolated:
        current_max_lat = round(
            max(compute_path_latency(p, comp_to_arch, penalty_ms) for p in compacted_paths), 2
        )

        for i in range(0, len(leftover_isolated), max_wave_size):
            wave = leftover_isolated[i : i + max_wave_size]

            for c in wave:
                comp_to_arch[c] = "cloud"

            migration_plan.append(
                {
                    "stage": len(migration_plan) + 1,
                    "phase": "Phase 3 - Isolated Batch Packing",
                    "components": wave,
                    "max_latency_ms": current_max_lat,
                }
            )

    return migration_plan, comp_to_arch

if __name__ == "__main__":
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()
    graph_data = build_contracted_graph(
        node_to_comp, comp_to_arch, edge_to_time, paths
    )
    compacted_paths = graph_data["compacted_paths"]
    critical_comps = graph_data["critical_comps"]
    isolated_comps = graph_data["isolated_comps"]
    best_friends = graph_data["best_friends"]

    plan, comp_to_arch = phase1_repair_violations(compacted_paths, comp_to_arch)
    plan, comp_to_arch = phase2_migrate_critical(
        compacted_paths, critical_comps, best_friends, comp_to_arch, plan, isolated_comps
    )
    etapes_abans = len(plan)

    plan, comp_to_arch = phase3_migrate_isolated(
        compacted_paths, isolated_comps, comp_to_arch, plan
    )

    pendents_totals = sum(1 for arch in comp_to_arch.values() if arch == "on-prem")
    print(f"Etapes Fase 3: {len(plan) - etapes_abans}")
    print(f"Etapes totals acumulades: {len(plan)}")
    print(f"Components pendents a on-prem: {pendents_totals}")