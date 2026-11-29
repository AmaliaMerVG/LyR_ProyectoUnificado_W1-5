import os
import json
import random
from collections import Counter
import numpy as np

STATUS_TOKENS = ["checked_in", "loaded", "transferred", "delivered", "lost"]
NON_LOST_TOKENS = ["checked_in", "loaded", "transferred", "delivered"]

TEMPLATES = [
    ["checked_in", "loaded", "delivered"],
    ["checked_in", "transferred", "transferred", "loaded", "delivered"],
    ["checked_in", "loaded", "transferred", "delivered"],
    ["checked_in", "transferred", "loaded", "transferred", "delivered"],
    ["checked_in", "loaded", "delivered", "delivered"],
]


def get_k_shingles(tokens: list[str], k: int = 5) -> set[tuple[str, ...]]:
    if len(tokens) < k:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def lcs_similarity(seq_a: list[str], seq_b: list[str]) -> float:
    a, b = seq_a[:90], seq_b[:90]
    m, n = len(a), len(b)
    if m == 0 or n == 0:
        return 0.0
    dp = [0] * (n + 1)
    for i in range(1, m + 1):
        prev = 0
        for j in range(1, n + 1):
            temp = dp[j]
            if a[i - 1] == b[j - 1]:
                dp[j] = prev + 1
            else:
                if dp[j - 1] > dp[j]:
                    dp[j] = dp[j - 1]
            prev = temp
    return (2.0 * dp[n]) / (m + n)


def generate_flight_similarity_dataset(n_flights: int = 1000, seed: int = 42):
    rng = random.Random(seed)
    p_prime = 2**31 - 1
    hash_params = [(rng.randint(1, p_prime - 1), rng.randint(0, p_prime - 1)) for _ in range(100)]

    def shingle_id(sh):
        v = 0
        for tok in sh:
            for ch in tok:
                v = (v * 31 + ord(ch)) % p_prime
        return v

    raw_flights = []
    raw_vecs = []
    shingle_sets = []

    for idx in range(n_flights):
        cluster_id = idx % len(TEMPLATES)
        tmpl = TEMPLATES[cluster_id]
        n_bags = rng.randint(28, 45)
        seq = []
        lost_rate = 0.005 + 0.008 * cluster_id + rng.uniform(0.0, 0.006)

        for _ in range(n_bags):
            for tok in tmpl:
                if rng.random() < 0.12:
                    seq.append(rng.choice(NON_LOST_TOKENS))
                else:
                    seq.append(tok)
            if rng.random() < lost_rate:
                seq.append("lost")

        counts = Counter(seq)
        total_toks = len(seq)
        lost_frac = round(counts["lost"] / total_toks, 4)
        avg_w = round(17.5 + 0.9 * cluster_id + rng.uniform(-1.2, 1.2), 2)
        prio_f = round(0.10 + 0.03 * cluster_id + rng.uniform(-0.02, 0.02), 4)

        shares = [counts[s] / total_toks for s in NON_LOST_TOKENS]
        raw_vec = shares + [avg_w, prio_f]
        raw_vecs.append(raw_vec)

        sh_set = get_k_shingles(seq, k=5)
        shingle_sets.append(sh_set)
        h_vals = [shingle_id(sh) for sh in sh_set]
        sig = [min(((a * hv + b) % p_prime) % 100003 for hv in h_vals) if h_vals else 0 for a, b in hash_params]

        raw_flights.append({
            "flight_no": f"AV{100 + idx}",
            "cluster_id": cluster_id,
            "seq_length": total_toks,
            "avg_weight_kg": avg_w,
            "priority_frac": prio_f,
            "lost_frac": lost_frac,
            "shingle_count": len(sh_set),
            "minhash_signature": sig,
            "status_sequence": seq,
        })

    mat = np.array(raw_vecs, dtype=float)
    means = mat.mean(axis=0)
    stds = np.where(mat.std(axis=0) < 1e-9, 1.0, mat.std(axis=0))
    z_mat = (mat - means) / stds

    for i in range(n_flights):
        raw_flights[i]["occupancy_vector"] = [round(float(x), 4) for x in z_mat[i]]

    # Precalcular top-5 vecinos por Jaccard usando LSH bands (b=20, r=5)
    buckets = [{} for _ in range(20)]
    for i, fl in enumerate(raw_flights):
        sig = fl["minhash_signature"]
        for b in range(20):
            buckets[b].setdefault(tuple(sig[b * 5 : (b + 1) * 5]), []).append(i)

    for i in range(n_flights):
        sig = raw_flights[i]["minhash_signature"]
        cands = {c for b in range(20) for c in buckets[b].get(tuple(sig[b * 5 : (b + 1) * 5]), []) if c != i}
        scored = []
        for c in cands:
            u = len(shingle_sets[i] | shingle_sets[c])
            jacc = (len(shingle_sets[i] & shingle_sets[c]) / u) if u else 0.0
            scored.append((jacc, raw_flights[c]["flight_no"]))
        scored.sort(reverse=True)
        raw_flights[i]["neighbors"] = [{"flight_no": fn, "jaccard": round(sc, 4)} for sc, fn in scored[:5]]

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flight_similarity_dataset.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(raw_flights, f)
    print(f"[W5] Dataset generado: {n_flights} vuelos en {out_path}")
    return raw_flights


if __name__ == "__main__":
    generate_flight_similarity_dataset()
