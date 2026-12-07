from src.loader import load_dataset
from src.graph import build_contracted_graph

SLA_LIMIT_MS = 150.0
CROSSING_PENALTY_MS = 30.0
MAX_WAVE_SIZE = 5


def compute_path_latency(
    path_data: dict, comp_to_arch: dict[int, str], penalty_ms: float = CROSSING_PENALTY_MS
) -> float:
    """Compute latency (ms) for a compacted path given the current component placements."""
    latency = path_data["base_latency"]
    for (u, v), weight in path_data["transitions"].items():
        if comp_to_arch[u] != comp_to_arch[v]:
            latency += weight * penalty_ms
    return latency


def get_violated_paths(
    compacted_paths: list[dict],
    comp_to_arch: dict[int, str],
    sla_limit_ms: float = SLA_LIMIT_MS,
    penalty_ms: float = CROSSING_PENALTY_MS,
) -> list[tuple[dict, float]]:
    """Return (path_data, latency_ms) pairs for all paths exceeding sla_limit_ms."""
    violated = []
    for path_data in compacted_paths:
        lat = compute_path_latency(path_data, comp_to_arch, penalty_ms)
        if lat > sla_limit_ms:
            violated.append((path_data, lat))
    return violated


def phase1_repair_violations(
    compacted_paths: list[dict],
    comp_to_arch: dict[int, str],
    migration_plan: list[dict] | None = None,
    isolated_comps: list[str] | None = None,
    max_wave_size: int = MAX_WAVE_SIZE,
    sla_limit_ms: float = SLA_LIMIT_MS,
    penalty_ms: float = CROSSING_PENALTY_MS,
) -> tuple[list[dict], dict[int, str]]:
    """Phase 1: Eliminate initial SLA violations (> sla_limit_ms) greedily per wave,
    backfilling any remaining wave capacity with isolated components.
    """
    if migration_plan is None:
        migration_plan = []
    iso_idx = 0
    while True:
        violated_paths = get_violated_paths(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms)
        if not violated_paths:
            break

        wave_components = []

        # Select up to max_wave_size components sequentially, recomputing violations after each move
        for _ in range(max_wave_size):
            violated_paths = get_violated_paths(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms)
            if not violated_paths:
                break

            scores: dict[int, float] = {}
            for path_data, current_lat in violated_paths:
                severity = current_lat - sla_limit_ms

                for (u, v), weight in path_data["transitions"].items():
                    arch_u, arch_v = comp_to_arch[u], comp_to_arch[v]

                    # Reward eliminating cross-environment hops; penalize introducing new ones
                    if arch_u == "on-prem" and arch_v == "cloud":
                        scores[u] = scores.get(u, 0.0) + (weight * severity)
                    elif arch_u == "cloud" and arch_v == "on-prem":
                        scores[v] = scores.get(v, 0.0) + (weight * severity)
                    elif arch_u == "on-prem" and arch_v == "on-prem":
                        scores[u] = scores.get(u, 0.0) - (weight * severity)
                        scores[v] = scores.get(v, 0.0) - (weight * severity)

            if not scores:
                break

            best_comp = max(scores, key=scores.get)

            # Update placement immediately so subsequent picks in this wave pull connected neighbors
            comp_to_arch[best_comp] = "cloud"
            wave_components.append(best_comp)

        if not wave_components:
            break

        # Backfill unused wave slots with isolated components (0 ms latency impact)
        free_slots = max_wave_size - len(wave_components)
        if free_slots > 0 and isolated_comps:
            while iso_idx < len(isolated_comps) and free_slots > 0:
                iso_c = isolated_comps[iso_idx]
                iso_idx += 1
                if comp_to_arch.get(iso_c) == "on-prem":
                    wave_components.append(iso_c)
                    comp_to_arch[iso_c] = "cloud"
                    free_slots -= 1

        max_lat_after = max(
            compute_path_latency(p, comp_to_arch, penalty_ms) for p in compacted_paths
        )
        migration_plan.append(
            {
                "stage": len(migration_plan) + 1,
                "phase": "Phase 1 - SLA Repair",
                "components": wave_components,
                "max_latency_ms": round(max_lat_after, 2),
            }
        )

    return migration_plan, comp_to_arch


if __name__ == "__main__":
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    graph_data = build_contracted_graph(
        node_to_comp, comp_to_arch, edge_to_time, paths
    )
    compacted_paths = graph_data["compacted_paths"]
    isolated_comps = graph_data["isolated_comps"]

    print(f"Violacions inicials (> {SLA_LIMIT_MS} ms): {len(get_violated_paths(compacted_paths, comp_to_arch))}")

    plan, comp_to_arch = phase1_repair_violations(
        compacted_paths, comp_to_arch, isolated_comps=isolated_comps
    )

    print(f"Etapes executades a la Fase 1: {len(plan)}")
    print(f"Violacions finals (> {SLA_LIMIT_MS} ms): {len(get_violated_paths(compacted_paths, comp_to_arch))}")
    for step in plan:
        print(f"  Etapa {step['stage']}: {step['components']} -> Latència màx: {step['max_latency_ms']} ms")