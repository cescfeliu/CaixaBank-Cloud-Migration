from src.loader import load_dataset
from src.graph import build_contracted_graph
from src.phase1 import (
    SLA_LIMIT_MS,
    CROSSING_PENALTY_MS,
    MAX_WAVE_SIZE,
    compute_path_latency,
    phase1_repair_violations,
)


def is_system_safe(
    compacted_paths: list[dict],
    comp_to_arch: dict[str, str],
    sla_limit_ms: float = SLA_LIMIT_MS,
    penalty_ms: float = CROSSING_PENALTY_MS,
) -> bool:
    """Return True if all compacted paths remain within sla_limit_ms."""
    for path_data in compacted_paths:
        if compute_path_latency(path_data, comp_to_arch, penalty_ms) > sla_limit_ms:
            return False
    return True


def phase2_migrate_critical(
    compacted_paths: list[dict],
    critical_comps: list[str],
    best_friends: dict[str, list[str]],
    comp_to_arch: dict[str, str],
    migration_plan: list[dict] | None = None,
    isolated_comps: list[str] | None = None,
    max_wave_size: int = MAX_WAVE_SIZE,
    sla_limit_ms: float = SLA_LIMIT_MS,
    penalty_ms: float = CROSSING_PENALTY_MS,
) -> tuple[list[dict], dict[str, str]]:
    """Phase 2: Migrate remaining critical components without violating the SLA,
    backfilling incomplete waves with isolated components.
    """
    if migration_plan is None:
        migration_plan = []

    iso_idx = 0

    # Aggregate transition weights between critical component pairs
    comp_edges: dict[str, dict[str, int]] = {c: {} for c in critical_comps}
    for path_data in compacted_paths:
        for (u, v), weight in path_data["transitions"].items():
            if u in comp_edges:
                comp_edges[u][v] = comp_edges[u].get(v, 0) + weight
            if v in comp_edges:
                comp_edges[v][u] = comp_edges[v].get(u, 0) + weight

    while True:
        remaining_on_prem = [
            c for c in critical_comps if comp_to_arch.get(c) == "on-prem"
        ]
        if not remaining_on_prem:
            break

        scores: dict[str, int] = {}
        for comp in remaining_on_prem:
            score = 0
            for nbr, weight in comp_edges.get(comp).items():
                if comp_to_arch[nbr] == "cloud":
                    score += weight
                else:
                    score -= weight
            scores[comp] = score

        ranked_candidates = sorted(
            remaining_on_prem, key=lambda c: scores[c], reverse=True
        )

        wave_found = False

        for seed in ranked_candidates:
            on_prem_friends = [
                f for f in best_friends.get(seed, []) if comp_to_arch[f] == "on-prem"
            ]
            full_group = [seed] + on_prem_friends[: max_wave_size - 1]

            # Lookahead: try largest safe subset from max_wave_size down to 1
            for size in range(len(full_group), 0, -1):
                candidate_wave = full_group[:size]

                for c in candidate_wave:
                    comp_to_arch[c] = "cloud"

                if is_system_safe(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms):
                    free_slots = max_wave_size - len(candidate_wave)
                    if free_slots > 0 and isolated_comps:
                        while iso_idx < len(isolated_comps) and free_slots > 0:
                            iso_c = isolated_comps[iso_idx]
                            iso_idx += 1
                            if comp_to_arch.get(iso_c) == "on-prem":
                                candidate_wave.append(iso_c)
                                comp_to_arch[iso_c] = "cloud"
                                free_slots -= 1

                    max_lat_after = max(
                        compute_path_latency(p, comp_to_arch, penalty_ms) for p in compacted_paths
                    )
                    migration_plan.append(
                        {
                            "stage": len(migration_plan) + 1,
                            "phase": "Phase 2 - Safe Critical Migration",
                            "components": candidate_wave,
                            "max_latency_ms": round(max_lat_after, 2),
                        }
                    )
                    wave_found = True
                    break
                else:
                    # Rollback tentative move when SLA is exceeded
                    for c in candidate_wave:
                        comp_to_arch[c] = "on-prem"

            if wave_found:
                break

        # Fallback: migrate top-ranked candidate individually to prevent deadlock
        if not wave_found:
            best_fallback = ranked_candidates[0]
            comp_to_arch[best_fallback] = "cloud"
            candidate_wave = [best_fallback]

            free_slots = max_wave_size - len(candidate_wave)
            if free_slots > 0 and isolated_comps:
                while iso_idx < len(isolated_comps) and free_slots > 0:
                    iso_c = isolated_comps[iso_idx]
                    iso_idx += 1
                    if comp_to_arch.get(iso_c) == "on-prem":
                        candidate_wave.append(iso_c)
                        comp_to_arch[iso_c] = "cloud"
                        free_slots -= 1

            max_lat_after = max(
                compute_path_latency(p, comp_to_arch, penalty_ms) for p in compacted_paths
            )
            migration_plan.append(
                {
                    "stage": len(migration_plan) + 1,
                    "phase": "Phase 2 - Fallback Single Step",
                    "components": candidate_wave,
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
    critical_comps = graph_data["critical_comps"]
    isolated_comps = graph_data["isolated_comps"]
    best_friends = graph_data["best_friends"]

    plan, comp_to_arch = phase1_repair_violations(
        compacted_paths, comp_to_arch, isolated_comps=isolated_comps
    )
    phase1_stages = len(plan)

    plan, comp_to_arch = phase2_migrate_critical(
        compacted_paths, critical_comps, best_friends, comp_to_arch, plan, isolated_comps
    )

    remaining_critical = sum(1 for c in critical_comps if comp_to_arch[c] == "on-prem")
    final_lat = max(compute_path_latency(p, comp_to_arch) for p in compacted_paths)

    print(f"Phase 1 stages: {phase1_stages}")
    print(f"Phase 2 stages: {len(plan) - phase1_stages}")
    print(f"Remaining critical components on-prem: {remaining_critical}")
    print(f"Max latency after Phase 2: {final_lat:.2f} ms")