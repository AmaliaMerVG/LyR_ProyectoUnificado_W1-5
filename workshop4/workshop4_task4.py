import os
import json
import hashlib
import pandas as pd


def _partition_key(key_str: str, num_reducers: int) -> int:
    return int(hashlib.md5(key_str.encode("utf-8")).hexdigest(), 16) % num_reducers


def analyze_jobs_rq_and_reducers(edges: list[dict], nodes: list[dict], r_values=(1, 2, 4, 8)):
    hot_edge = max(edges, key=lambda e: e["bag_count"])
    q_job1 = int(hot_edge["bag_count"])
    r_job1 = 1

    deg_counts = {}
    out_deg = {}
    for e in edges:
        deg_counts[e["from_airport"]] = deg_counts.get(e["from_airport"], 0) + 1
        deg_counts[e["to_airport"]] = deg_counts.get(e["to_airport"], 0) + 1
        out_deg[e["from_airport"]] = out_deg.get(e["from_airport"], 0) + 1

    q_job2 = max(deg_counts.values()) if deg_counts else 0
    r_job2 = 1
    q_join = max(out_deg.values()) + 1 if out_deg else 0
    r_join = 1

    jobs_summary = pd.DataFrame([
        {"Job": "Job 1 (Edge Agg)", "Replication_r": r_job1, "Max_Reducer_Input_q": q_job1, "Hot_Key": f"{hot_edge['from_airport']}->{hot_edge['to_airport']}"},
        {"Job": "Job 2 (Node Summary)", "Replication_r": r_job2, "Max_Reducer_Input_q": q_job2, "Hot_Key": max(deg_counts, key=deg_counts.get)},
        {"Job": "Job 3 (S11 Natural Join)", "Replication_r": r_join, "Max_Reducer_Input_q": q_join, "Hot_Key": max(out_deg, key=out_deg.get)},
    ])

    rows = []
    for r_tasks in r_values:
        loads = [0] * r_tasks
        for e in edges:
            k = f"{e['from_airport']}->{e['to_airport']}"
            loads[_partition_key(k, r_tasks)] += int(e["bag_count"])
        max_load = max(loads)
        avg_load = sum(loads) / r_tasks
        rows.append({
            "R_Reducers": r_tasks,
            "Max_Reducer_Load": max_load,
            "Avg_Reducer_Load": round(avg_load, 1),
            "Skew_Ratio_Max_Avg": round(max_load / avg_load, 2) if avg_load else 0.0,
        })
    return jobs_summary, pd.DataFrame(rows)


def workshop4_task4():
    print("================================================================")
    print("=== W4 TASK 4: REPLICATION RATE (r), MAX INPUT (q) & R=1..8    ===")
    print("================================================================")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(base_dir, "baggage_graph_dataset.json"), "r", encoding="utf-8") as f:
        edges = json.load(f)
    with open(os.path.join(base_dir, "node_summary_dataset.json"), "r", encoding="utf-8") as f:
        nodes = json.load(f)

    df_jobs, df_r = analyze_jobs_rq_and_reducers(edges, nodes, r_values=(1, 2, 4, 8))
    print("[Parte A] Parámetros r y q por Job:")
    print(df_jobs.to_string(index=False))
    print("\n[Parte B] Carga máxima en Job 1 al variar R = 1, 2, 4, 8:")
    print(df_r.to_string(index=False))
    print("================================================================")


if __name__ == "__main__":
    workshop4_task4()
