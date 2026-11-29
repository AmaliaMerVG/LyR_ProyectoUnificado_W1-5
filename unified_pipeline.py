import os
os.environ["MPLBACKEND"] = "Agg"

import sys
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def run_py(folder: str, script: str, env: dict):
    workdir = ROOT / folder
    script_path = workdir / script
    if not script_path.exists():
        print(f"[SKIP] No encontrado: {folder}/{script}")
        return
    print(f"\n>>> Ejecutando [{folder}/{script}]...")
    subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(workdir),
        env=env,
        check=True
    )

def sync_file(src_folder: str, filename: str, dst_folder: str):
    src = ROOT / src_folder / filename
    dst_dir = ROOT / dst_folder
    dst_dir.mkdir(parents=True, exist_ok=True)
    if src.exists():
        shutil.copy2(src, dst_dir / filename)
        print(f"[SYNC] '{filename}' -> {dst_folder}/")


def patch_w1_hash_alias():
    target = ROOT / "workshop1" / "workshop1_task3.py"
    if not target.exists():
        return
    txt = target.read_text(encoding="utf-8")
    if "class UniversalHash" not in txt:
        alias_code = """

# Puente de compatibilidad para Workshop 5 (S23 Hashed Shingles)
class UniversalHash:
    def __init__(self, m=1024, p=2147483647, seed=42):
        import random
        rng = random.Random(seed)
        self.m = m
        self.p = p
        self.a = rng.randint(1, p - 1)
        self.b = rng.randint(0, p - 1)

    def hash(self, clave):
        if isinstance(clave, int):
            x = clave % self.p
        else:
            x = 0
            for ch in str(clave):
                x = (x * 31 + ord(ch)) % self.p
        return ((self.a * x + self.b) % self.p) % self.m

    def __call__(self, clave):
        return self.hash(clave)
"""
        target.write_text(txt + alias_code, encoding="utf-8")
        print("[BRIDGE] Alias 'UniversalHash' -> 'FamiliaHashUniversal' listo en workshop1/")

def main():
    print("=========================================================================")
    print("=== PIPELINE UNIFICADO: AIRLINE BAGGAGE TRACKING & LOGISTICS (W1-W5)  ===")
    print("=========================================================================")

    env = os.environ.copy()
    env["MPLBACKEND"] = "Agg"
    env["PYTHONIOENCODING"] = "utf-8"

    # 1. WHORKSHOP 1
    for s in ["genaradardatis.py", "workshop1_task1.py", "workshop1_task2.py",
              "workshop1_task3.py", "workshop1_task4.py", "workshop1_task5.py", "workshop1_dashboard.py"]:
        run_py("workshop1", s, env)

    sync_file("workshop1", "baggage_dataset.json", "workshop2")
    sync_file("workshop1", "baggage_dataset.json", "workshop3")

    # 2. WHORKSHOP 2
    for s in ["generate_stream_data.py", "workshop2_task1.py", "workshop2_task2.py",
              "workshop2_task3.py", "workshop2_task4.py", "workshop2_task5.py", "workshop2_dashboard.py"]:
        run_py("workshop2", s, env)

    sync_file("workshop2", "baggage_stream_dataset.json", "workshop3")

    # 3. WHORKSHOP 3
    for s in ["generate_graph_dataset.py", "workshop3_task1.py", "workshop3_task2.py",
              "workshop3_task3.py", "workshop3_task4.py", "workshop3_task5.py", "workshop3_dashboard.py"]:
        run_py("workshop3", s, env)

    # Espejar workshop1..3 -> workshop1..3 y habilitar puente de clase para W5
    patch_w1_hash_alias()

    # 4. WORKSHOP 4
    for s in ["generate_mapreduce_data.py", "workshop4_task1.py", "workshop4_task2.py",
              "workshop4_task3.py", "workshop4_task4.py", "workshop4_task5.py"]:
        run_py("workshop4", s, env)

    # 5. WORKSHOP 5
    for s in ["generate_similarity_dataset.py", "workshop5_task1.py", "workshop5_task2.py",
              "workshop5_task3.py", "workshop5_task4.py", "workshop5_task5.py"]:
        run_py("workshop5", s, env)

    # 6. DASHBOARD UNIFICADO

    print("\n=========================================================================")
    print("=== PIPELINE COMPLETO FINALIZADO CON ÉXITO (W1 -> W5)                   ===")
    print("=========================================================================")

if __name__ == "__main__":
    main()
