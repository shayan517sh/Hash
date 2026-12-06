
import math
import random
import csv
import gc
import matplotlib.pyplot as plt


# ==================================================
# 1. HASH FUNCTIONS
# ==================================================

MASK = (1 << 64) - 1
P = (1 << 61) - 1  # Prime number for universal hashing


def fixed_hash(key, m):
    """Deterministic SplitMix64-style hash function."""

    x = (key + 0x9E3779B97F4A7C15) & MASK
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK
    x ^= x >> 31

    return x % m


class UniversalHash:
    """
    Universal hash family:

        h(k) = ((a*k + b) mod p) mod m

    a and b are randomly selected.
    """

    def __init__(self, m, seed=42):
        rng = random.Random(seed)

        self.m = m
        self.a = rng.randrange(1, P)
        self.b = rng.randrange(0, P)

    def __call__(self, key):
        return ((self.a * key + self.b) % P) % self.m


# ==================================================
# 2. SHARED UTILITIES
# ==================================================

def longest_cluster(table):
    """Find the longest circular run of occupied slots."""

    m = len(table)

    if all(slot is not None for slot in table):
        return m

    # Start immediately after an empty slot.
    start = next(
        i for i in range(m)
        if table[i] is None
    )

    longest = 0
    current = 0

    for step in range(1, m + 1):
        index = (start + step) % m

        if table[index] is not None:
            current += 1
            longest = max(longest, current)
        else:
            current = 0

    return longest


def summarize(costs):
    return {
        "mean_unsuccessful": sum(costs) / len(costs),
        "max_unsuccessful": max(costs)
    }


# ==================================================
# 3. ORIGINAL SEPARATE CHAINING
# ==================================================

def build_original_chaining(keys, m):

    table = [[] for _ in range(m)]

    for key in keys:
        index = fixed_hash(key, m)
        table[index].append(key)

    return table


def test_chaining(table, queries, hash_function):

    costs = []

    for key in queries:

        index = hash_function(key, len(table))

        probes = 0

        for stored_key in table[index]:
            probes += 1

            if stored_key == key:
                break

        costs.append(probes)

    result = summarize(costs)

    result["longest_chain"] = max(
        len(bucket) for bucket in table
    )

    return result


# ==================================================
# 4. RANDOMIZED UNIVERSAL HASHING + CHAINING
# ==================================================

def build_universal_chaining(keys, m, seed=42):

    h = UniversalHash(m, seed)

    table = [[] for _ in range(m)]

    for key in keys:
        index = h(key)
        table[index].append(key)

    return table, h


# ==================================================
# 5. ORIGINAL LINEAR PROBING
# ==================================================

def build_linear_probing(keys, m):

    table = [None] * m
    max_distance = 0

    for key in keys:

        index = fixed_hash(key, m)
        distance = 0

        while table[index] is not None:

            index = (index + 1) % m
            distance += 1

        table[index] = key

        max_distance = max(
            max_distance, distance
        )

    return table, max_distance


def test_open_addressing(table, queries):

    m = len(table)
    costs = []

    for key in queries:

        index = fixed_hash(key, m)
        probes = 0

        while table[index] is not None:

            probes += 1

            if table[index] == key:
                break

            index = (index + 1) % m

        # Count the terminating empty slot.
        probes += 1

        costs.append(probes)

    result = summarize(costs)

    result["longest_cluster"] = longest_cluster(table)

    return result


# ==================================================
# 6. ROBIN HOOD HASHING
# ==================================================

def build_robin_hood(keys, m):

    # Each occupied slot stores:
    # (key, displacement_from_original_hash)

    table = [None] * m
    max_distance = 0

    for key in keys:

        index = fixed_hash(key, m)

        incoming_key = key
        incoming_distance = 0

        while True:

            if table[index] is None:

                table[index] = (
                    incoming_key,
                    incoming_distance
                )

                max_distance = max(
                    max_distance,
                    incoming_distance
                )

                break

            resident_key, resident_distance = table[index]

            # Robin Hood swapping rule:
            # The key that has travelled farther
            # gets priority.
            max_distance = max(max_distance, incoming_distance)
            
            if incoming_distance > resident_distance:

                table[index] = (
                    incoming_key,
                    incoming_distance
                )

                incoming_key = resident_key
                incoming_distance = resident_distance

            index = (index + 1) % m
            incoming_distance += 1

    return table, max_distance


def test_robin_hood(table, queries):

    m = len(table)
    costs = []

    for key in queries:

        index = fixed_hash(key, m)
        distance = 0
        probes = 0

        while True:

            probes += 1

            if table[index] is None:
                break

            stored_key, stored_distance = table[index]

            if stored_key == key:
                break

            # Robin Hood early termination:
            # If the resident key has travelled less
            # than our search distance, our key
            # cannot exist later in this probe sequence.

            if stored_distance < distance:
                break

            index = (index + 1) % m
            distance += 1

        costs.append(probes)

    result = summarize(costs)

    result["longest_cluster"] = longest_cluster(table)

    return result


# ==================================================
# 7. F1 IMPROVEMENT EXPERIMENT
# ==================================================

