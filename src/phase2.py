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
    """Comprova que cap camí compactat superi el llindar d'SLA."""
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
    """Fase 2: Migra la resta de components crítics sense trencar mai el límit d'SLA,
    aprofitant etapes incompletes (< max_wave_size) per afegir-hi components aïllats."""
    if migration_plan is None:
        migration_plan = []

    iso_idx = 0

    # Precalculem el num total de connexions entre cada parella de components crítics
    comp_edges: dict[str, dict[str, int]] = {c: {} for c in critical_comps} # per cada component critic creem una entrada al diccionari, on c es la clau
    for path_data in compacted_paths:
        for (u, v), weight in path_data["transitions"].items():
            if u in comp_edges:
                comp_edges[u][v] = comp_edges[u].get(v, 0) + weight #sumem el numero de cops que un crida a l'altre
            if v in comp_edges:
                comp_edges[v][u] = comp_edges[v].get(u, 0) + weight

    while True:
        # Busquem quins components crítics encara queden a on-prem
        remaining_on_prem = [
            c for c in critical_comps if comp_to_arch.get(c) == "on-prem"
        ]
        if not remaining_on_prem:
            break  # Tots els components crítics ja són al cloud

        # Calculem la puntuació greedy dels components crítics on-prem
        scores: dict[str, int] = {}
        for comp in remaining_on_prem:
            score = 0
            for nbr, weight in comp_edges.get(comp).items():
                # Si parla amb cloud -> suma punts (estalvia salts de xarxa)
                # Si parla amb on-prem -> resta punts (crea salts nous)
                if comp_to_arch[nbr] == "cloud":
                    score += weight
                else:
                    score -= weight
            scores[comp] = score

        # Ordenem els candidats de millor a pitjor puntuació
        ranked_candidates = sorted(
            remaining_on_prem, key=lambda c: scores[c], reverse=True
        )
        # indico lo que ordeno, criterio ordenacion, ind i co ordenacion de mayor a menor

        wave_found = False

        # Provem cada candidat juntament amb els seus millors amics que encara siguin a on-prem
        #
        for seed in ranked_candidates:
            on_prem_friends = [ # cojemos amigos on prem de el componente que tenga mayor puntuacion
                f for f in best_friends.get(seed, []) if comp_to_arch[f] == "on-prem"
            ]
            full_group = [seed] + on_prem_friends[: max_wave_size - 1] 

            # Lookahead: provem grups de max_wave_size fins a 1 fins trobar el més gran que no passi de sla_limit_ms
            for size in range(len(full_group), 0, -1): #empezamos con el grupo completo de 5 y vamos decrementando
                candidate_wave = full_group[:size]

                # Movem virtualment el grup al cloud per comprovar si la latència aguanta
                for c in candidate_wave:
                    comp_to_arch[c] = "cloud"

                if is_system_safe(compacted_paths, comp_to_arch, sla_limit_ms, penalty_ms):
                    # Si l'etapa té menys de max_wave_size components, afegim components aïllats per aprofitar-la
                    free_slots = max_wave_size - len(candidate_wave)
                    if free_slots > 0 and isolated_comps: #rellenamos con un isolated si quedan huecos libres
                        while iso_idx < len(isolated_comps) and free_slots > 0:
                            iso_c = isolated_comps[iso_idx]
                            iso_idx += 1
                            if comp_to_arch.get(iso_c) == "on-prem":
                                candidate_wave.append(iso_c)
                                comp_to_arch[iso_c] = "cloud"
                                free_slots -= 1

                    # El moviment és segur: consolidem l'etapa al pla de migració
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
                    # Rollback: algun camí ha passat de sla_limit_ms, desfem el moviment i provem amb menys
                    for c in candidate_wave:
                        comp_to_arch[c] = "on-prem"

            if wave_found:
                break

        # Si cap moviment individual manté <= sla_limit_ms, movem el millor candidat d'un en un per desbloquejar
        if not wave_found:
            #Movem el millor candidat al cloud encara que superi el limit per desbloquejar 
            best_fallback = ranked_candidates[0]
            comp_to_arch[best_fallback] = "cloud"
            candidate_wave = [best_fallback]

            # Aprofitem també l'etapa de fallback amb components aïllats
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

    # Executem primer la Fase 1 per deixar tots els camins <= 150 ms
    plan, comp_to_arch = phase1_repair_violations(
        compacted_paths, comp_to_arch, isolated_comps=isolated_comps
    )
    etapes_fase1 = len(plan)

    # Executem la Fase 2 sobre l'estat ja sanejat aprofitant buits amb components aïllats
    plan, comp_to_arch = phase2_migrate_critical(
        compacted_paths, critical_comps, best_friends, comp_to_arch, plan, isolated_comps
    )

    critics_pendents = sum(1 for c in critical_comps if comp_to_arch[c] == "on-prem")
    lat_final = max(compute_path_latency(p, comp_to_arch) for p in compacted_paths)

    print(f"Etapes Fase 1: {etapes_fase1}")
    print(f"Etapes Fase 2: {len(plan) - etapes_fase1}")
    print(f"Components crítics pendents a on-prem: {critics_pendents}")
    print(f"Latència màxima en acabar Fase 2: {lat_final:.2f} ms")