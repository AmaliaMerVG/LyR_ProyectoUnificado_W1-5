import os
import glob
import json
import time
import hashlib
from concurrent.futures import ProcessPoolExecutor
import pandas as pd


def _stable_hash(s):
    return int(hashlib.md5(str(s).encode("utf-8")).hexdigest(), 16)


def _worker_process_fragments(args):
    frag_files, salt_buckets = args
    counts = {}
    for path in frag_files:
        with open(path, "r", encoding="utf-8") as f:
            rows = json.load(f)
        for r in rows:
            u, v = r["origin_airport"], r["dest_airport"]
            if salt_buckets > 1 and (u == "BOG" or v == "BOG"):
                salt = _stable_hash(r["bag_id"]) % salt_buckets
                key = (u, v, salt)
            else:
                key = (u, v, 0)
            counts[key] = counts.get(key, 0) + 1
    return counts


def benchmark_skew_and_salting(frag_dir: str, pattern: str, workers_list=(1, 2, 4, 8), salt_buckets: int = 1):
    frag_files = sorted(glob.glob(os.path.join(frag_dir, pattern)))
    t0 = time.perf_counter()
    global_counts = _worker_process_fragments((frag_files, salt_buckets))
    t1 = time.perf_counter() - t0

    rows = []
    for p in workers_list:
        chunks = [frag_files[i::p] for i in range(p) if frag_files[i::p]]
        t_start = time.perf_counter()
        with ProcessPoolExecutor(max_workers=len(chunks)) as ex:
            _ = list(ex.map(_worker_process_fragments, [(c, salt_buckets) for c in chunks]))
        elapsed = t1 if p == 1 else (time.perf_counter() - t_start)

        speedup = t1 / elapsed if elapsed > 0 else 1.0
        efficiency = speedup / p

        worker_loads = [0] * p
        for key, cnt in global_counts.items():
            worker_loads[_stable_hash(key) % p] += cnt

        load_balance = (max(worker_loads) / (sum(worker_loads) / len(worker_loads))) if worker_loads else 1.0
        rows.append({
            "Workers_P": p,
            "Salt_Buckets": salt_buckets,
            "Time_Sec": round(elapsed, 4),
            "Speedup_S_P": round(speedup, 2),
            "Efficiency_E_P": round(efficiency, 2),
            "Load_Balance_Factor": round(load_balance, 2),
        })
    return pd.DataFrame(rows)


def workshop4_task5():
    print("================================================================")
    print("=== W4 TASK 5: S14 SKEWED HOT KEY & SALTING (P=1,2,4,8)        ===")
    print("================================================================")
    base_dir = os.path.dirname(os.path.abspath(__file__))
    skew_dir = os.path.join(base_dir, "skewed_fragments")
    with open(os.path.join(skew_dir, "node_summary_dataset.json"), "r", encoding="utf-8") as f:
        nodes = json.load(f)

    total_out = sum(n["out_bag_count"] for n in nodes)
    bog = next((n for n in nodes if n["airport_id"] == "BOG"), None)
    bog_share = (bog["out_bag_count"] / total_out * 100) if bog and total_out else 0.0
    print(f"[INFO] Participación del hub sesgado (BOG): {bog_share:.2f}% de salidas (>= 40% requerido)")

    df_skew = benchmark_skew_and_salting(skew_dir, "skew_fragment_*.json", workers_list=(1, 2, 4, 8), salt_buckets=1)
    df_salt = benchmark_skew_and_salting(skew_dir, "skew_fragment_*.json", workers_list=(1, 2, 4, 8), salt_buckets=8)

    print("\n[Parte A] Sin mitigación (Salt=1):")
    print(df_skew.to_string(index=False))
    print("\n[Parte B] Con mitigación por Salting (Salt=8 en hub BOG):")
    print(df_salt.to_string(index=False))
    print("================================================================")


if __name__ == "__main__":
    workshop4_task5()
