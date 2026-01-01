# Total Score across all tests: 506
# Final Total Score across all tests: 940
#!/usr/bin/env python3
import sys
import os
import math
import random
import time
import heapq
from collections import defaultdict, deque

sys.setrecursionlimit(10**8)

# ============================================================
# Utility & Search Functions
# ============================================================

def get_max_edge_flow(adj, flow, V):
    mx = 0
    for u in range(1, V + 1):
        for v in adj[u]:
            f = flow.get((u, v), 0)
            if f > mx:
                mx = f
    return mx

def find_widest_path(adj, flow, V, s, t, rng):
    """
    Finds a path with high bottleneck capacity, but adds NOISE to the capacity
    to prevent the algorithm from always picking the same 'greedy' path 
    that might fragment the graph.
    """
    max_cap = [-1] * (V + 1)
    max_cap[s] = float('inf')
    parent = {s: None}
    
    # Priority Queue: (-capacity, u)
    pq = [(-float('inf'), s)]
    
    while pq:
        d, u = heapq.heappop(pq)
        d = -d  # Convert back to positive
        
        if u == t:
            break
            
        if d < max_cap[u]:
            continue
        
        # 1. 隨機打亂鄰居順序
        neighbors = [v for v in adj[u] if flow.get((u, v), 0) > 0]
        rng.shuffle(neighbors) 

        for v in neighbors:
            true_flow = flow.get((u, v), 0)
            
  
            noise = rng.uniform(0.8, 1.2) 
            perceived_flow = true_flow * noise
            

            new_cap = min(d, perceived_flow)
            
            if new_cap > max_cap[v]:
                max_cap[v] = new_cap
                parent[v] = u
                heapq.heappush(pq, (-new_cap, v))
    
    if t not in parent:
        return None, 0

    path = []
    curr = t
    while curr is not None:
        path.append(curr)
        curr = parent[curr]
    path.reverse()
    

    if not path: return None, 0
    
    true_bn = float('inf')
    for i in range(len(path)-1):
        f = flow.get((path[i], path[i+1]), 0)
        if f < true_bn:
            true_bn = f
            
    return path, true_bn

# ============================================================
# Cycle Extraction (Optimized)
# ============================================================

def find_cycle_dfs(adj, flow, start_node, rng):
    vis = {} 
    parent_map = {}
    path_nodes = {start_node}
    
    nbs = [v for v in adj[start_node] if flow.get((start_node, v), 0) > 0]
    # Add noise to randomize search
    nbs.sort(key=lambda x: flow.get((start_node, x), 0) * rng.uniform(0.9, 1.1), reverse=True)
    
    stack = [(start_node, iter(nbs))]
    vis[start_node] = 1
    
    while stack:
        u, children = stack[-1]
        try:
            v = next(children)
            if v in path_nodes:
                cyc = [v]
                cur = u
                while cur != v:
                    cyc.append(cur)
                    cur = parent_map.get(cur, v)
                    if cur == v: break 
                cyc.reverse()
                return cyc
            
            if v not in vis:
                vis[v] = 1
                path_nodes.add(v)
                parent_map[v] = u
                v_nbs = [k for k in adj[v] if flow.get((v, k), 0) > 0]
                v_nbs.sort(key=lambda x: flow.get((v, x), 0) * rng.uniform(0.9, 1.1), reverse=True)
                stack.append((v, iter(v_nbs)))     
        except StopIteration:
            stack.pop()
            path_nodes.remove(u)
            vis[u] = 2
    return None

def get_best_cycle(adj, flow, V, rng):
    """
    Scans for the cycle with the LARGEST bottleneck.
    """
    candidates = []
    
    # Gather potential start nodes (nodes with high output flow)
    node_flow_out = []
    for u in range(1, V + 1):
        f_out = sum(flow.get((u, v), 0) for v in adj[u])
        if f_out > 0:
            node_flow_out.append((f_out, u))
    
    if not node_flow_out:
        return None, 0

    node_flow_out.sort(key=lambda x: x[0], reverse=True)
    
    # Check top K active nodes
    check_limit = min(len(node_flow_out), 25)
    
    for _, start_node in node_flow_out[:check_limit]:
        cyc = find_cycle_dfs(adj, flow, start_node, rng)
        if cyc:
            bn = min(flow[(cyc[i], cyc[(i+1) % len(cyc)])] for i in range(len(cyc)))
            # Prioritize Cycle with larger bottleneck
            candidates.append((bn, cyc))
            
            # Early exit if we found a massive cycle
            if bn > node_flow_out[0][0] * 0.9:
                return cyc, bn

    if not candidates:
        return None, 0
    
    candidates.sort(key=lambda x: x[0], reverse=True)
    return candidates[0][1], candidates[0][0]

# ============================================================
# Merge and Canonicalization
# ============================================================

def canonical_cycle(cyc):
    if not cyc: return tuple()
    n = len(cyc)
    m = min(cyc)
    candidates = []
    for i in range(n):
        if cyc[i] == m:
            candidates.append(tuple(cyc[i:] + cyc[:i]))
    return min(candidates)

