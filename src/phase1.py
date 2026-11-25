from src.loader import load_dataset
from src.graph import build_contracted_graph

SLA_LIMIT_MS = 150.0
CROSSING_PENALTY_MS = 30.0
MAX_WAVE_SIZE = 5


def compute_path_latency(
    path_data: dict, comp_to_arch: dict[int, str], penalty_ms: float = CROSSING_PENALTY_MS
) -> float:
    """Calcula la latència actual (en ms) d'un camí compactat."""
    latency = path_data["base_latency"] #suma fixa de temps del cami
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
    """Retorna {path_id: latencia_ms} només dels camins que superen els 150 ms."""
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
    """Fase 1: Elimina les violacions inicials (> sla_limit_ms) triant components d'un en un,
    aprofitant etapes incompletes (< max_wave_size) per afegir-hi components aïllats."""
    if migration_plan is None:
        migration_plan = []
    iso_idx = 0
    while True:
        violated_paths = get_violated_paths(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms)
        if not violated_paths:
            break  # Tots els camins estan <= 150 ms

        wave_components = []

        # Omplim l'onada triant fins a max_wave_size components d'un en un (recalculant a cada pas)
        for _ in range(max_wave_size):
            violated_paths = get_violated_paths(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms)
            if not violated_paths:
                break

            # Calculem la puntuació voraç (greedy score) dels components on-prem
            scores: dict[int, float] = {}
            for path_data, current_lat in violated_paths:
                severity = current_lat - sla_limit_ms

                for (u, v), weight in path_data["transitions"].items():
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

            # Movem el component al cloud al moment per arrossegar veïns a la següent iteració
            comp_to_arch[best_comp] = "cloud"
            wave_components.append(best_comp)

        if not wave_components:
            break

        # Si l'etapa té menys de max_wave_size components, afegim components aïllats per aprofitar-la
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