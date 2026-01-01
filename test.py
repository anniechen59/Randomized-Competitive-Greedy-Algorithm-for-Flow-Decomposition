#!/usr/bin/env python3
import sys
import os
from collections import defaultdict

# 增加遞迴深度，防止長路徑爆棧
sys.setrecursionlimit(200000)

class Edge:
    def __init__(self, u, v, capacity, original_id):
        self.u = u
        self.v = v
        self.capacity = capacity
        self.original_id = original_id

def main():
    if len(sys.argv) != 2:
        return

    input_path = sys.argv[1]
    out_dir = "outputs"
    os.makedirs(out_dir, exist_ok=True)

    with open(input_path, "r") as f:
        data = f.read().strip().split()

    if not data:
        return

    it = iter(data)
    try:
        V = int(next(it))
        E = int(next(it))
        
        all_edges = []
        adj = defaultdict(list)
        
        for i in range(E):
            u = int(next(it))
            v = int(next(it))
            cap = int(next(it))
            edge = Edge(u, v, cap, i)
            all_edges.append(edge)
            if cap > 0:
                adj[u].append(edge)
                
    except StopIteration:
        return

    s, t = 1, V
    Paths = []
    Pw = []
    Cycles = []
    Cw = []

    # ==========================================
    # Phase 1: Path Decomposition (s -> t)
    # ==========================================
    while True:
        stack = [(s, None)]
        parent = {s: (None, None)}
        visited = {s}
        path_end_node = None
        
        while stack:
            u, _ = stack.pop()
            if u == t:
                path_end_node = u
                break
            
            # DFS 找路徑
            for edge in adj[u]:
                if edge.capacity > 0 and edge.v not in visited:
                    visited.add(edge.v)
                    parent[edge.v] = (u, edge)
                    stack.append((edge.v, edge))
        
        if path_end_node is None:
            break

        # 重建路徑
        path_nodes = []
        path_edges_obj = []
        curr = t
        while curr != s:
            prev_node, edge = parent[curr]
            path_nodes.append(curr)
            path_edges_obj.append(edge)
            curr = prev_node
        path_nodes.append(s)
        path_nodes.reverse()
        
        # 計算瓶頸
        bn = min(e.capacity for e in path_edges_obj)
        
        # 扣除流量
        for e in path_edges_obj:
            e.capacity -= bn
            
        Paths.append(path_nodes)
        Pw.append(bn)

    # ==========================================
    # Phase 2: Cycle Decomposition (修正閉環輸出)
    # ==========================================
    while True:
        cycle_found = False
        
        # 檢查所有還有出流量的點
        for start_node in range(1, V + 1):
            if not any(e.capacity > 0 for e in adj[start_node]):
                continue
                
            trace = [] 
            visited_map = {} 
            curr = start_node
            
            while True:
                next_edge = None
                for e in adj[curr]:
                    if e.capacity > 0:
                        next_edge = e
                        break
                
                if next_edge is None:
                    break 
                
                if curr in visited_map:
                    # 找到循環！
                    start_idx = visited_map[curr]
                    cycle_segment = trace[start_idx:]
                    
                    cycle_edges = [x[1] for x in cycle_segment]
                    cycle_nodes = [x[0] for x in cycle_segment]
                    
                    # ------------------------------------------------
                    # [重點修正] 強制把起點加到最後，形成閉環
                    # ------------------------------------------------
                    cycle_nodes.append(cycle_nodes[0]) 

                    bn = min(e.capacity for e in cycle_edges)
                    for e in cycle_edges:
                        e.capacity -= bn
                        
                    Cycles.append(cycle_nodes)
                    Cw.append(bn)
                    cycle_found = True
                    break
                
                visited_map[curr] = len(trace)
                trace.append((curr, next_edge))
                curr = next_edge.v
            
            if cycle_found:
                break
        
        if not cycle_found:
            break

    # ==========================================
    # Phase 3: Cleanup (處理殘餘流量 - 視為路徑)
    # ==========================================
    for e in all_edges:
        if e.capacity > 0:
            # 把剩下的邊當作短路徑輸出
            Paths.append([e.u, e.v])
            Pw.append(e.capacity)
            e.capacity = 0

    # ==========================================
    # 輸出檔案
    # ==========================================
    base = os.path.basename(input_path)
    name, _ = os.path.splitext(base)
    out_path = os.path.join(out_dir, f"{name}.out")

    with open(out_path, "w") as fout:
        fout.write(f"{len(Paths)} {len(Cycles)}\n")
        for w, p in zip(Pw, Paths):
            fout.write(" ".join([str(w)] + [str(x) for x in p]) + "\n")
        for w, c in zip(Cw, Cycles):
            fout.write(" ".join([str(w)] + [str(x) for x in c]) + "\n")

if __name__ == "__main__":
    main()