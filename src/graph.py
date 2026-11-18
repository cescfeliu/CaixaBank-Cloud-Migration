from src.loader import load_dataset


if __name__ == "__main__":
    print("1. Carregant dades")
    node_to_comp, comp_to_arch, edge_to_time, paths = load_dataset()

    