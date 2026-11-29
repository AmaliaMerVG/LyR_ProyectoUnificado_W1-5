import os
import glob
import json
import time
import numpy as np
import pandas as pd
from mapreduce_runner import run_mapreduce_job


def _map_job1_fragment(frag_path: str):
    emitted = []
    with open(frag_path, "r", encoding="utf-8") as f:
        rows = json.load(f)
    for r in rows:
        key = (r["origin_airport"], r["dest_airport"])
        is_lost = 1 if r["status"] == "lost" else 0
        emitted.append((key, (1, float(r["weight_kg"]), is_lost)))
    return emitted


def _combine_job1(_key, vals):
    return (sum(v[0] for v in vals), sum(v[1] for v in vals), sum(v[2] for v in vals))


def _reduce_job1(_key, vals):
    return _combine_job1(_key, vals)


def _map_job2_edge(edge_row: dict):
    u, v = edge_row["from_airport"], edge_row["to_airport"]
    cnt = int(edge_row["bag_count"])
    w_sum = edge_row["avg_weight_kg"] * cnt
    l_sum = edge_row["lost_frac"] * cnt
    return [(u, (cnt, 0, w_sum, l_sum)), (v, (0, cnt, 0.0, 0.0))]


def _reduce_job2(_key, vals):
    return (
        sum(v[0] for v in vals),
        sum(v[1] for v in vals),
        sum(v[2] for v in vals),
        sum(v[3] for v in vals),
    )


def run_mapreduce_pipeline(frag_dir: str = "fragments", workers: int = 2, pattern: str = "fragment_*.json", use_combiner: bool = True):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_frag_dir = os.path.join(base_dir, frag_dir) if not os.path.isabs(frag_dir) else frag_dir
    frag_files = sorted(glob.glob(os.path.join(full_frag_dir, pattern)))
    if not frag_files:
        raise FileNotFoundError(f"No se encontraron fragmentos en '{full_frag_dir}' con patrón '{pattern}'.")

    t0 = time.perf_counter()
    job1_res, stats1 = run_mapreduce_job(
        frag_files, _map_job1_fragment, _reduce_job1, workers=workers, combiner_fn=_combine_job1 if use_combiner else None
    )

    edges = []
    for idx, ((u, v), (cnt, w_sum, l_sum)) in enumerate(job1_res, start=1):
        edges.append({
            "edge_id": f"e{idx:03d}",
            "from_airport": u,
            "to_airport": v,
            "bag_count": cnt,
            "avg_weight_kg": round(w_sum / cnt, 2),
            "lost_frac": round(l_sum / cnt, 4),
        })

    job2_res, stats2 = run_mapreduce_job(edges, _map_job2_edge, _reduce_job2, workers=workers)
    nodes = []
    for airport, (out_c, in_c, w_sum, l_sum) in job2_res:
        nodes.append({
            "airport_id": airport,
            "out_bag_count": out_c,
            "in_bag_count": in_c,
            "net_flow": in_c - out_c,
            "avg_weight_kg": round(w_sum / out_c, 2) if out_c else 0.0,
            "lost_frac": round(l_sum / out_c, 4) if out_c else 0.0,
        })

    elapsed_ms = (time.perf_counter() - t0) * 1000
    return edges, nodes, len(frag_files), stats1, stats2, elapsed_ms


def validate_against_unit3(edges_w4: list[dict]) -> dict:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    w3_path = os.path.abspath(os.path.join(base_dir, "..", "workshop3", "baggage_graph_dataset.json"))
    if not os.path.exists(w3_path):
        return {"found": False}
    with open(w3_path, "r", encoding="utf-8") as f:
        edges_w3 = json.load(f)

    apts_w4 = sorted({e["from_airport"] for e in edges_w4} | {e["to_airport"] for e in edges_w4})
    apts_w3 = sorted({e["from_airport"] for e in edges_w3} | {e["to_airport"] for e in edges_w3})
    common = sorted(set(apts_w4) & set(apts_w3))

    def build_M(edge_list, apts):
        M = pd.DataFrame(0.0, index=apts, columns=apts)
        for e in edge_list:
            if e["from_airport"] in apts and e["to_airport"] in apts:
                M.loc[e["from_airport"], e["to_airport"]] += e["bag_count"]
        return M.div(M.sum(axis=1).replace(0, 1.0), axis=0)

    M4 = build_M(edges_w4, common)
    M3 = build_M(edges_w3, common)
    return {
        "found": True,
        "airports_match": apts_w4 == apts_w3,
        "common_airports": len(common),
        "mae_transition_M": float(np.mean(np.abs(M4.values - M3.values))),
    }


def workshop4_task1():
    print("================================================================")
    print("=== W4 TASK 1: MAPREDUCE PIPELINE (100,000+ SCANS, >=8 FRAGS) ===")
    print("================================================================")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    edges, nodes, n_frags, stats1, _, elapsed_ms = run_mapreduce_pipeline(workers=2)

    with open(os.path.join(base_dir, "baggage_graph_dataset.json"), "w", encoding="utf-8") as f:
        json.dump(edges, f, indent=2)
    with open(os.path.join(base_dir, "node_summary_dataset.json"), "w", encoding="utf-8") as f:
        json.dump(nodes, f, indent=2)

    val_u3 = validate_against_unit3(edges)
    print(f"[INFO] Fragmentos procesados:       {n_frags} (>=8) | Workers: 2 (>=2)")
    print(f"[INFO] Escaneos procesados (Job 1): {stats1['raw_map_emitted']:,}")
    print(f"[INFO] Tiempo total pipeline:       {elapsed_ms:.2f} ms")
    if val_u3["found"]:
        print(f"[VALIDACIÓN UNIT 3] Nodos idénticos: {val_u3['airports_match']} ({val_u3['common_airports']}) | MAE vs M(W3): {val_u3['mae_transition_M']:.5f}")
    print("\n[Job 1] Muestra de Aristas:")
    print(pd.DataFrame(edges).head(5).to_string(index=False))
    print("\n[Job 2] Resumen de Nodos:")
    print(pd.DataFrame(nodes).to_string(index=False))
    print("================================================================")


if __name__ == "__main__":
    workshop4_task1()
