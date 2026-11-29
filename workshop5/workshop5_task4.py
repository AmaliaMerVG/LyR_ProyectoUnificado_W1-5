import os
import sys
import random
from generate_similarity_dataset import get_k_shingles
from workshop5_task1 import load_flights_clean

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W4_DIR = os.path.join(ROOT_DIR, "workshop4")
if W4_DIR not in sys.path:
    sys.path.insert(0, W4_DIR)

from mapreduce_runner import run_mapreduce_job

P_PRIME = 2**31 - 1
N_HASH = 100
_rng_hash = random.Random(42)
HASH_PARAMS = [(_rng_hash.randint(1, P_PRIME - 1), _rng_hash.randint(0, P_PRIME - 1)) for _ in range(N_HASH)]


def _hash_shingle(shingle):
    h_val = 0
    for tok in shingle:
        for ch in tok:
            h_val = (h_val * 31 + ord(ch)) % P_PRIME
    return h_val


def _compute_minhash(shingles, n=100):
    hashed = [_hash_shingle(sh) for sh in shingles]
    sig = []
    for a, b in HASH_PARAMS[:n]:
        min_val = P_PRIME
        for hv in hashed:
            mh = ((a * hv + b) % P_PRIME) % 100003
            if mh < min_val:
                min_val = mh
        sig.append(int(min_val if min_val < P_PRIME else 0))
    return sig


def _map_minhash_chunk(chunk_args):
    chunk, b_bands, r_rows = chunk_args
    emitted = []
    for idx, seq in chunk:
        shingles = get_k_shingles(seq, k=5)
        sig = _compute_minhash(shingles, n=100)
        for b in range(b_bands):
            emitted.append(((b, tuple(sig[b * r_rows : (b + 1) * r_rows])), idx))
    return emitted


def _reduce_band_bucket(_band_key, item_indices):
    unique_items = sorted(set(item_indices))
    pairs = []
    if len(unique_items) > 1:
        for i in range(len(unique_items)):
            for j in range(i + 1, len(unique_items)):
                pairs.append((unique_items[i], unique_items[j]))
    return pairs


def workshop5_task4():
    print("================================================================")
    print("=== W5 TASK 4: S25 MINHASH (n=100) EN RUNNER MAPREDUCE (W4)    ===")
    print("================================================================")
    flights = load_flights_clean()
    n_f = len(flights)
    b_bands, r_rows = 20, 5
    fnr_s08 = (1.0 - (0.8 ** r_rows)) ** b_bands

    rng = random.Random(42)
    sample_idx = rng.sample(range(n_f), min(120, n_f))
    shingle_map = {idx: get_k_shingles(flights[idx]["status_sequence"], k=5) for idx in sample_idx}

    true_pos, all_pairs_sample = set(), []
    for a_i in range(len(sample_idx)):
        for b_i in range(a_i + 1, len(sample_idx)):
            u_i, v_i = sample_idx[a_i], sample_idx[b_i]
            pair = (min(u_i, v_i), max(u_i, v_i))
            all_pairs_sample.append(pair)
            un = len(shingle_map[u_i] | shingle_map[v_i])
            if (len(shingle_map[u_i] & shingle_map[v_i]) / max(1, un)) >= 0.6:
                true_pos.add(pair)

    indexed_seqs = [(i, flights[i]["status_sequence"]) for i in range(n_f)]
    chunks = [(indexed_seqs[i::2], b_bands, r_rows) for i in range(2)]
    reduce_out, mr_stats = run_mapreduce_job(chunks, _map_minhash_chunk, _reduce_band_bucket, workers=2)

    candidates = set()
    for _, pair_list in reduce_out:
        candidates.update(pair_list)

    sample_set = set(all_pairs_sample)
    pred_pos_sample = candidates & sample_set
    tp = len(pred_pos_sample & true_pos)
    fp = len(pred_pos_sample - true_pos)
    fn = len(true_pos - pred_pos_sample)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    total_pairs_n = n_f * (n_f - 1) // 2
    cand_ratio = len(candidates) / max(1, total_pairs_n)
    extrap_cands_500k = int(round(cand_ratio * 500_000))
    saved_pct = (1.0 - cand_ratio) * 100.0

    print(f"[INFO] Diseño (b={b_bands}, r={r_rows}, n=100) | FNR teórico en s=0.8: {fnr_s08*100:.4f}% (<= 1%)")
    print(f"[INFO] Runner Unit 4 -> Tuplas shuffled: {mr_stats['shuffled_records']:,} | Workers: 2")
    print(f"[INFO] Candidatos: {len(candidates):,} / {total_pairs_n:,} (Extrapolado a 500k: ~{extrap_cands_500k:,})")
    print(f"[INFO] Validación (s >= 0.6) -> Precisión: {precision*100:.2f}% | Recall: {recall*100:.2f}%")
    print("================================================================")
    return float(recall), float(saved_pct)


if __name__ == "__main__":
    workshop5_task4()
