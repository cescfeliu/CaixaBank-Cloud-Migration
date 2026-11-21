from src.loader import load_dataset
from src.graph import build_contracted_graph
from src.phase1 import MAX_WAVE_SIZE, compute_path_latency, phase1_repair_violations
from src.phase2 import phase2_migrate_critical


def phase3_migrate_isolated(
    compacted_paths: list[dict],
    isolated_comps: list[str],
    comp_to_arch: dict[str, str],
    migration_plan: list[dict] | None = None,
) -> tuple[list[dict], dict[str, str]]:
    """Fase 3: Empaqueta els components aïllats restants de 5 en 5 sense alterar la latència."""
    if migration_plan is None:
        migration_plan = []

    # Filtrem només els components aïllats que encara són a on-prem
    remaining_isolated = [
        c for c in isolated_comps if comp_to_arch.get(c) == "on-prem"
    ]

    if not remaining_isolated:
        return migration_plan, comp_to_arch

    # La latència màxima ja no canviarà perquè aquests components no toquen cap camí
    current_max_lat = round(
        max(compute_path_latency(p, comp_to_arch) for p in compacted_paths), 2
    )

    # Tallem la llista en onades de 5 components (MAX_WAVE_SIZE)
    for i in range(0, len(remaining_isolated), MAX_WAVE_SIZE):
        wave = remaining_isolated[i : i + MAX_WAVE_SIZE]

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
        compacted_paths, critical_comps, best_friends, comp_to_arch, plan
    )
    etapes_abans = len(plan)

    plan, comp_to_arch = phase3_migrate_isolated(
        compacted_paths, isolated_comps, comp_to_arch, plan
    )

    pendents_totals = sum(1 for arch in comp_to_arch.values() if arch == "on-prem")
    print(f"Etapes Fase 3: {len(plan) - etapes_abans}")
    print(f"Etapes totals acumulades: {len(plan)}")
    print(f"Components pendents a on-prem: {pendents_totals}")