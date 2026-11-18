from src.loader import load_dataset


# Calcula la latència total d'un camí crític
def compute_latency(
    path, node_to_comp, comp_to_arch, edge_to_time, penalty=30.0
):
    temps = 0.0

    # Recorrem cada aresta/crida (u -> v) que compon la transacció
    for u, v in path:
        temps += edge_to_time.get((u, v), 0.0) / 1000.0

        # Recuperem a quin component pertany el node emissor (u) i el receptor (v)
        component_u = node_to_comp.get(u)
        component_v = node_to_comp.get(v)

        # En cas de que estiguin a diferent lloc es suma penalitzacio
        if component_u is not None and component_v is not None:
            if comp_to_arch[component_u] != comp_to_arch[component_v]:
                temps += penalty

    return temps


def evaluate_system(
    paths, node_to_comp, comp_to_arch, edge_to_time, max_lat=150.0
):
    latencies = []  # Llista buida per guardar la latència calculada de cada camí
    violations = 0  # Comptador de quants camins superen els 150 ms

    for path_id, path in paths.items():
        lat = compute_latency(path, node_to_comp, comp_to_arch, edge_to_time)

        latencies.append(lat)

        if lat > max_lat:
            violations += 1

    return {
        "total_paths": len(latencies),
        "violations": violations,
        "is_valid": violations == 0,
        "max_latency": max(latencies) if len(latencies) > 0 else 0.0,
        "avg_latency": (
            (sum(latencies) / len(latencies)) if len(latencies) > 0 else 0.0
        ),
    }


if __name__ == "__main__":
    print("1. Carregant dades")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    print("2. Diagnòstic de l'estat inicial")
    resultat = evaluate_system(paths, node_to_comp, comp_to_arch, edge_to_time)

    print("\n" + "=" * 50)
    print("DIAGNÒSTIC DE RENDIMENT INICIAL")
    print("=" * 50)
    print(f"Total camins avaluats: {resultat['total_paths']}")
    print(f"Camins que superen 150 ms: {resultat['violations']}")
    print(f"Estat vàlid (sense caigudes): {resultat['is_valid']}")
    print(f"Latència màxima registrada: {resultat['max_latency']:.2f} ms")
    print(f"Latència mitjana: {resultat['avg_latency']:.2f} ms")
    print("=" * 50)