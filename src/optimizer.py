SLA_LIMIT_MS = 150.0
CROSSING_PENALTY_MS = 30.0
MAX_WAVE_SIZE = 5


def compute_path_latency(path_data: dict, comp_to_arch: dict[int, str]) -> float:
    """Calcula la latència actual (en ms) d'un camí compactat."""
    latency = path_data["base_time"]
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
    
    # Repetim etapes mentre quedi algun camí per sobre de 150 ms
    while True:
        violated_paths = get_violated_paths(compact_paths, comp_to_arch)
        if not violated_paths:
            break  # Tots els camins estan <= 150 ms, passem a la Fase 2!

        wave_components = []

        # Omplim l'onada triant fins a 5 components D'UN EN UN
        for _ in range(MAX_WAVE_SIZE):
            # 1. Recalculem quins camins segueixen trencats després del moviment anterior
            violated_paths = get_violated_paths(compact_paths, comp_to_arch)
            if not violated_paths:
                break

            # 2. Calculem la nota voraç (greedy score) de cada component on-prem
            scores: dict[int, float] = {}
            for path_id, current_lat in violated_paths.items():
                severity = current_lat - SLA_LIMIT_MS  # Com més greu, més pes té

                for (u, v), weight in compact_paths[path_id]["comp_edges"].items():
                    arch_u, arch_v = comp_to_arch[u], comp_to_arch[v]

                    # Si parla amb cloud -> suma punts (estalvia salts)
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

            # 3. Triem el millor candidat local (el de puntuació més alta)
            best_comp = max(scores, key=scores.get)

            # Si el millor candidat ja no millora res i ja tenim gent a l'onada, tanquem l'onada
            if scores[best_comp] <= 0 and len(wave_components) > 0:
                break

            # 4. El movem al cloud AL MOMENT perquè la següent iteració del for el vegi allà
            comp_to_arch[best_comp] = "cloud"
            wave_components.append(best_comp)

        # Protecció per evitar bucle infinit si algun camí tingués temps base CPU > 150 ms
        if not wave_components:
            break

        # Registrem l'etapa completada al pla de migració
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