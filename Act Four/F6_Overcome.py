
import random


# --------------------------------------------------
# 1. Hash functions
# --------------------------------------------------

def hash64(key, seed):
    x = (int(key) + seed) & 0xFFFFFFFFFFFFFFFF

    x ^= x >> 30
    x = (x * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF

    x ^= x >> 27
    x = (x * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF

    x ^= x >> 31
    return x


def make_hash_pair(seed1, seed2, m):

    def h1(key):
        return hash64(key, seed1) % m

    def h2(key):
        return hash64(key, seed2) % m

    return h1, h2


# --------------------------------------------------
# 2. Cuckoo insertion with a displacement cutoff
# --------------------------------------------------

def cuckoo_attempt(keys, m, h1, h2, limit):

    table1 = [None] * m
    table2 = [None] * m

    total_displacements = 0

    for key in keys:

        current = key
        table_id = 1
        key_displacements = 0

        while True:

            if table_id == 1:
                pos = h1(current)

                if table1[pos] is None:
                    table1[pos] = current
                    break

                # Stop before exceeding the displacement limit.
                if key_displacements >= limit:
                    return False, total_displacements

                table1[pos], current = current, table1[pos]
                table_id = 2

            else:
                pos = h2(current)

                if table2[pos] is None:
                    table2[pos] = current
                    break

                if key_displacements >= limit:
                    return False, total_displacements

                table2[pos], current = current, table2[pos]
                table_id = 1

            key_displacements += 1
            total_displacements += 1

    return True, total_displacements


# --------------------------------------------------
# 3. Matching-based placement oracle
# --------------------------------------------------

def placement_oracle(keys, m, h1, h2):
    """
    Checks whether a valid cuckoo placement exists.

    Each key can be assigned to either:
        T1[h1(key)]
        T2[h2(key)]

    Uses bipartite matching with augmenting paths.
    """

    number_of_slots = 2 * m
    slot_owner = [-1] * number_of_slots

    def dfs(key_index, visited):

        key = keys[key_index]

        candidates = [
            h1(key),
            m + h2(key)
        ]

        for slot in candidates:

            if slot in visited:
                continue

            visited.add(slot)

            if slot_owner[slot] == -1:
                slot_owner[slot] = key_index
                return True

            previous_key = slot_owner[slot]

            if dfs(previous_key, visited):
                slot_owner[slot] = key_index
                return True

        return False

    for i in range(len(keys)):

        visited = set()

        if not dfs(i, visited):
            return False

    return True


# --------------------------------------------------
# 4. Evaluate a fixed cutoff
# --------------------------------------------------

def evaluate_fixed_cutoff(
    prefixes,
    m,
    h1,
    h2,
    limit
):

    cutoff_count = 0
    false_alarms = 0
    genuine_infeasibility = 0
    total_displacements = 0

    for prefix in prefixes:

        success, displacements = cuckoo_attempt(
            prefix, m, h1, h2, limit
        )

        total_displacements += displacements

        if not success:

            cutoff_count += 1

            feasible = placement_oracle(
                prefix, m, h1, h2
            )

            if feasible:
                false_alarms += 1
            else:
                genuine_infeasibility += 1

    return {
        "strategy": f"Fixed L={limit}",
        "cutoff_count": cutoff_count,
        "false_alarms": false_alarms,
        "genuine_infeasibility": genuine_infeasibility,
        "total_displacements": total_displacements
    }


# --------------------------------------------------
# 5. Adaptive cutoff strategy
# --------------------------------------------------

def evaluate_adaptive_cutoff(
    prefixes,
    m,
    h1,
    h2,
    limits=(1, 2, 4, 8, 16, 32)
):

    final_cutoffs = 0
    false_alarms = 0
    genuine_infeasibility = 0
    total_displacements = 0
    total_escalations = 0

    for prefix in prefixes:

        inserted = False

        feasible = placement_oracle(
            prefix, m, h1, h2
        )

        # Increase the cutoff progressively.
        for attempt_index, limit in enumerate(limits):

            success, displacements = cuckoo_attempt(
                prefix, m, h1, h2, limit
            )

            total_displacements += displacements

            if success:
                inserted = True
                total_escalations += attempt_index
                break

        if not inserted:

            final_cutoffs += 1

            if feasible:
                false_alarms += 1
            else:
                genuine_infeasibility += 1

            total_escalations += len(limits) - 1

    return {
        "strategy": "Adaptive",
        "cutoff_count": final_cutoffs,
        "false_alarms": false_alarms,
        "genuine_infeasibility": genuine_infeasibility,
        "total_displacements": total_displacements,
        "total_escalations": total_escalations
    }


# --------------------------------------------------
# 6. Run F6: compare the strategies
# --------------------------------------------------

def run_f6_overcome():

    n = 300
    m = 400

    random.seed(42)

    keys = list(range(n))
    random.shuffle(keys)

    # Generate one fixed pair of hash functions.
    h1, h2 = make_hash_pair(
        seed1=101,
        seed2=202,
        m=m
    )

    # Evaluate every prefix, as in the original F6.
    prefixes = [
        keys[:i]
        for i in range(1, n + 1)
    ]

    results = []

    # Fixed cutoff strategies.
    for limit in [1, 2, 4, 8, 16, 32]:

        result = evaluate_fixed_cutoff(
            prefixes, m, h1, h2, limit
        )

        results.append(result)

    # Adaptive cutoff strategy.
    adaptive_result = evaluate_adaptive_cutoff(
        prefixes, m, h1, h2,
        limits=(1, 2, 4, 8, 16, 32)
    )

    results.append(adaptive_result)

    # Print results.
    print("\nF6 — Adaptive Cutoff Experiment")
    print("-" * 100)

    print(
        f"{'Strategy':<18}"
        f"{'Cutoffs':<12}"
        f"{'False Alarms':<16}"
        f"{'Real Failures':<16}"
        f"{'Displacements':<18}"
    )

    for row in results:

        print(
            f"{row['strategy']:<18}"
            f"{row['cutoff_count']:<12}"
            f"{row['false_alarms']:<16}"
            f"{row['genuine_infeasibility']:<16}"
            f"{row['total_displacements']:<18}"
        )

    print("\nAdaptive cutoff escalations:",
          adaptive_result["total_escalations"])

    return results


if __name__ == "__main__":
    results = run_f6_overcome()
