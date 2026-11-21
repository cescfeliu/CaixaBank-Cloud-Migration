from src.loader import load_dataset
from src.graph import build_contracted_graph

SLA_LIMIT_MS = 150.0
CROSSING_PENALTY_MS = 30.0
MAX_WAVE_SIZE = 5


def compute_path_latency(path_data: dict, comp_to_arch: dict[int, str]) -> float:
    """Calcula la latència actual (en ms) d'un camí compactat."""
    latency = path_data["base_time"] #suma fixa de temps del cami
    for (u, v), weight in path_data["comp_edges"].items():
        if comp_to_arch[u] != comp_to_arch[v]:
            latency += weight * CROSSING_PENALTY_MS
    return latency


def get_violated_paths(
    compact_paths: dict[int, dict], comp_to_arch: dict[int, str]
) -> dict[int, float]:
    """Retorna {path_id: latencia_ms} només dels camins que superen els 150 ms."""
    violated = {}
    for path_id, path_data in compact_paths.items():
        lat = compute_path_latency(path_data, comp_to_arch)
        if lat > SLA_LIMIT_MS:
            violated[path_id] = lat
    return violated


def phase1_repair_violations(
    compact_paths: dict[int, dict],
    comp_to_arch: dict[int, str],
    migration_plan: list[dict],
) -> tuple[list[dict], dict[int, str]]:
    """Fase 1: Elimina les violacions inicials (> 150 ms) triant components d'un en un."""
    while True:
        violated_paths = get_violated_paths(compact_paths, comp_to_arch)
        if not violated_paths:
            break  # Tots els camins estan <= 150 ms

        wave_components = []

        # Omplim l'onada triant fins a 5 components d'un en un (recalculant a cada pas)
        for _ in range(MAX_WAVE_SIZE):
            violated_paths = get_violated_paths(compact_paths, comp_to_arch)
            if not violated_paths:
                break

            # Calculem la puntuació voraç (greedy score) dels components on-prem
            scores: dict[int, float] = {}
            for path_id, current_lat in violated_paths.items():
                severity = current_lat - SLA_LIMIT_MS

                for (u, v), weight in compact_paths[path_id]["comp_edges"].items():
                    arch_u, arch_v = comp_to_arch[u], comp_to_arch[v]

                    # Si parla amb cloud -> suma punts (estalvia salts de xarxa)
                    # Si parla amb on-prem -> resta punts (crea salts nous)
                    if arch_u == "on-prem" and arch_v == "cloud":
                        scores[u] = scores.get(u, 0.0) + (weight * severity)
                    elif arch_u == "cloud" and arch_v == "on-prem":
                        scores[v] = scores.get(v, 0.0) + (weight * severity)
                    elif arch_u == "on-prem" and arch_v == "on-prem":
                        scores[u] = scores.get(u, 0.0) - (weight * severity)
                        scores[v] = scores.get(v, 0.0) - (weight * severity)

            if not scores:
                break

            # Triem el component amb la puntuació més alta
            best_comp = max(scores, key=scores.get)

            # Si ja no aporta millora i tenim components a l'onada, tanquem l'etapa
            if scores[best_comp] <= 0 and len(wave_components) > 0:
                break

            # Movem el component al cloud al moment per arrossegar veïns a la següent iteració
            comp_to_arch[best_comp] = "cloud"
            wave_components.append(best_comp)

        if not wave_components:
            break

        max_lat_after = max(
            compute_path_latency(p, comp_to_arch) for p in compact_paths.values()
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
    compact_paths, _, _, _ = build_contracted_graph(
        node_to_comp, comp_to_arch, edge_to_time, paths
    )

    print(f"Violacions inicials (> {SLA_LIMIT_MS} ms): {len(get_violated_paths(compact_paths, comp_to_arch))}")

    plan, comp_to_arch = phase1_repair_violations(compact_paths, comp_to_arch, [])

    print(f"Etapes executades a la Fase 1: {len(plan)}")
    print(f"Violacions finals (> {SLA_LIMIT_MS} ms): {len(get_violated_paths(compact_paths, comp_to_arch))}")
    for step in plan:
        print(f"  Etapa {step['stage']}: {step['components']} -> Latència màx: {step['max_latency_ms']} ms")