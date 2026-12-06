
import math
import random
import csv
import matplotlib.pyplot as plt


# ---------------------------------------------------------
# 1. Deterministic 64-bit hash function
# ---------------------------------------------------------

MASK64 = (1 << 64) - 1


def hash64(key, seed):
    """SplitMix64-style deterministic hash."""
    x = (key + seed) & MASK64
    x = (x + 0x9E3779B97F4A7C15) & MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    x = x ^ (x >> 31)
    return x & MASK64


# ---------------------------------------------------------
# 2. Balls-into-bins simulator
# ---------------------------------------------------------

def simulate_balls_into_bins(
    n,
    m,
    d,
    strategy,
    rng
):
    """
    strategy:
        'random'       -> choose one of d candidates randomly
        'least_loaded' -> choose the candidate with the
                          smallest current load
    """

    bins = [0] * m

    for _ in range(n):

        candidates = [
            rng.randrange(m)
            for _ in range(d)
        ]

        if strategy == "random":
            selected = rng.choice(candidates)

        elif strategy == "least_loaded":
            minimum_load = min(bins[i] for i in candidates)

            least_loaded_candidates = [
                i for i in candidates
                if bins[i] == minimum_load
            ]

            selected = rng.choice(least_loaded_candidates)

        else:
            raise ValueError("Unknown strategy")

        bins[selected] += 1

    return {
        "maximum_load": max(bins),
        "mean_load": sum(bins) / m,
        "empty_bins": bins.count(0)
    }


