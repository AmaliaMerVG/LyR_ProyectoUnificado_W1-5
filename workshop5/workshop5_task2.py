import math
import random
import numpy as np
from workshop5_task1 import load_flights_clean


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na < 1e-12 or nb < 1e-12:
        return 0.0
    return float(np.clip(np.dot(a, b) / (na * nb), -1.0, 1.0))


def _hyperplane_sig(vec: np.ndarray, planes: np.ndarray) -> np.ndarray:
    return ((planes @ vec) >= 0).astype(int)


def workshop5_task2():
    print("================================================================")
    print("=== W5 TASK 2: COSINE LSH WITH RANDOM HYPERPLANES              ===")
    print("================================================================")
    flights = load_flights_clean()
    vecs = np.array([f["occupancy_vector"] for f in flights], dtype=float)
    n_items, dim = vecs.shape
    rng = np.random.default_rng(42)
    py_rng = random.Random(42)
    pairs_1k = [py_rng.sample(range(n_items), 2) for _ in range(1000)]

    for n_bits in [16, 32, 64, 128]:
        planes = rng.standard_normal((n_bits, dim))
        sigs = np.array([_hyperplane_sig(v, planes) for v in vecs])
        agree_list, theo_list, err_deg = [], [], []
        for i, j in pairs_1k:
            c_true = _cosine_sim(vecs[i], vecs[j])
            theta_deg = math.degrees(math.acos(c_true))
            agree = float(np.mean(sigs[i] == sigs[j]))
            theo = 1.0 - (theta_deg / 180.0)
            est_cos = math.cos(math.pi * (1.0 - agree))
            theta_est = math.degrees(math.acos(float(np.clip(est_cos, -1.0, 1.0))))
            agree_list.append(agree)
            theo_list.append(theo)
            err_deg.append(abs(theta_est - theta_deg))
        print(f"  * n={n_bits:3d} | Bits iguales: {np.mean(agree_list):.4f} vs Teórico (1-θ/180): {np.mean(theo_list):.4f} | Error: {np.mean(err_deg):5.2f}°")

    n_bits, n_bands = 64, 16
    rows_per_band = n_bits // n_bands
    planes = rng.standard_normal((n_bits, dim))
    sigs = np.array([_hyperplane_sig(v, planes) for v in vecs])

    buckets = [{} for _ in range(n_bands)]
    for idx, s in enumerate(sigs):
        for b in range(n_bands):
            buckets[b].setdefault(tuple(s[b * rows_per_band : (b + 1) * rows_per_band].tolist()), []).append(idx)

    queries = py_rng.sample(range(n_items), 50)
    recalls, total_comp = [], 0
    brute_comp = 50 * (n_items - 1)
    for q in queries:
        sims = sorted([(j, _cosine_sim(vecs[q], vecs[j])) for j in range(n_items) if j != q], key=lambda x: x[1], reverse=True)
        top5_true = {j for j, _ in sims[:5]}
        cands = {c for b in range(n_bands) for c in buckets[b].get(tuple(sigs[q][b * rows_per_band : (b + 1) * rows_per_band].tolist()), []) if c != q}
        total_comp += len(cands)
        top5_lsh = {c for c, _ in sorted([(c, _cosine_sim(vecs[q], vecs[c])) for c in cands], key=lambda x: x[1], reverse=True)[:5]}
        recalls.append(len(top5_true & top5_lsh) / 5.0)

    saved_pct = (1.0 - total_comp / brute_comp) * 100.0
    print(f"\n[Parte B] Banding (b={n_bands}, r={rows_per_band}) -> Recall@5: {np.mean(recalls)*100:.2f}% | Ahorro: {saved_pct:.2f}%")
    print("================================================================")
    return float(np.mean(recalls)), float(saved_pct)


if __name__ == "__main__":
    workshop5_task2()
