import math
import statistics
import csv


MASK64 = (1 << 64) - 1


def hash64(key, seed=101):
    x = (key + seed) & MASK64
    x = (x + 0x9E3779B97F4A7C15) & MASK64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & MASK64
    x = x ^ (x >> 31)
    return x & MASK64


def home_bucket(key, m):
    return hash64(key) % m


# -----------------------------------------
# Plain linear probing
# -----------------------------------------

def build_plain_linear_probing(keys, m):
    table = [None] * m

    for key in keys:
        pos = home_bucket(key, m)

        while table[pos] is not None:
            pos = (pos + 1) % m

        table[pos] = key

    return table


def plain_lookup_probes(table, key):
    m = len(table)
    pos = home_bucket(key, m)
    probes = 0

    for _ in range(m):
        probes += 1

        if table[pos] is None:
            return False, probes

        if table[pos] == key:
            return True, probes

        pos = (pos + 1) % m

    return False, probes


# -----------------------------------------
# Robin Hood linear probing
# -----------------------------------------

class RobinHoodTable:
    def __init__(self, m):
        self.m = m
        self.keys = [None] * m
        self.dibs = [None] * m

    def insert(self, key):
        pos = home_bucket(key, self.m)
        dib = 0
        current_key = key

        for _ in range(self.m):
            if self.keys[pos] is None:
                self.keys[pos] = current_key
                self.dibs[pos] = dib
                return

            if dib > self.dibs[pos]:
                self.keys[pos], current_key = (
                    current_key, self.keys[pos]
                )
                self.dibs[pos], dib = dib, self.dibs[pos]

            pos = (pos + 1) % self.m
            dib += 1

        raise RuntimeError("Hash table is full")

    def lookup_probes(self, key):
        pos = home_bucket(key, self.m)
        search_dib = 0
        probes = 0

        for _ in range(self.m):
            probes += 1
            resident = self.keys[pos]

            if resident is None:
                return False, probes

            # Early termination
            if search_dib > self.dibs[pos]:
                return False, probes

            if resident == key:
                return True, probes

            pos = (pos + 1) % self.m
            search_dib += 1

        return False, probes


def build_robin_hood(keys, m):
    table = RobinHoodTable(m)

    for key in keys:
        table.insert(key)

    return table


# -----------------------------------------
# Experiment and metrics
# -----------------------------------------

def collect_metrics(lookup_function, keys, unsuccessful_queries):
    successful_costs = []
    unsuccessful_costs = []

    for key in keys:
        found, probes = lookup_function(key)

        if not found:
            raise AssertionError(f"Existing key {key} was not found!")

        successful_costs.append(probes)

    for key in unsuccessful_queries:
        found, probes = lookup_function(key)

        if found:
            raise AssertionError(
                f"Unsuccessful query {key} unexpectedly found!"
            )

        unsuccessful_costs.append(probes)

    return {
        "mean_successful": statistics.mean(successful_costs),
        "variance_successful": statistics.pvariance(successful_costs),
        "maximum_successful": max(successful_costs),
        "mean_unsuccessful": statistics.mean(unsuccessful_costs),
        "maximum_unsuccessful": max(unsuccessful_costs),
    }


def run_act3_comparison():
    n = 100_000
    alpha = 0.70
    m = math.ceil(n / alpha)

    keys = list(range(n))
    unsuccessful_queries = list(range(n, 2 * n))

    print(f"n={n}, m={m}, alpha={n/m:.4f}")

    # Build both tables using exactly the same keys and hash function.
    plain_table = build_plain_linear_probing(keys, m)
    robin_table = build_robin_hood(keys, m)

    plain_metrics = collect_metrics(
        lambda key: plain_lookup_probes(plain_table, key),
        keys,
        unsuccessful_queries
    )

    robin_metrics = collect_metrics(
        robin_table.lookup_probes,
        keys,
        unsuccessful_queries
    )

    results = [
        {"method": "Plain Linear Probing", **plain_metrics},
        {"method": "Robin Hood Hashing", **robin_metrics},
    ]

    print("\nComparison:")
    for result in results:
        print(result)

    with open("act3_comparison.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    return results

if __name__ == "__main__":
    results = run_act3_comparison()