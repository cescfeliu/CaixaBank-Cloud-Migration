import ast
import pandas as pd


def load_dataset(nodes_path="data/nodes.csv",edges_time_path="data/edges_with_time.csv",
    paths_path="data/paths.csv"):
    node_to_comp, comp_to_arch = read_nodes(nodes_path)
    edge_to_time = read_edges_with_time(edges_time_path)
    paths = read_paths(paths_path)

    return node_to_comp, comp_to_arch, edge_to_time, paths


def read_nodes(nodes_path="data/nodes.csv"):
    df_nodes = pd.read_csv(nodes_path)

    # Clau: L'identificador del node / mètode. Valor: L'identificador del component al qual pertany.
    node_to_comp = dict(zip(df_nodes["node"], df_nodes["component"]))

    # Clau: L'identificador del component. Valor: La ubicació o arquitectura actual ('on-prem' o 'cloud').
    df_unique = df_nodes[["component", "architecture"]].drop_duplicates()
    comp_to_arch = dict(zip(df_unique["component"], df_unique["architecture"]))

    return node_to_comp, comp_to_arch


def read_edges_with_time(edges_with_time_path="data/edges_with_time.csv"):
    # invoker (node que fa la crida) | invoked (node que rep la crida i s'executa) | avg_time
    df_edges = pd.read_csv(edges_with_time_path)
    df_edges["avg_time"] = df_edges["avg_time"].fillna(0.0)

    edge_to_time = {}

    for fila in df_edges.itertuples():
        clau = (fila.invoker, fila.invoked)
        valor = fila.avg_time

        edge_to_time[clau] = valor

    return edge_to_time


def read_paths(paths_path="data/paths.csv"):
    df_paths = pd.read_csv(paths_path)

    paths = {}

    for fila in df_paths.itertuples():
        # ast.literal_eval analitza la cadena i la transforma en una llista real de tuples
        llista_arestes = ast.literal_eval(fila.full_path)

        paths[fila.Index] = llista_arestes

    return paths


if __name__ == "__main__":
    print("=" * 60)
    print("TEST DE CÀRREGA DE DADES (CaixaBank Cloud Migration)")
    print("=" * 60)

    # 1. Validació de nodes i components
    print("\n[1/3] Carregant nodes.csv...")
    node_to_comp, comp_to_arch = read_nodes()
    print(f" -> Total nodes (mètodes): {len(node_to_comp)}")
    print(f" -> Total components únics: {len(comp_to_arch)}")

    node_demo = next(iter(node_to_comp))
    comp_demo = node_to_comp[node_demo]
    print(
        f"    Exemple: Node {node_demo} -> Component {comp_demo} ({comp_to_arch[comp_demo]})"
    )

    # 2. Validació de latències base
    print("\n[2/3] Carregant edges_with_time.csv...")
    edge_to_time = read_edges_with_time()
    print(f" -> Total crides amb mesura: {len(edge_to_time)}")

    aresta_demo = next(iter(edge_to_time))
    print(
        f"    Exemple: Crida {aresta_demo} -> Latència base: {edge_to_time[aresta_demo]:.2f} ms"
    )

    # 3. Validació dels camins crítics
    print("\n[3/3] Carregant paths.csv...")
    paths = read_paths()
    print(f" -> Total camins crítics: {len(paths)}")

    path_id_demo = next(iter(paths))
    primer_cami = paths[path_id_demo]
    print(f"    Exemple: Camí ID {path_id_demo}")
    print(f"    Passos ({len(primer_cami)} salts): {primer_cami}")
    print(f"    Tipus de l'objecte: {type(primer_cami)} (tupla: {type(primer_cami[0])})")

    print("\n" + "=" * 60)
    print("TOTES LES DADES S'HAN CARREGAT CORRECTAMENT EN MEMÒRIA!")
    print("=" * 60)