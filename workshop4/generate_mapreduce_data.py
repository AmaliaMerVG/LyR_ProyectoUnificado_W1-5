import os
import json
import random
from datetime import datetime, timedelta

AIRPORTS = ["BOG", "MDE", "CTG", "CLO", "BAQ", "ATL", "JFK", "MIA", "MAD", "PTY"]
STATUSES = ["checked_in", "loaded", "transferred", "delivered", "lost"]


def generate_all_w4_fragments(n_scans: int = 104_000, n_frags: int = 8, seed: int = 42):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frag_dir = os.path.join(base_dir, "fragments")
    skew_dir = os.path.join(base_dir, "skewed_fragments")
    os.makedirs(frag_dir, exist_ok=True)
    os.makedirs(skew_dir, exist_ok=True)

    # Cargar pesos de rutas de W3 para coherencia entre unidades
    w3_path = os.path.abspath(os.path.join(base_dir, "..", "workshop3", "baggage_graph_dataset.json"))
    with open(w3_path, "r", encoding="utf-8") as f:
        w3_edges = json.load(f)

    routes = [(e["from_airport"], e["to_airport"]) for e in w3_edges]
    weights = [e["bag_count"] for e in w3_edges]
    lost_map = {(e["from_airport"], e["to_airport"]): e["lost_frac"] for e in w3_edges}

    rng = random.Random(seed)
    base_time = datetime(2026, 10, 1, 6, 0, 0)
    per_frag = n_scans // n_frags

    # 1. Fragmentos balanceados (alineados con distribución W3)
    for f_idx in range(1, n_frags + 1):
        rows = []
        for i in range(per_frag):
            seq = (f_idx - 1) * per_frag + i
            u, v = rng.choices(routes, weights=weights, k=1)[0]
            lf = lost_map[(u, v)]
            st = "lost" if rng.random() < lf else rng.choice(["checked_in", "loaded", "transferred", "delivered"])
            rows.append({
                "bag_id": f"BAG{200000 + seq}",
                "timestamp": (base_time + timedelta(seconds=seq)).isoformat(),
                "flight_no": f"AV{100 + (seq % 180)}",
                "origin_airport": u,
                "dest_airport": v,
                "weight_kg": round(rng.uniform(8.0, 31.0), 2),
                "status": st,
                "is_priority": rng.random() < 0.15,
            })
        with open(os.path.join(frag_dir, f"fragment_{f_idx:02d}.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f)

    # 2. Fragmentos sesgados (BOG >= 45% de salidas)
    skew_routes = [(u, v) for u, v in routes]
    skew_weights = [w * 8.0 if u == "BOG" else float(w) for (u, v), w in zip(routes, weights)]
    node_out, node_in = {}, {}

    for f_idx in range(1, n_frags + 1):
        rows = []
        for i in range(per_frag):
            seq = (f_idx - 1) * per_frag + i
            u, v = rng.choices(skew_routes, weights=skew_weights, k=1)[0]
            node_out[u] = node_out.get(u, 0) + 1
            node_in[v] = node_in.get(v, 0) + 1
            st = "lost" if rng.random() < 0.015 else "loaded"
            rows.append({
                "bag_id": f"SBAG{200000 + seq}",
                "timestamp": (base_time + timedelta(seconds=seq)).isoformat(),
                "flight_no": f"AV{100 + (seq % 180)}",
                "origin_airport": u,
                "dest_airport": v,
                "weight_kg": round(rng.uniform(8.0, 31.0), 2),
                "status": st,
                "is_priority": rng.random() < 0.15,
            })
        with open(os.path.join(skew_dir, f"skew_fragment_{f_idx:02d}.json"), "w", encoding="utf-8") as f:
            json.dump(rows, f)

    skew_nodes = [
        {
            "airport_id": a,
            "out_bag_count": node_out.get(a, 0),
            "in_bag_count": node_in.get(a, 0),
            "net_flow": node_in.get(a, 0) - node_out.get(a, 0),
            "avg_weight_kg": 19.5,
            "lost_frac": 0.015,
        }
        for a in sorted(set(node_out) | set(node_in))
    ]
    with open(os.path.join(skew_dir, "node_summary_dataset.json"), "w", encoding="utf-8") as f:
        json.dump(skew_nodes, f, indent=2)

    print(f"[W4] Generados {n_frags} fragmentos normales y {n_frags} sesgados ({n_scans:,} escaneos c/u).")


if __name__ == "__main__":
    generate_all_w4_fragments()
