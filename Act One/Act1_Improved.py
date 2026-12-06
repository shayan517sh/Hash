
import random
import math
import csv
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Hash function
# --------------------------------------------------

def hash_function(key, m):
    """
    SplitMix64-style integer mixing.
    Produces a deterministic, well-distributed hash.
    """
    mask = (1 << 64) - 1

    x = (key + 0x9E3779B97F4A7C15) & mask
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & mask
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & mask
    x = x ^ (x >> 31)

    return x % m


# --------------------------------------------------
# 2. Separate Chaining
# --------------------------------------------------

def build_chaining(keys, m):
    table = [[] for _ in range(m)]

    for key in keys:
        index = hash_function(key, m)
        table[index].append(key)

    return table


def chaining_metrics(table, queries):
    chain_lengths = [len(bucket) for bucket in table]

    costs = []

    for key in queries:
        index = hash_function(key, len(table))

        probes = 0

        for stored_key in table[index]:
            probes += 1

            if stored_key == key:
                break

        costs.append(probes)

    return {
        "mean": sum(costs) / len(costs),
        "maximum": max(costs),
        "longest_chain": max(chain_lengths)
    }


# --------------------------------------------------
# 3. Linear Probing
# --------------------------------------------------

def build_linear_probing(keys, m):
    table = [None] * m

    for key in keys:
        index = hash_function(key, m)

        while table[index] is not None:
            index = (index + 1) % m

        table[index] = key

    return table


def find_longest_cluster(table):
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


def linear_probing_metrics(table, queries):
    m = len(table)

    costs = []

    for key in queries:
        index = hash_function(key, m)
        probes = 0

        while table[index] is not None:
            probes += 1

            if table[index] == key:
                break

            index = (index + 1) % m

        # Count the final empty slot too.
        probes += 1

        costs.append(probes)

    return {
        "mean": sum(costs) / len(costs),
        "maximum": max(costs),
        "longest_cluster": find_longest_cluster(table)
    }


def insert_into_table(table, key):
    """Insert one key using linear probing."""
    m = len(table)
    index = hash_function(key, m)

    while table[index] is not None:
        index = (index + 1) % m

    table[index] = key


def build_resized_linear_probing(
    keys,
    initial_capacity,
    max_load_factor=0.70
):
    """
    Build a linear probing hash table with dynamic resizing.

    When the next insertion would exceed max_load_factor,
    double the capacity and rehash all existing keys.
    """

    table = [None] * initial_capacity
    inserted_keys = []

    resize_count = 0

    for key in keys:

        # Check whether the next insertion exceeds the threshold
        next_load_factor = (len(inserted_keys) + 1) / len(table)

        if next_load_factor > max_load_factor:

            # Double the table capacity
            new_capacity = len(table) * 2

            new_table = [None] * new_capacity

            # Rehash all previously inserted keys
            for old_key in inserted_keys:
                insert_into_table(new_table, old_key)

            table = new_table
            resize_count += 1

        # Insert the new key
        insert_into_table(table, key)
        inserted_keys.append(key)

    information = {
        "final_capacity": len(table),
        "actual_load_factor": len(inserted_keys) / len(table),
        "resize_count": resize_count
    }

    return table, information

# --------------------------------------------------
# 4. F1: Scaling experiment
# --------------------------------------------------

