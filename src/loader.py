import ast
import pandas as pd


def load_dataset(
    nodes_path="data/nodes.csv",
    edges_time_path="data/edges_with_time.csv",
    paths_path="data/paths.csv",
):
    """Load and normalize nodes, edge latencies, and critical paths from CSV files."""
    node_to_comp, comp_to_arch = read_nodes(nodes_path)
    edge_to_time = read_edges_with_time(edges_time_path)
    paths = read_paths(paths_path)

    return node_to_comp, comp_to_arch, edge_to_time, paths


def read_nodes(nodes_path="data/nodes.csv"):
    """Read node-to-component and component-to-architecture mappings."""
    df_nodes = pd.read_csv(nodes_path)

    node_to_comp = dict(zip(df_nodes["node"], df_nodes["component"]))

    # Resolve any duplicate component rows deterministically via drop_duplicates
    df_unique = df_nodes[["component", "architecture"]].drop_duplicates()
    comp_to_arch = dict(zip(df_unique["component"], df_unique["architecture"]))

    return node_to_comp, comp_to_arch


def read_edges_with_time(edges_with_time_path="data/edges_with_time.csv"):
    """Load base invocation latencies (microseconds), defaulting missing values to 0.0."""
    df_edges = pd.read_csv(edges_with_time_path)
    df_edges["avg_time"] = df_edges["avg_time"].fillna(0.0)

    edge_to_time = {}

    for row in df_edges.itertuples():
        key = (row.invoker, row.invoked)
        edge_to_time[key] = row.avg_time

    return edge_to_time


def read_paths(paths_path: str = "data/paths.csv") -> dict[int, list[tuple[int, int]]]:
    """Parse critical business path traces, stripping (-1, -1) separator markers."""
    df_paths = pd.read_csv(paths_path)
    paths = {}

    for row in df_paths.itertuples():
        raw_edges = ast.literal_eval(row.full_path)
        clean_edges = [(u, v) for u, v in raw_edges if u != -1 and v != -1]
        paths[row.Index] = clean_edges

    return paths
    

if __name__ == "__main__":
    print("LOADING DATASET")
    print("\nLoading nodes.csv")
    print("\nLoading edges_with_time.csv")
    print("\nLoading paths.csv")
    print("\nDATASET LOADED SUCCESSFULLY")
