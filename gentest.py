import os
import random
from collections import defaultdict

# 全域限制，確保符合 |E| ≤ 100, f(e) ≤ 1000
EDGE_LIMIT = 98      # 保守一點留一點 buffer
FLOW_LIMIT = 1000

# ===============================
# Cycle canonical normalization
# ===============================
def normalize_cycle(cyc):
    n = len(cyc)
    if n == 0:
        return cyc

    min_node = min(cyc)
    best_pos = cyc.index(min_node)
    return cyc[best_pos:] + cyc[:best_pos]

# ===============================
# Main generator
# ===============================
def main():
    outdir = "student-test-cases"
    os.makedirs(outdir, exist_ok=True)

    NUM_TC = 20

    for tc in range(1, NUM_TC + 1):
        inName  = f"{outdir}/input{tc:02d}.graph"
        outName = f"{outdir}/input{tc:02d}.truth"

        fin = open(inName, "w")
        fout = open(outName, "w")

        V = random.randint(10, 50)
        s = 1
        t = V

        flow   = defaultdict(int)
        Paths  = []
        Pw     = []
        Cycles = []
        Cw     = []

        def add_flow(u, v, w):
            flow[(u, v)] += w

        def edge_exists(u, v):
            return (u, v) in flow

        def would_exceed_edge_limit(edges, currE):
            newEdges = 0
            for (x, y) in edges:
                if not edge_exists(x, y):
                    newEdges += 1
            return currE + newEdges > EDGE_LIMIT

        def would_exceed_flow_limit(edges, w):
            for (x, y) in edges:
                if flow[(x, y)] + w > FLOW_LIMIT:
                    return True
            return False

        internal_nodes = list(range(2, V))

        # --------------------
        # core nodes：故意選比較大一塊，做 dense 區域
        # --------------------
        if len(internal_nodes) <= 6:
            core_nodes = internal_nodes
        else:
            # 至少 6 個，最多用到 3/4 的 internal nodes
            core_size = max(6, min(len(internal_nodes),
                                   (3 * len(internal_nodes)) // 4))
            core_nodes = random.sample(internal_nodes, core_size)

        # ===========================
        # Phase 1: dense SCC cycles
        # 先把 core_nodes 變成「cycle 超多」的區域
        # ===========================
        if core_nodes:
            SCC_BASE_W = 40
            SCC_DELTA  = 10
            target_scc_cycles = random.randint(6, 10)
            attempts = 0

            while len(Cycles) < target_scc_cycles and attempts < target_scc_cycles * 8:
                attempts += 1
                if len(core_nodes) < 4:
                    break

                max_len = min(12, len(core_nodes))
                min_len = max(4, max_len // 2)
                if min_len > max_len:
                    min_len = max_len

                length = random.randint(min_len, max_len)

                # simple cycle（不重複）→ 加在 core 形成 dense SCC
                cyc = random.sample(core_nodes, length)
                tempEdges = [(cyc[i], cyc[(i+1) % length])
                             for i in range(length)]

                currE = len(flow)
                w = SCC_BASE_W + random.randint(-SCC_DELTA, SCC_DELTA)
                w = max(1, min(w, FLOW_LIMIT))

                if would_exceed_edge_limit(tempEdges, currE):
                    continue
                if would_exceed_flow_limit(tempEdges, w):
                    continue

                for (u, v) in tempEdges:
                    add_flow(u, v, w)

                Cycles.append(cyc)
                Cw.append(w)

        # ===========================
        # Phase 2: high-flow trap paths（短而誤導的 s→t path）
        # ===========================
        TRAP_BASE_W = 300
        TRAP_DELTA  = 100

        trap_paths = random.randint(2, 4)
        attempts = 0

        while trap_paths > 0 and attempts < trap_paths * 6 and core_nodes:
            attempts += 1

            # 中間用 1~2 個 core node，path 很短
            middle_len = random.randint(1, 2)
            middle = random.sample(core_nodes,
                                   min(middle_len, len(core_nodes)))
            nodes = [s] + middle + [t]

            tempEdges = [(nodes[i], nodes[i+1])
                         for i in range(len(nodes)-1)]
            currE = len(flow)

            w = TRAP_BASE_W + random.randint(-TRAP_DELTA, TRAP_DELTA)
            w = max(1, min(w, FLOW_LIMIT))

            if would_exceed_edge_limit(tempEdges, currE):
                continue
            if would_exceed_flow_limit(tempEdges, w):
                continue

            for (u, v) in tempEdges:
                add_flow(u, v, w)

            Paths.append(nodes)
            Pw.append(w)
            trap_paths -= 1

        # ===========================
        # Phase 3: 長且重疊的 s→t paths
        # ===========================
        PATH_BASE_W = 80
        PATH_DELTA  = 20

        attempts = 0
        target_paths = random.randint(8, 12)

        while len(Paths) < target_paths and attempts < target_paths * 10:
            attempts += 1

            if not core_nodes:
                break

            max_internal = min(18, len(core_nodes))
            min_internal = min(10, max_internal)

            if max_internal < 1 or max_internal < min_internal:
                break

            k = random.randint(min_internal, max_internal)

            # 允許重複節點 → 同一路徑裡也會藏 cycle，可以再分解
            middle = random.choices(core_nodes, k=k)
            nodes = [s] + middle + [t]

            tempEdges = [(nodes[i], nodes[i+1])
                         for i in range(len(nodes)-1)]
            currE = len(flow)

            w = PATH_BASE_W + random.randint(-PATH_DELTA, PATH_DELTA)
            w = max(1, min(w, FLOW_LIMIT))

            if would_exceed_edge_limit(tempEdges, currE):
                continue
            if would_exceed_flow_limit(tempEdges, w):
                continue

            for (u, v) in tempEdges:
                add_flow(u, v, w)

            Paths.append(nodes)
            Pw.append(w)

        # ===========================
        # Phase 4: noise cycles（低 flow 的雜訊循環）
        # ===========================
        if core_nodes:
            NOISE_CYCLES = random.randint(2, 4)
            for _ in range(NOISE_CYCLES):
                if len(Cycles) >= 20:
                    break

                max_len = min(6, len(core_nodes))
                if max_len < 3:
                    continue

                length = random.randint(3, max_len)
                cyc = random.sample(core_nodes, length)

                tempEdges = [(cyc[i], cyc[(i+1) % length])
                             for i in range(length)]
                currE = len(flow)
                w = random.randint(1, 5)

                if would_exceed_edge_limit(tempEdges, currE):
                    continue
                if would_exceed_flow_limit(tempEdges, w):
                    continue

                for (u, v) in tempEdges:
                    add_flow(u, v, w)

                Cycles.append(cyc)
                Cw.append(w)

        # ===========================
        # Aggregate + Save
        # ===========================
        edges = [(u, v, f) for (u, v), f in flow.items() if f > 0]

        # PATH 合併：同一條 path 的權重加總
        pathAgg = defaultdict(int)
        for p, w in zip(Paths, Pw):
            pathAgg[tuple(p)] += w

        Paths = [list(k) for k in pathAgg]
        Pw    = list(pathAgg.values())

        if len(Paths) > 20:
            Paths = Paths[:20]
            Pw    = Pw[:20]

        # cycle 合併 + normalize
        cycAgg = defaultdict(int)
        for c, w in zip(Cycles, Cw):
            nc = normalize_cycle(c)
            cycAgg[tuple(nc)] += w

        Cycles = [list(k) for k in cycAgg]
        Cw     = list(cycAgg.values())

        if len(Cycles) > 20:
            Cycles = Cycles[:20]
            Cw     = Cw[:20]

        # --------------------
        # 寫 graph（input）
        # --------------------
        # 確保符合條件
        assert V <= 50
        assert len(edges) <= 100
        for (_, _, fval) in edges:
            assert 1 <= fval <= FLOW_LIMIT

        fin.write(f"{V} {len(edges)}\n")
        for (u, v, fval) in edges:
            fin.write(f"{u} {v} {fval}\n")

        # --------------------
        # 寫 truth（P, C, w）
        # --------------------
        fout.write(f"{len(Paths)} {len(Cycles)}\n")

        for w, p in zip(Pw, Paths):
            fout.write(str(w) + " " + " ".join(map(str, p)) + "\n")

        for w, c in zip(Cw, Cycles):
            # 輸出成閉環 [2,3,5] → [2,3,5,2]
            output_c = list(c) + [c[0]]
            fout.write(str(w) + " " + " ".join(map(str, output_c)) + "\n")

        fin.close()
        fout.close()

    print("Generated 20 hard test cases.")

if __name__ == "__main__":
    main()
