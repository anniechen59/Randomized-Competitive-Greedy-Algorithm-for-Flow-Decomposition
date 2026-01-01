def load_graph(graph_path):
    """讀取原始 .graph 檔案，回傳 edges={(u,v):flow}"""
    edges = {}
    with open(graph_path) as f:
        first = f.readline().split()
        V, E = map(int, first)
        for _ in range(E):
            u, v, w = map(int, f.readline().split())
            edges[(u, v)] = w
    return edges


def load_output(out_path):
    """讀取你的 decomposition (.out)"""
    with open(out_path) as f:
        p, c = map(int, f.readline().split())

        paths = []
        path_w = []
        for _ in range(p):
            arr = list(map(int, f.readline().split()))
            w = arr[0]
            nodes = arr[1:]
            paths.append(nodes)
            path_w.append(w)

        cycles = []
        cycle_w = []
        for _ in range(c):
            arr = list(map(int, f.readline().split()))
            w = arr[0]
            nodes = arr[1:]
            cycles.append(nodes)
            cycle_w.append(w)

    return (paths, path_w), (cycles, cycle_w)


def accumulate_flow(paths, Pw, cycles, Cw):
    """將 path & cycle 的流量累積到 reconstructed edge flow table"""

    recon = {}

    # 處理 paths
    for nodes, w in zip(paths, Pw):
        for i in range(len(nodes) - 1):
            u, v = nodes[i], nodes[i + 1]
            recon[(u, v)] = recon.get((u, v), 0) + w

    # 處理 cycles
    for nodes, w in zip(cycles, Cw):
        n = len(nodes)
        for i in range(n):
            u = nodes[i]
            v = nodes[(i + 1) % n]
            recon[(u, v)] = recon.get((u, v), 0) + w

    return recon


def compare(original, recon):
    """比對 reconstructed flow 是否與 original 完全一致"""

    ok = True

    print("\n=== Checking Flow Conservation ===")

    # 檢查每條 edge 是否一致
    for edge, w in original.items():
        rw = recon.get(edge, 0)
        if rw != w:
            print(f"FAIL edge {edge}: original={w}, reconstructed={rw}")
            ok = False

    # 找 recon 裡面多餘的 edge
    for edge, rw in recon.items():
        if edge not in original:
            print(f"FAIL extra edge {edge} produced in decomposition with flow={rw}")
            ok = False

    if ok:
        print("PASS: Flow decomposition matches EXACTLY.")
    else:
        print("FAIL: Flow mismatch detected.")

    return ok


def run_checker(graph_file, out_file):
    print(f"\nLoading graph: {graph_file}")
    original = load_graph(graph_file)

    print(f"Loading output: {out_file}")
    (paths, Pw), (cycles, Cw) = load_output(out_file)

    recon = accumulate_flow(paths, Pw, cycles, Cw)

    compare(original, recon)



if __name__ == "__main__":
    # 修改成你的檔名即可
    graph_file = "student-test-cases/input03.graph"
    out_file   = "outputs/input03.out"

    run_checker(graph_file, out_file)
