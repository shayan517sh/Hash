def placement_oracle(keys, m, h1, h2):
    """
    Returns True if every key can be assigned to a distinct
    candidate slot in the two cuckoo tables.
    """

    # Each table slot is represented by an integer:
    # T1[i] -> i
    # T2[i] -> m + i

    slot_owner = {}

    def augment(key, visited):
        candidates = [
            h1(key),
            m + h2(key)
        ]

        for slot in candidates:
            if slot in visited:
                continue

            visited.add(slot)

            if slot not in slot_owner:
                slot_owner[slot] = key
                return True

            previous_key = slot_owner[slot]

            if augment(previous_key, visited):
                slot_owner[slot] = key
                return True

        return False

    for key in keys:
        if not augment(key, set()):
            return False

    return True

def cuckoo_attempt(keys, m, h1, h2, limit):
    t1 = [None] * m
    t2 = [None] * m
    total_displacements = 0

    for new_key in keys:
        current = new_key
        table_id = 1
        inserted = False

        for _ in range(limit + 1):
            if table_id == 1:
                pos = h1(current)
                resident = t1[pos]
                t1[pos] = current
                table_id = 2
            else:
                pos = h2(current)
                resident = t2[pos]
                t2[pos] = current
                table_id = 1

            if resident is None:
                inserted = True
                break

            current = resident
            total_displacements += 1

        if not inserted:
            return False, total_displacements

    return True, total_displacements


def run_f6_sweep():
    import random
    import csv

    n = 300
    m = 400

    # Fixed independent random candidate locations for this trial.
    rng = random.Random(2026)
    h1_values = [rng.randrange(m) for _ in range(n)]
    h2_values = [rng.randrange(m) for _ in range(n)]

    h1 = lambda key: h1_values[key]
    h2 = lambda key: h2_values[key]

    keys = list(range(n))
    limits = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]

    results = []

    for limit in limits:
        cutoff_count = 0
        false_alarms = 0
        total_work = 0

        for i in range(1, n + 1):
            prefix = keys[:i]

            success, displacements = cuckoo_attempt(
                prefix, m, h1, h2, limit
            )

            total_work += displacements

            if not success:
                cutoff_count += 1

                # Was the placement actually possible?
                if placement_oracle(prefix, m, h1, h2):
                    false_alarms += 1

        results.append({
            "L": limit,
            "cutoff_count": cutoff_count,
            "false_alarms": false_alarms,
            "total_displacements": total_work
        })

        print(results[-1])

    with open("f6_results.csv", "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    return results


f6_results = run_f6_sweep()