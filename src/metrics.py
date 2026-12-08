from src.loader import load_dataset


def compute_latency(
    path, node_to_comp, comp_to_arch, edge_to_time, penalty=30.0
):
    """Compute end-to-end latency (ms) for a raw method path including cross-environment penalties."""
    total_latency = 0.0

    for u, v in path:
        total_latency += edge_to_time.get((u, v), 0.0) / 1000.0

        component_u = node_to_comp.get(u)
        component_v = node_to_comp.get(v)

        if component_u is not None and component_v is not None:
            if comp_to_arch[component_u] != comp_to_arch[component_v]:
                total_latency += penalty

    return total_latency


def evaluate_system(
    paths, node_to_comp, comp_to_arch, edge_to_time, max_lat=150.0
):
    """Evaluate all critical paths against the SLA threshold and return summary metrics."""
    latencies = []
    violations = 0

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
    print("1. Loading dataset...")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    print("2. Initial state diagnostics...")
    result = evaluate_system(paths, node_to_comp, comp_to_arch, edge_to_time)

    print("\n" + "=" * 50)
    print("INITIAL PERFORMANCE DIAGNOSTICS")
    print("=" * 50)
    print(f"Total paths evaluated: {result['total_paths']}")
    print(f"Paths exceeding 150 ms: {result['violations']}")
    print(f"Valid state (no SLA violations): {result['is_valid']}")
    print(f"Max recorded latency: {result['max_latency']:.2f} ms")
    print(f"Average latency: {result['avg_latency']:.2f} ms")
    print("=" * 50)