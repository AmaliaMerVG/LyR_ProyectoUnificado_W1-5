import os
import sys
import random
import numpy as np
from generate_similarity_dataset import get_k_shingles
from workshop5_task1 import load_flights_clean

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
W1_DIR = os.path.join(ROOT_DIR, "workshop1")
if W1_DIR not in sys.path:
    sys.path.insert(0, W1_DIR)

from workshop1_task3 import UniversalHash


def workshop5_task3():
    print("================================================================")
    print("=== W5 TASK 3: S23 HASHED SHINGLES (UNIT 1 UNIVERSAL HASH)     ===")
    print("================================================================")
    flights = load_flights_clean()
    rng = random.Random(42)
    pairs = [rng.sample(range(len(flights)), 2) for _ in range(1000)]
    shingle_sets = [get_k_shingles(f["status_sequence"], k=5) for f in flights]
    exact_arr = np.array([
        (len(shingle_sets[i] & shingle_sets[j]) / len(shingle_sets[i] | shingle_sets[j]))
        if (shingle_sets[i] | shingle_sets[j]) else 0.0
        for i, j in pairs
    ])

    for exp in [8, 10, 12]:
        B = 2 ** exp
        uh = UniversalHash(m=B, seed=42)
        hashed_sets = [{uh.hash("|".join(sh)) for sh in s_set} for s_set in shingle_sets]
        char_matrix = np.zeros((B, len(flights)), dtype=int)
        for col_idx, h_set in enumerate(hashed_sets):
            for b_idx in h_set:
                char_matrix[b_idx, col_idx] = 1

        est_arr = np.array([
            (len(hashed_sets[i] & hashed_sets[j]) / len(hashed_sets[i] | hashed_sets[j]))
            if (hashed_sets[i] | hashed_sets[j]) else 0.0
            for i, j in pairs
        ])
        mae = float(np.mean(np.abs(est_arr - exact_arr)))
        print(f"  * B = 2^{exp:2d} ({B:4d} cubetas) | Matriz ({B}x{len(flights)}) | Error colisión MAE: {mae:.4f}")
    print("================================================================")


if __name__ == "__main__":
    workshop5_task3()
