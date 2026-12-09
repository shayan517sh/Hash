class CuckooTableF5:
    def __init__(self, m, h1, h2):
        self.m = m
        self.t1 = [None] * m
        self.t2 = [None] * m
        self.h1 = h1
        self.h2 = h2

    def insert_without_protection(self, key, max_steps=None):
        current = key
        table_id = 1
        steps = 0
        seen_states = set()

        while True:
            if max_steps is not None and steps >= max_steps:
                return {
                    "status": "step_limit",
                    "steps": steps
                }

            state = (current, table_id)
            if state in seen_states:
                return {
                    "status": "cycle_detected",
                    "steps": steps,
                    "repeated_state": state
                }

            seen_states.add(state)

            if table_id == 1:
                pos = self.h1(current)
                resident = self.t1[pos]
                self.t1[pos] = current
                table_id = 2
            else:
                pos = self.h2(current)
                resident = self.t2[pos]
                self.t2[pos] = current
                table_id = 1

            steps += 1

            if resident is None:
                return {
                    "status": "inserted",
                    "steps": steps
                }

            current = resident


def demonstrate_f5():
    m = 5

    # All keys have exactly the same two homes.
    h1 = lambda key: 2
    h2 = lambda key: 4

    table = CuckooTableF5(m, h1, h2)

    print("Insert A:", table.insert_without_protection("A"))
    print("Insert B:", table.insert_without_protection("B"))
    print("Insert C:", table.insert_without_protection("C"))

    print("T1:", table.t1)
    print("T2:", table.t2)


demonstrate_f5()