def aggressive_merge(Paths, Pw, Cycles, Cw):
    path_map = defaultdict(int)
    for p, w in zip(Paths, Pw):
        path_map[tuple(p)] += w
    newP, newPw = [], []
    for p, w in path_map.items():
        if w > 0: newP.append(list(p)), newPw.append(w)

    cyc_map = defaultdict(int)
    for c, w in zip(Cycles, Cw):
        cyc_map[canonical_cycle(c)] += w
    newC, newCw = [], []
    for c, w in cyc_map.items():
        if w > 0: newC.append(list(c)), newCw.append(w)

    return newP, newPw, newC, newCw

# ============================================================
# Core Logic: Competitive Decomposition
# ============================================================

def decompose_flow_competitive(V, edges, s, t, seed):
    rng = random.Random(seed)

    adj = [[] for _ in range(V + 1)]
    flow = defaultdict(int)
    for u, v, f in edges:
        if f > 0:
            adj[u].append(v)
            flow[(u, v)] += f

    Paths, Pw = [], []
    Cycles, Cw = [], []

    while True:
        # 1. Find Widest Path Candidate (With Noise!)
        # Pass rng here so it can use the noise logic
        path_cand, path_bn = find_widest_path(adj, flow, V, s, t, rng)
        
        # 2. Find Widest Cycle Candidate
        cyc_cand, cyc_bn = get_best_cycle(adj, flow, V, rng)
        
        # Stop if nothing left
        if (not path_cand or path_bn == 0) and (not cyc_cand or cyc_bn == 0):
            break

        # 3. COMPETITION LOGIC
        
        # Expand Bias Range: 0.5 (Path Favor) to 3.0 (Cycle Favor)
        bias = rng.uniform(0.5, 3.0) 

        take_cycle = False
        
        if cyc_cand and cyc_bn > 0:
            if not path_cand or path_bn == 0:
                take_cycle = True
            elif cyc_bn * bias >= path_bn: 
                take_cycle = True
        
        if take_cycle:
            # Execute Cycle
            for i in range(len(cyc_cand)):
                u = cyc_cand[i]
                v = cyc_cand[(i+1) % len(cyc_cand)]
                flow[(u, v)] -= cyc_bn
            Cycles.append(cyc_cand)
            Cw.append(cyc_bn)
        else:
            # Execute Path
            for i in range(len(path_cand) - 1):
                flow[(path_cand[i], path_cand[i+1])] -= path_bn
            Paths.append(path_cand)
            Pw.append(path_bn)

    return aggressive_merge(Paths, Pw, Cycles, Cw)

# ============================================================
# Main
# ============================================================

def main():
    if len(sys.argv) != 2:
        print("Usage: python3 main.py path/to/NAME.graph", file=sys.stderr)
        return

    input_path = sys.argv[1]
    out_dir = "outputs" 
    os.makedirs(out_dir, exist_ok=True)

    with open(input_path, "r") as f:
        data = f.read().strip().split()

    it = iter(data)
    try:
        V = int(next(it))
        E = int(next(it))
        edges = []
        for _ in range(E):
            u = int(next(it))
            v = int(next(it))
            f = int(next(it))
            edges.append((u, v, f))
    except StopIteration:
        return

    s, t = 1, V
    

    ITERATIONS = 2000000
    TIME_LIMIT = 180

    best_score = math.inf
    best_result = None
    start = time.time()

    for i in range(ITERATIONS):
        if time.time() - start > TIME_LIMIT:
            break

        res = decompose_flow_competitive(V, edges, s, t, seed=i + 8888)
        p, pw, c, cw = res
        score = len(p) + len(c)

        if score < best_score:
            best_score = score
            best_result = res

    print("-------------------------------------", file=sys.stderr)
    print(f"Global best count = {best_score}", file=sys.stderr)

    if best_result:
        Paths, Pw, Cycles, Cw = best_result
        os.makedirs(out_dir, exist_ok=True)
        base = os.path.basename(input_path)
        name, _ = os.path.splitext(base)
        out_path = os.path.join(out_dir, f"{name}.out")

        # 1. 建立內容緩衝區
        output_lines = []
        output_lines.append(f"{len(Paths)} {len(Cycles)}\n")
        
        for w, p in zip(Pw, Paths):
            line_str = " ".join([str(w)] + [str(x) for x in p])
            output_lines.append(line_str + "\n")
            
        for w, c in zip(Cw, Cycles):
            cycle_nodes = list(c)
            cycle_nodes.append(cycle_nodes[0]) 
            line_str = " ".join([str(w)] + [str(x) for x in cycle_nodes])
            output_lines.append(line_str + "\n")

        # 2. 強效過濾 (Sanitization)
        final_clean_lines = []
        for line in output_lines:
            s_line = line.strip()
            if not s_line: continue
            
            # Strict check: only allow lines that can be parsed as integers
            is_valid = True
            try:
                parts = [int(x) for x in s_line.split()]
                if not parts: is_valid = False
            except ValueError:
                is_valid = False
            
            if is_valid:
                final_clean_lines.append(line)

        # 3. 寫入檔案
        with open(out_path, "w") as fout:
            fout.writelines(final_clean_lines)

        print(f"Output saved to {out_path}", file=sys.stderr)

if __name__ == "__main__":
    main()