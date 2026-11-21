from collections import Counter, defaultdict
from src.loader import load_dataset


def build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths, time_divisor=1000.0):
    """
    Contrae el grafo de métodos a nivel de componente, compacta los caminos críticos,
    separa los componentes on-prem en críticos vs. aislados y precalcula los 'mejores amigos'
    (vecinos directos ordenados por frecuencia de llamadas críticas).
    """
    # 1. Identificar todos los componentes que empiezan en 'on-prem'
    all_onprem_comps = {
        comp for comp, arch in comp_to_arch.items()
        if str(arch).strip().lower() == "on-prem"
    }

    compacted_paths = []
    critical_onprem_comps = set()
    # Índice inverso: qué caminos críticos toca cada componente (útil para Fase 1 y Fase 2)
    comp_to_paths = {comp: set() for comp in all_onprem_comps}
    # Mapa de afinidad entre componentes on-prem (para detectar mejores amigos)
    affinity = defaultdict(Counter)

    # 2. Recorrer los caminos críticos (dict {path_id: [(u, v), ...]})
    for path_id, edge_list in paths.items():
        base_latency = 0.0
        comp_transitions = Counter()

        for u, v in edge_list:
            # Ignorar marcas NA (-1, -1) sin cortar el camino
            if u == -1 or v == -1:
                continue

            # Sumar latencia base (misma escala que en metrics.py)
            base_latency += edge_to_time.get((u, v), 0.0) / time_divisor

            comp_u = node_to_comp.get(u)
            comp_v = node_to_comp.get(v)

            # Solo importa si ambos nodos existen y pertenecen a componentes distintos
            if comp_u is not None and comp_v is not None and comp_u != comp_v:
                # Normalizamos el par (ordenado) porque la penalización +30ms es simétrica
                pair = (comp_u, comp_v) if comp_u < comp_v else (comp_v, comp_u)
                comp_transitions[pair] += 1

                # Registrar si alguno de los extremos es un componente on-prem
                if comp_u in all_onprem_comps:
                    critical_onprem_comps.add(comp_u)
                    comp_to_paths[comp_u].add(path_id)
                if comp_v in all_onprem_comps:
                    critical_onprem_comps.add(comp_v)
                    comp_to_paths[comp_v].add(path_id)

        # Acumular pesos entre parejas de componentes on-prem para los 'mejores amigos'
        for (c1, c2), weight in comp_transitions.items():
            if c1 in all_onprem_comps and c2 in all_onprem_comps:
                affinity[c1][c2] += weight
                affinity[c2][c1] += weight

        compacted_paths.append({
            "id": path_id,
            "base_latency": base_latency,
            "transitions": dict(comp_transitions),  # {(comp_A, comp_B): num_saltos}
        })

    # 3. Separar componentes aislados (nunca aparecen en ningún salto entre componentes críticos)
    isolated_onprem_comps = sorted(all_onprem_comps - critical_onprem_comps)

    # 4. Ordenar los vecinos de cada componente crítico de mayor a menor afinidad
    best_friends = {
        comp: [friend for friend, _ in affinity[comp].most_common()]
        for comp in critical_onprem_comps
    }

    # Limpiar el índice inverso para dejar solo los críticos
    critical_comp_to_paths = {
        comp: sorted(comp_to_paths[comp]) for comp in critical_onprem_comps
    }

    return {
        "compacted_paths": compacted_paths,
        "critical_comps": sorted(critical_onprem_comps),
        "isolated_comps": isolated_onprem_comps,
        "comp_to_paths": critical_comp_to_paths,
        "best_friends": best_friends,
    }


if __name__ == "__main__":
    print("1. Carregant dades...")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    print("2. Contraient graf, detectant millors amics i separant components...")
    graph_data = build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths)

    print("\n" + "=" * 50)
    print("RESUM DE CONTRACCIÓ DEL GRAF")
    print("=" * 50)
    print(f"Camins crítics compactats: {len(graph_data['compacted_paths'])}")
    print(f"Components crítics (on-prem): {len(graph_data['critical_comps'])}")
    print(f"Components aïllats (on-prem): {len(graph_data['isolated_comps'])}")

    # Mostrar un ejemplo de mejores amigos si hay componentes críticos
    if graph_data["critical_comps"]:
        sample_comp = graph_data["critical_comps"][0]
        print(f"Exemple millors amics de {sample_comp}: {graph_data['best_friends'][sample_comp][:5]}")
    print("=" * 50)