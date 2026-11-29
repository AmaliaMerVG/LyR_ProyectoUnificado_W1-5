import os
import json
import pandas as pd
import numpy as np


def compute_s11_natural_join(edges: list[dict], nodes: list[dict]) -> pd.DataFrame:
    map_r = {}
    for r in edges:
        map_r.setdefault(r["from_airport"], []).append(("R", r["to_airport"], int(r["bag_count"])))
    map_s = {}
    for s in nodes:
        map_s.setdefault(s["airport_id"], []).append(("S", int(s["out_bag_count"])))

    rows = []
    for key in sorted(set(map_r.keys()) | set(map_s.keys())):
        if key not in map_r or key not in map_s:
            continue
        out_cnt = map_s[key][0][1]
        for _, to_apt, cnt in map_r[key]:
            prob = (cnt / out_cnt) if out_cnt > 0 else 0.0
            rows.append({
                "from_airport": key,
                "to_airport": to_apt,
                "bag_count": cnt,
                "out_bag_count": out_cnt,
                "p_ij": round(prob, 6),
            })
    return pd.DataFrame(rows)


def workshop4_task2():
    print("================================================================")
    print("=== W4 TASK 2: S11 NATURAL JOIN & TRANSITION PROBABILITIES     ===")
    print("================================================================")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "baggage_graph_dataset.json"), "r", encoding="utf-8") as f:
        edges = json.load(f)
    with open(os.path.join(base_dir, "node_summary_dataset.json"), "r", encoding="utf-8") as f:
        nodes = json.load(f)

    df_join = compute_s11_natural_join(edges, nodes)
    airports = sorted(set(df_join["from_airport"]) | set(df_join["to_airport"]))
    M_join = pd.DataFrame(0.0, index=airports, columns=airports)
    for _, row in df_join.iterrows():
        M_join.loc[row["from_airport"], row["to_airport"]] = row["p_ij"]

    w3_path = os.path.abspath(os.path.join(base_dir, "..", "workshop3", "baggage_graph_dataset.json"))
    with open(w3_path, "r", encoding="utf-8") as f:
        edges_w3 = json.load(f)

    M_w3 = pd.DataFrame(0.0, index=airports, columns=airports)
    for e in edges_w3:
        if e["from_airport"] in airports and e["to_airport"] in airports:
            M_w3.loc[e["from_airport"], e["to_airport"]] += e["bag_count"]
    M_w3 = M_w3.div(M_w3.sum(axis=1).replace(0, 1.0), axis=0)

    row_diffs = np.max(np.abs(M_join.values - M_w3.values), axis=1)
    print(f"[INFO] Tuplas Natural Join: {len(df_join)} | Filas suman 1.0: {np.allclose(M_join.sum(axis=1).values, 1.0, atol=1e-4)}")
    print("[Validación fila por fila M_Join(W4) vs M_Exacta(W3)]:")
    for apt, diff in zip(airports, row_diffs):
        print(f"  * Fila {apt}: max_diff = {diff:.6f}")
    print("\n[Muestra p(i, j)]:")
    print(df_join.head(8).to_string(index=False))
    print("================================================================")


if __name__ == "__main__":
    workshop4_task2()