def run_balls_experiment():

    sizes = [1_000, 10_000, 100_000]
    choices = [1, 2, 3, 4]
    trials = 10

    results = []

    for n in sizes:
        m = n

        for d in choices:

            for strategy in ["random", "least_loaded"]:

                maximum_loads = []
                empty_bin_counts = []

                for trial in range(trials):

                    rng = random.Random(
                        1000 + n + d * 100 + trial
                    )

                    metrics = simulate_balls_into_bins(
                        n=n,
                        m=m,
                        d=d,
                        strategy=strategy,
                        rng=rng
                    )

                    maximum_loads.append(
                        metrics["maximum_load"]
                    )

                    empty_bin_counts.append(
                        metrics["empty_bins"]
                    )

                result = {
                    "n": n,
                    "m": m,
                    "d": d,
                    "strategy": strategy,
                    "mean_maximum_load": (
                        sum(maximum_loads) / trials
                    ),
                    "maximum_observed_load": max(maximum_loads),
                    "mean_empty_bins": (
                        sum(empty_bin_counts) / trials
                    )
                }

                results.append(result)
                print(result)

    with open(
        "act2_balls_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # Plot maximum load against number of bins
    for strategy in ["random", "least_loaded"]:

        plt.figure(figsize=(9, 5))

        for d in choices:

            selected = [
                r for r in results
                if r["strategy"] == strategy
                and r["d"] == d
            ]

            plt.plot(
                [r["n"] for r in selected],
                [r["mean_maximum_load"] for r in selected],
                marker="o",
                label=f"d={d}"
            )

        plt.xscale("log")
        plt.xlabel("Number of bins (m)")
        plt.ylabel("Average maximum load")
        plt.title(
            f"Balls into Bins: Maximum Load ({strategy})"
        )
        plt.legend()
        plt.grid(True)
        plt.savefig(
            f"act2_balls_{strategy}.png",
            dpi=150
        )
        plt.show()

    return results


# ---------------------------------------------------------
# 3. Two-choice chained hash table
# ---------------------------------------------------------

def get_candidates(key, m, mode):

    h1 = hash64(key, seed=101) % m

    if mode == "single":
        return [h1]

    if mode == "correlated":
        # F3a: h2 is exactly equal to h1
        h2 = h1
        return [h1, h2]

    # Independent second hash function
    h2 = hash64(key, seed=202) % m

    return [h1, h2]


def build_chained_table(keys, m, mode, rng):

    table = [[] for _ in range(m)]

    insertion_bucket_accesses = 0

    for key in keys:

        candidates = get_candidates(key, m, mode)

        if mode == "single":
            selected = candidates[0]
            insertion_bucket_accesses += 1

        elif mode == "two_random":
            # F3b: two candidates, but select randomly
            insertion_bucket_accesses += len(set(candidates))
            selected = rng.choice(candidates)

        elif mode in ["two_choice", "correlated"]:

            # Inspect the candidate bucket lengths
            unique_candidates = list(dict.fromkeys(candidates))
            insertion_bucket_accesses += len(unique_candidates)

            minimum_length = min(
                len(table[i])
                for i in unique_candidates
            )

            least_loaded = [
                i for i in unique_candidates
                if len(table[i]) == minimum_length
            ]

            selected = rng.choice(least_loaded)

        else:
            raise ValueError("Unknown mode")

        table[selected].append(key)

    return table, insertion_bucket_accesses


# ---------------------------------------------------------
# 4. Measure unsuccessful lookup costs
# ---------------------------------------------------------

def chained_lookup_metrics(table, queries, mode):

    m = len(table)

    total_node_probes = 0
    maximum_node_probes = 0
    total_bucket_accesses = 0

    for key in queries:

        candidates = get_candidates(key, m, mode)

        # A bucket must not be inspected twice when
        # both hash functions return the same index.
        unique_candidates = list(dict.fromkeys(candidates))

        query_node_probes = 0

        for index in unique_candidates:

            total_bucket_accesses += 1

            # These are unsuccessful queries, so every
            # key in each candidate chain is inspected.
            query_node_probes += len(table[index])

        total_node_probes += query_node_probes

        maximum_node_probes = max(
            maximum_node_probes,
            query_node_probes
        )

    query_count = len(queries)

    return {
        "mean_node_probes": total_node_probes / query_count,
        "maximum_node_probes": maximum_node_probes,
        "mean_bucket_accesses": (
            total_bucket_accesses / query_count
        ),
        "maximum_chain_length": max(
            len(chain) for chain in table
        )
    }


# ---------------------------------------------------------
# 5. Run F3a, F3b and normal P2C
# ---------------------------------------------------------

def run_two_choice_experiment():

    n = 100_000
    alpha = 1.0
    m = math.ceil(n / alpha)

    keys = list(range(n))
    queries = list(range(n, 2 * n))

    modes = [
        "single",
        "correlated",
        "two_random",
        "two_choice"
    ]

    results = []

    for mode in modes:

        print(f"\nRunning chained hashing: {mode}")

        rng = random.Random(2025)

        table, insertion_accesses = build_chained_table(
            keys,
            m,
            mode,
            rng
        )

        metrics = chained_lookup_metrics(
            table,
            queries,
            mode
        )

        result = {
            "mode": mode,
            "n": n,
            "m": m,
            "alpha": n / m,
            "insertion_bucket_accesses": insertion_accesses,
            **metrics
        }

        results.append(result)
        print(result)

        del table

    with open(
        "act2_chained_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # Compare maximum chain lengths
    plt.figure(figsize=(9, 5))

    plt.bar(
        [r["mode"] for r in results],
        [r["maximum_chain_length"] for r in results]
    )

    plt.xlabel("Hashing strategy")
    plt.ylabel("Maximum chain length")
    plt.title("Act II: Maximum Chain Length")
    plt.grid(axis="y")
    plt.savefig("act2_max_chain.png", dpi=150)
    plt.show()

    # Compare mean unsuccessful lookup costs
    plt.figure(figsize=(9, 5))

    plt.bar(
        [r["mode"] for r in results],
        [r["mean_node_probes"] for r in results]
    )

    plt.xlabel("Hashing strategy")
    plt.ylabel("Mean unsuccessful lookup node probes")
    plt.title("Act II: Mean Unsuccessful Lookup Cost")
    plt.grid(axis="y")
    plt.savefig("act2_mean_lookup.png", dpi=150)
    plt.show()

    # Compare maximum unsuccessful lookup costs
    plt.figure(figsize=(9, 5))

    plt.bar(
        [r["mode"] for r in results],
        [r["maximum_node_probes"] for r in results]
    )

    plt.xlabel("Hashing strategy")
    plt.ylabel("Maximum unsuccessful lookup node probes")
    plt.title("Act II: Maximum Unsuccessful Lookup Cost")
    plt.grid(axis="y")
    plt.savefig("act2_max_lookup.png", dpi=150)
    plt.show()

    return results


def run_f3c_cost_sweep():

    n = 100_000

    load_factors = [
        0.10, 0.25, 0.50, 1.00, 2.00
    ]

    modes = [
        "single",
        "two_random",
        "two_choice"
    ]

    results = []

    keys = list(range(n))
    queries = list(range(n, 2 * n))

    for alpha in load_factors:

        m = math.ceil(n / alpha)

        for mode in modes:

            print(
                f"F3c: alpha={alpha}, mode={mode}"
            )

            rng = random.Random(2025)

            table, insertion_accesses = build_chained_table(
                keys,
                m,
                mode,
                rng
            )

            metrics = chained_lookup_metrics(
                table,
                queries,
                mode
            )

            results.append({
                "alpha": alpha,
                "mode": mode,
                "mean_node_probes": metrics["mean_node_probes"],
                "maximum_node_probes": metrics["maximum_node_probes"],
                "mean_bucket_accesses": metrics["mean_bucket_accesses"],
                "maximum_chain_length": metrics["maximum_chain_length"],
                "insertion_bucket_accesses": insertion_accesses
            })

            print(results[-1])

            del table

    with open(
        "act2_f3c_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # Mean unsuccessful lookup cost
    plt.figure(figsize=(10, 5))

    for mode in modes:

        selected = [
            r for r in results
            if r["mode"] == mode
        ]

        plt.plot(
            [r["alpha"] for r in selected],
            [r["mean_node_probes"] for r in selected],
            marker="o",
            label=mode
        )

    plt.xlabel("Load factor (alpha)")
    plt.ylabel("Mean node inspections")
    plt.title("F3c: Lookup Cost vs Load Factor")
    plt.legend()
    plt.grid(True)
    plt.savefig("act2_f3c_mean.png", dpi=150)
    plt.show()

    # Maximum chain length
    plt.figure(figsize=(10, 5))

    for mode in modes:

        selected = [
            r for r in results
            if r["mode"] == mode
        ]

        plt.plot(
            [r["alpha"] for r in selected],
            [r["maximum_chain_length"] for r in selected],
            marker="s",
            label=mode
        )

    plt.xlabel("Load factor (alpha)")
    plt.ylabel("Maximum chain length")
    plt.title("F3c: Maximum Chain Length vs Load Factor")
    plt.legend()
    plt.grid(True)
    plt.savefig("act2_f3c_max_chain.png", dpi=150)
    plt.show()

    # Bucket accesses per unsuccessful lookup
    plt.figure(figsize=(10, 5))

    for mode in modes:

        selected = [
            r for r in results
            if r["mode"] == mode
        ]

        plt.plot(
            [r["alpha"] for r in selected],
            [r["mean_bucket_accesses"] for r in selected],
            marker="^",
            label=mode
        )

    plt.xlabel("Load factor (alpha)")
    plt.ylabel("Mean bucket accesses per lookup")
    plt.title("F3c: Memory Access Cost")
    plt.legend()
    plt.grid(True)
    plt.savefig("act2_f3c_bucket_accesses.png", dpi=150)
    plt.show()

    return results

if __name__ == "__main__":
    # balls_results = run_balls_experiment()
    # chained_results = run_two_choice_experiment()
    f3c_results = run_f3c_cost_sweep()