def run_experiment():

    sizes = [10**3, 10**4, 10**5, 10**6]

    results = []

    for n in sizes:

        print("\n" + "=" * 60)
        print(f"EXPERIMENT: n = {n}")
        print("=" * 60)

        alpha = 0.5
        m = math.ceil(n / alpha)

        keys = list(range(n))

        # Use the same unsuccessful queries
        # for every implementation.

        query_count = min(n, 200_000)

        rng = random.Random(2025)

        queries = rng.sample(
            range(2 * n, 10 * n),
            query_count
        )

        row = {
            "n": n,
            "m": m,
            "alpha": n / m
        }

        # ------------------------------------------
        # A. Original Separate Chaining
        # ------------------------------------------

        print("Original Separate Chaining...")

        table = build_original_chaining(keys, m)

        c = test_chaining(
            table,
            queries,
            fixed_hash
        )

        row["chain_mean"] = c["mean_unsuccessful"]
        row["chain_max"] = c["max_unsuccessful"]
        row["chain_length"] = c["longest_chain"]

        del table
        gc.collect()

        # ------------------------------------------
        # B. Randomized Universal Chaining
        # ------------------------------------------

        print("Universal Hashing + Chaining...")

        table, universal_h = build_universal_chaining(
            keys,
            m,
            seed=42
        )

        c = test_chaining(
            table,
            queries,
            lambda key, capacity: universal_h(key)
        )

        row["universal_mean"] = c["mean_unsuccessful"]
        row["universal_max"] = c["max_unsuccessful"]
        row["universal_chain"] = c["longest_chain"]

        del table
        gc.collect()

        # ------------------------------------------
        # C. Original Linear Probing
        # ------------------------------------------

        print("Original Linear Probing...")

        table, max_distance = build_linear_probing(
            keys, m
        )

        lp = test_open_addressing(
            table,
            queries
        )

        row["linear_mean"] = lp["mean_unsuccessful"]
        row["linear_max"] = lp["max_unsuccessful"]
        row["linear_distance"] = max_distance
        row["linear_cluster"] = lp["longest_cluster"]

        del table
        gc.collect()

        # ------------------------------------------
        # D. Robin Hood Hashing
        # ------------------------------------------

        print("Robin Hood Hashing...")

        table, max_distance = build_robin_hood(
            keys, m
        )

        rh = test_robin_hood(
            table,
            queries
        )

        row["robin_mean"] = rh["mean_unsuccessful"]
        row["robin_max"] = rh["max_unsuccessful"]
        row["robin_distance"] = max_distance
        row["robin_cluster"] = rh["longest_cluster"]

        del table
        gc.collect()

        results.append(row)

        print("\nRESULT:")
        for name, value in row.items():
            print(f"{name:20s}: {value}")

    # ----------------------------------------------
    # SAVE RESULTS
    # ----------------------------------------------

    with open(
        "f1_improved_results.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # ----------------------------------------------
    # PLOT 1: MEAN UNSUCCESSFUL LOOKUP COST
    # ----------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.plot(
        sizes,
        [r["chain_mean"] for r in results],
        marker="o",
        label="Original Chaining"
    )

    plt.plot(
        sizes,
        [r["universal_mean"] for r in results],
        marker="s",
        label="Universal Chaining"
    )

    plt.plot(
        sizes,
        [r["linear_mean"] for r in results],
        marker="^",
        label="Linear Probing"
    )

    plt.plot(
        sizes,
        [r["robin_mean"] for r in results],
        marker="D",
        label="Robin Hood"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Mean unsuccessful lookup probes")
    plt.title("F1 Improvement: Mean Lookup Cost")

    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig("improved_mean.png", dpi=150)
    plt.show()

    # ----------------------------------------------
    # PLOT 2: MAXIMUM UNSUCCESSFUL LOOKUP COST
    # ----------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.plot(
        sizes,
        [r["chain_max"] for r in results],
        marker="o",
        label="Original Chaining"
    )

    plt.plot(
        sizes,
        [r["universal_max"] for r in results],
        marker="s",
        label="Universal Chaining"
    )

    plt.plot(
        sizes,
        [r["linear_max"] for r in results],
        marker="^",
        label="Linear Probing"
    )

    plt.plot(
        sizes,
        [r["robin_max"] for r in results],
        marker="D",
        label="Robin Hood"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Maximum unsuccessful lookup probes")
    plt.title("F1 Improvement: Maximum Lookup Cost")

    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig("improved_maximum.png", dpi=150)
    plt.show()

    # ----------------------------------------------
    # PLOT 3: MAXIMUM PROBE DISTANCE / CHAIN LENGTH
    # ----------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.plot(
        sizes,
        [r["chain_length"] for r in results],
        marker="o",
        label="Original Chaining: Max Chain"
    )

    plt.plot(
        sizes,
        [r["universal_chain"] for r in results],
        marker="s",
        label="Universal Chaining: Max Chain"
    )

    plt.plot(
        sizes,
        [r["linear_distance"] for r in results],
        marker="^",
        label="Linear Probing: Max Displacement"
    )

    plt.plot(
        sizes,
        [r["robin_distance"] for r in results],
        marker="D",
        label="Robin Hood: Max Displacement"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Maximum structural distance")
    plt.title("F1 Improvement: Maximum Distance")

    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig("improved_distance.png", dpi=150)
    plt.show()

    # ----------------------------------------------
    # PLOT 4: LONGEST CLUSTER
    # ----------------------------------------------

    plt.figure(figsize=(10, 6))

    plt.plot(
        sizes,
        [r["linear_cluster"] for r in results],
        marker="^",
        label="Linear Probing"
    )

    plt.plot(
        sizes,
        [r["robin_cluster"] for r in results],
        marker="D",
        label="Robin Hood"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Longest occupied cluster")
    plt.title("F1 Improvement: Longest Cluster")

    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig("improved_cluster.png", dpi=150)
    plt.show()

    return results


if __name__ == "__main__":
    results = run_experiment()
