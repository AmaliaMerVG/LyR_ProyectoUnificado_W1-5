import os
import glob
import json
import pandas as pd
from mapreduce_runner import run_mapreduce_job
from workshop4_task1 import _map_job1_fragment, _combine_job1, _reduce_job1

RECORD_BYTES = 48


def measure_shuffle_scales():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frag_files = sorted(glob.glob(os.path.join(base_dir, "fragments", "fragment_*.json")))

    rows = []
    for scale in [1, 2, 4]:
        scaled_inputs = frag_files * scale
        _, stats_no = run_mapreduce_job(scaled_inputs, _map_job1_fragment, _reduce_job1, workers=2, combiner_fn=None)
        _, stats_cb = run_mapreduce_job(scaled_inputs, _map_job1_fragment, _reduce_job1, workers=2, combiner_fn=_combine_job1)

        kb_no = (stats_no["shuffled_records"] * RECORD_BYTES) / 1024.0
        kb_cb = (stats_cb["shuffled_records"] * RECORD_BYTES) / 1024.0
        rows.append({
            "Scale": f"{scale}x",
            "Scans": stats_no["raw_map_emitted"],
            "No_Combiner_Records": stats_no["shuffled_records"],
            "With_Combiner_Records": stats_cb["shuffled_records"],
            "No_Combiner_KB": round(kb_no, 2),
            "With_Combiner_KB": round(kb_cb, 2),
            "Reduction_Pct": round((1.0 - kb_cb / kb_no) * 100.0, 2),
        })

    df = pd.DataFrame(rows)
    ratio_2x = df.loc[1, "No_Combiner_KB"] / df.loc[0, "No_Combiner_KB"]
    ratio_4x = df.loc[2, "No_Combiner_KB"] / df.loc[0, "No_Combiner_KB"]
    extrap_10x_no = df.loc[0, "No_Combiner_KB"] * 10
    extrap_10x_cb = df.loc[0, "With_Combiner_KB"] * 10

    with open(os.path.join(base_dir, "baggage_graph_dataset.json"), "r", encoding="utf-8") as f:
        edges = json.load(f)
    with open(os.path.join(base_dir, "node_summary_dataset.json"), "r", encoding="utf-8") as f:
        nodes = json.load(f)

    join_cost = len(edges) + len(nodes)
    return df, ratio_2x, ratio_4x, extrap_10x_no, extrap_10x_cb, len(edges), len(nodes), join_cost


def workshop4_task3():
    print("================================================================")
    print("=== W4 TASK 3: SHUFFLE COST, COMBINER & LINEAR SCALING (10x)   ===")
    print("================================================================")
    df, r2, r4, ex_no, ex_cb, r_len, s_len, join_cost = measure_shuffle_scales()
    print(df.to_string(index=False))
    print(f"\n[Linealidad] Crecimiento observado: 2x/1x = {r2:.2f}x | 4x/1x = {r4:.2f}x")
    print(f"[Extrapolación 10x] Sin Combiner: {ex_no:,.2f} KB | Con Combiner: {ex_cb:,.2f} KB")
    print(f"[S11 Join Cost] |R| + |S| = {r_len} + {s_len} = {join_cost} tuplas")
    print("================================================================")


if __name__ == "__main__":
    workshop4_task3()
