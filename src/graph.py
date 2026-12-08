from collections import Counter, defaultdict
from src.loader import load_dataset


def build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths, time_divisor=1000.0):
    """Contract the method-level call graph to components, compact critical paths,
    partition on-prem components into critical vs. isolated, and compute affinity rankings.
    """
    all_onprem_comps = {
        comp for comp, arch in comp_to_arch.items()
        if str(arch) == "on-prem"
    }

    compacted_paths = []
    critical_onprem_comps = set()
    comp_to_paths = {comp: set() for comp in all_onprem_comps}
    affinity = defaultdict(Counter)

    for path_id, edge_list in paths.items():
        base_latency = 0.0
        comp_transitions = Counter()

        for u, v in edge_list:
            if u == -1 or v == -1:
                continue

            base_latency += edge_to_time.get((u, v), 0.0) / time_divisor

            comp_u = node_to_comp.get(u)
            comp_v = node_to_comp.get(v)

            if comp_u is not None and comp_v is not None and comp_u != comp_v:
                # Normalize edge pair order because the cross-environment penalty is symmetric
                pair = (comp_u, comp_v) if comp_u < comp_v else (comp_v, comp_u)
                comp_transitions[pair] += 1

                if comp_u in all_onprem_comps:
                    critical_onprem_comps.add(comp_u)
                    comp_to_paths[comp_u].add(path_id)
                if comp_v in all_onprem_comps:
                    critical_onprem_comps.add(comp_v)
                    comp_to_paths[comp_v].add(path_id)

        for (c1, c2), weight in comp_transitions.items():
            if c1 in all_onprem_comps and c2 in all_onprem_comps:
                affinity[c1][c2] += weight
                affinity[c2][c1] += weight

        compacted_paths.append({
            "id": path_id,
            "base_latency": base_latency,
            "transitions": dict(comp_transitions),
        })

    isolated_onprem_comps = sorted(all_onprem_comps - critical_onprem_comps)

    best_friends = {
        comp: [friend for friend, _ in affinity[comp].most_common()]
        for comp in critical_onprem_comps
    }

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
    print("1. Loading dataset...")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    print("2. Contracting graph, computing affinity, and partitioning components...")
    graph_data = build_contracted_graph(node_to_comp, comp_to_arch, edge_to_time, paths)

    print("\n" + "=" * 50)
    print("GRAPH CONTRACTION SUMMARY")
    print("=" * 50)
    print(f"Compacted critical paths: {len(graph_data['compacted_paths'])}")
    print(f"Critical components (on-prem): {len(graph_data['critical_comps'])}")
    print(f"Isolated components (on-prem): {len(graph_data['isolated_comps'])}")

    if graph_data["critical_comps"]:
        sample_comp = graph_data["critical_comps"][0]
        print(f"Sample best_friends for {sample_comp}: {graph_data['best_friends'][sample_comp][:5]}")
    print("=" * 50)