def run_f1():
    sizes = [10**3, 10**4, 10**5, 10**6]

    results = []

    for n in sizes:
        print(f"Running F1: n={n}")

        alpha = 0.5
        m = math.ceil(n / alpha)

        keys = list(range(n))
        queries = list(range(n, 2 * n))

        chaining = build_chaining(keys, m)
        linear = build_linear_probing(keys, m)

        c = chaining_metrics(chaining, queries)
        lp = linear_probing_metrics(linear, queries)

        results.append({
            "n": n,
            "m": m,
            "alpha": n / m,
            "chaining_mean": c["mean"],
            "chaining_max": c["maximum"],
            "longest_chain": c["longest_chain"],
            "linear_mean": lp["mean"],
            "linear_max": lp["maximum"],
            "longest_cluster": lp["longest_cluster"]
        })

        print(results[-1])

        del chaining, linear

    with open("f1_results.csv", "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    # Mean lookup cost
    plt.figure(figsize=(9, 5))

    plt.plot(
        sizes,
        [r["chaining_mean"] for r in results],
        marker="o",
        label="Chaining"
    )

    plt.plot(
        sizes,
        [r["linear_mean"] for r in results],
        marker="s",
        label="Linear Probing"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Mean unsuccessful lookup probes")
    plt.title("F1: Mean Lookup Cost")
    plt.legend()
    plt.grid(True)
    plt.savefig("f1_mean.png", dpi=150)
    plt.show()

    # Maximum lookup cost
    plt.figure(figsize=(9, 5))

    plt.plot(
        sizes,
        [r["chaining_max"] for r in results],
        marker="o",
        label="Chaining"
    )

    plt.plot(
        sizes,
        [r["linear_max"] for r in results],
        marker="s",
        label="Linear Probing"
    )

    plt.xscale("log")
    plt.xlabel("Number of keys (n)")
    plt.ylabel("Maximum unsuccessful lookup probes")
    plt.title("F1: Maximum Lookup Cost")
    plt.legend()
    plt.grid(True)
    plt.savefig("f1_maximum.png", dpi=150)
    plt.show()

    return results


# --------------------------------------------------
# 5. F2: Load factor experiment
# --------------------------------------------------

def run_f2():
    n = 100_000

    load_factors = [
        0.50, 0.60, 0.70, 0.75,
        0.80, 0.85, 0.90, 0.95, 0.97, 0.99
    ]

    results = []

    keys = list(range(n))
    queries = list(range(n, 2 * n))

    for alpha in load_factors:
        print(f"Running F2: alpha={alpha}")

        m = math.ceil(n / alpha)

        table = build_linear_probing(keys, m)
        metrics = linear_probing_metrics(table, queries)

        results.append({
            "alpha": alpha,
            "m": m,
            "mean": metrics["mean"],
            "maximum": metrics["maximum"],
            "longest_cluster": metrics["longest_cluster"]
        })

        print(results[-1])

        del table
        # Calculate the measured break point
    baseline = results[0]["mean"]
    threshold = 10 * baseline

    break_point = next(
        (
            r["alpha"]
            for r in results
            if r["mean"] > threshold
        ),
        None
    )

    print("\n--- F2 Break Point Analysis ---")
    print("Baseline mean:", baseline)
    print("Break threshold (10x baseline):", threshold)

    if break_point is not None:
        print("Measured break point:", break_point)
    else:
        print("Break threshold was not reached.")

    
    with open("f2_results.csv", "w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    plt.figure(figsize=(9, 5))

    plt.plot(
        [r["alpha"] for r in results],
        [r["mean"] for r in results],
        marker="o"
    )

    plt.xlabel("Load factor (alpha)")
    plt.ylabel("Mean unsuccessful lookup probes")
    plt.title("F2: Mean Lookup Cost vs Load Factor")
    plt.grid(True)
    plt.savefig("f2_mean.png", dpi=150)
    plt.show()

    plt.figure(figsize=(9, 5))

    plt.plot(
        [r["alpha"] for r in results],
        [r["maximum"] for r in results],
        marker="s",
        label="Maximum lookup cost"
    )

    plt.plot(
        [r["alpha"] for r in results],
        [r["longest_cluster"] for r in results],
        marker="^",
        label="Longest cluster"
    )

    plt.xlabel("Load factor (alpha)")
    plt.ylabel("Number of probes / slots")
    plt.title("F2: Maximum Cost and Cluster Length")
    plt.legend()
    plt.grid(True)
    plt.savefig("f2_maximum.png", dpi=150)
    plt.show()

    return results

def run_f2_resized():

    n = 100_000

    load_factors = [
        0.50, 0.60, 0.70, 0.75,
        0.80, 0.85, 0.90, 0.95, 0.97, 0.99
    ]

    MAX_LOAD_FACTOR = 0.70

    results = []

    keys = list(range(n))
    queries = list(range(n, 2 * n))

    for alpha in load_factors:

        print(f"Running F2 with resizing: alpha={alpha}")

        initial_capacity = math.ceil(n / alpha)

        table, information = build_resized_linear_probing(
            keys,
            initial_capacity,
            MAX_LOAD_FACTOR
        )

        metrics = linear_probing_metrics(table, queries)

        results.append({
            "requested_alpha": alpha,
            "initial_capacity": initial_capacity,
            "final_capacity": information["final_capacity"],
            "actual_alpha": information["actual_load_factor"],
            "resize_count": information["resize_count"],
            "mean": metrics["mean"],
            "maximum": metrics["maximum"],
            "longest_cluster": metrics["longest_cluster"]
        })

        print(results[-1])

        del table

    # Save results
    with open("f2_resized_results.csv", "w", newline="") as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    # Plot mean lookup cost
    plt.figure(figsize=(9, 5))

    plt.plot(
        [r["requested_alpha"] for r in results],
        [r["mean"] for r in results],
        marker="o",
        label="Linear probing with resizing"
    )

    plt.xlabel("Requested load factor")
    plt.ylabel("Mean unsuccessful lookup probes")
    plt.title("F2: Mean Lookup Cost with Dynamic Resizing")
    plt.legend()
    plt.grid(True)
    plt.savefig("f2_resized_mean.png", dpi=150)
    plt.show()

    # Plot maximum lookup cost
    plt.figure(figsize=(9, 5))

    plt.plot(
        [r["requested_alpha"] for r in results],
        [r["maximum"] for r in results],
        marker="s",
        label="Maximum lookup cost"
    )

    plt.plot(
        [r["requested_alpha"] for r in results],
        [r["longest_cluster"] for r in results],
        marker="^",
        label="Longest cluster"
    )

    plt.xlabel("Requested load factor")
    plt.ylabel("Number of probes / slots")
    plt.title("F2: Maximum Cost with Dynamic Resizing")
    plt.legend()
    plt.grid(True)
    plt.savefig("f2_resized_maximum.png", dpi=150)
    plt.show()

    return results


def compare_f2_results(original_results, resized_results):

    plt.figure(figsize=(10, 5))

    plt.plot(
        [r["alpha"] for r in original_results],
        [r["mean"] for r in original_results],
        marker="o",
        label="Original Linear Probing"
    )

    plt.plot(
        [r["requested_alpha"] for r in resized_results],
        [r["mean"] for r in resized_results],
        marker="s",
        label="Linear Probing with Resizing"
    )

    plt.xlabel("Requested load factor")
    plt.ylabel("Mean unsuccessful lookup probes")
    plt.title("F2: Original vs. Dynamic Resizing")
    plt.legend()
    plt.grid(True)
    plt.savefig("f2_comparison_mean.png", dpi=150)
    plt.show()

    plt.figure(figsize=(10, 5))

    plt.plot(
        [r["alpha"] for r in original_results],
        [r["maximum"] for r in original_results],
        marker="o",
        label="Original Linear Probing"
    )

    plt.plot(
        [r["requested_alpha"] for r in resized_results],
        [r["maximum"] for r in resized_results],
        marker="s",
        label="Linear Probing with Resizing"
    )

    plt.xlabel("Requested load factor")
    plt.ylabel("Maximum unsuccessful lookup probes")
    plt.title("F2: Maximum Lookup Cost Comparison")
    plt.legend()
    plt.grid(True)
    plt.savefig("f2_comparison_maximum.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    # f1_results = run_f1()
    # f2_results = run_f2()
    original_results = run_f2()
    resized_results = run_f2_resized()

    compare_f2_results(original_results, resized_results)
