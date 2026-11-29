from concurrent.futures import ProcessPoolExecutor
from typing import Callable, List, Tuple, Any, Dict


def run_mapreduce_job(
    inputs: List[Any],
    map_fn: Callable[[Any], List[Tuple[Any, Any]]],
    reduce_fn: Callable[[Any, List[Any]], Any],
    workers: int = 2,
    combiner_fn: Callable[[Any, List[Any]], Any] | None = None,
) -> Tuple[List[Tuple[Any, Any]], Dict[str, int]]:
    workers = max(1, workers)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        mapped_lists = list(executor.map(map_fn, inputs))

    raw_emitted = sum(len(chunk) for chunk in mapped_lists)
    shuffled_pairs: List[Tuple[Any, Any]] = []

    if combiner_fn is not None:
        for chunk in mapped_lists:
            local_grp: Dict[Any, List[Any]] = {}
            for k, v in chunk:
                local_grp.setdefault(k, []).append(v)
            for k, vals in local_grp.items():
                shuffled_pairs.append((k, combiner_fn(k, vals)))
    else:
        for chunk in mapped_lists:
            shuffled_pairs.extend(chunk)

    grouped: Dict[Any, List[Any]] = {}
    for k, v in shuffled_pairs:
        grouped.setdefault(k, []).append(v)

    results = [(k, reduce_fn(k, grouped[k])) for k in sorted(grouped.keys(), key=str)]
    stats = {
        "raw_map_emitted": raw_emitted,
        "shuffled_records": len(shuffled_pairs),
        "unique_keys": len(grouped),
    }
    return results, stats
