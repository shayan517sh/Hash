class RobinHoodHashTable:
    EMPTY = None
    TOMBSTONE = object()

    def __init__(self, capacity):
        self.m = capacity
        self.keys = [self.EMPTY] * capacity
        self.dibs = [None] * capacity

    def home(self, key):
        return key % self.m

    def insert(self, key):
        pos = self.home(key)
        dib = 0
        current_key = key

        for _ in range(self.m):
            if self.keys[pos] is self.EMPTY:
                self.keys[pos] = current_key
                self.dibs[pos] = dib
                return

            if dib > self.dibs[pos]:
                self.keys[pos], current_key = current_key, self.keys[pos]
                self.dibs[pos], dib = dib, self.dibs[pos]

            pos = (pos + 1) % self.m
            dib += 1

        raise RuntimeError("Hash table is full")

    def lookup(self, key):
        pos = self.home(key)
        search_dib = 0

        for _ in range(self.m):
            resident = self.keys[pos]

            if resident is self.EMPTY:
                return False

            if resident is self.TOMBSTONE:
                pos = (pos + 1) % self.m
                search_dib += 1
                continue

            # Robin Hood early termination
            if search_dib > self.dibs[pos]:
                return False

            if resident == key:
                return True

            pos = (pos + 1) % self.m
            search_dib += 1

        return False

    def delete_naive(self, key):
        pos = self.home(key)
        search_dib = 0

        for _ in range(self.m):
            resident = self.keys[pos]

            if resident is self.EMPTY:
                return False

            if resident is self.TOMBSTONE:
                pos = (pos + 1) % self.m
                search_dib += 1
                continue

            if search_dib > self.dibs[pos]:
                return False

            if resident == key:
                self.keys[pos] = self.EMPTY
                self.dibs[pos] = None
                return True

            pos = (pos + 1) % self.m
            search_dib += 1

        return False

    def delete_backward_shift(self, key):
        pos = self.home(key)
        search_dib = 0

        for _ in range(self.m):
            resident = self.keys[pos]

            if resident is self.EMPTY:
                return False

            if search_dib > self.dibs[pos]:
                return False

            if resident == key:
                break

            pos = (pos + 1) % self.m
            search_dib += 1
        else:
            return False

        # Remove the key, then shift the following cluster backwards.
        hole = pos
        next_pos = (hole + 1) % self.m

        while self.keys[next_pos] is not self.EMPTY:
            if self.keys[next_pos] is self.TOMBSTONE:
                break

            if self.dibs[next_pos] == 0:
                break

            self.keys[hole] = self.keys[next_pos]
            self.dibs[hole] = self.dibs[next_pos] - 1

            hole = next_pos
            next_pos = (next_pos + 1) % self.m

        self.keys[hole] = self.EMPTY
        self.dibs[hole] = None
        return True

    def delete_tombstone(self, key):
        pos = self.home(key)
        search_dib = 0

        for _ in range(self.m):
            resident = self.keys[pos]

            if resident is self.EMPTY:
                return False

            if resident is self.TOMBSTONE:
                pos = (pos + 1) % self.m
                search_dib += 1
                continue

            if search_dib > self.dibs[pos]:
                return False

            if resident == key:
                self.keys[pos] = self.TOMBSTONE
                self.dibs[pos] = None
                return True

            pos = (pos + 1) % self.m
            search_dib += 1

        return False

    def display(self):
        for i in range(self.m):
            key = self.keys[i]

            if key is self.EMPTY:
                label = "EMPTY"
            elif key is self.TOMBSTONE:
                label = "TOMBSTONE"
            else:
                label = str(key)

            print(f"Index {i}: key={label}, DIB={self.dibs[i]}")


def demonstrate_f4a():
    # 2, 7 and 12 all have home bucket 2 in a table of size 5.
    keys = [2, 7, 12]

    print("=== Naive deletion ===")
    table = RobinHoodHashTable(5)

    for key in keys:
        table.insert(key)

    table.display()

    print("\nDelete key 7 using naive deletion:")
    table.delete_naive(7)
    table.display()

    print("\nIs key 12 still findable?", table.lookup(12))

    print("\n=== Backward-shift deletion ===")
    table = RobinHoodHashTable(5)

    for key in keys:
        table.insert(key)

    table.delete_backward_shift(7)
    table.display()

    print("\nIs key 12 still findable?", table.lookup(12))

    print("\n=== Tombstone deletion ===")
    table = RobinHoodHashTable(5)

    for key in keys:
        table.insert(key)

    table.delete_tombstone(7)
    table.display()

    print("\nIs key 12 still findable?", table.lookup(12))


if __name__ == "__main__":
    demonstrate_f4a()