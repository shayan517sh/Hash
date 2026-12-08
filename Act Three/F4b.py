def demonstrate_f4b():
    m = 5
    table = [None] * m
    dibs = [None] * m

    keys = [4, 9]

    # Deliberately buggy insertion:
    # DIB is calculated without modulo.
    for key in keys:
        home = key % m
        pos = home

        while table[pos] is not None:
            pos = (pos + 1) % m

        table[pos] = key
        dibs[pos] = pos - home  # BUG: missing % m

    print("Table:")
    for i in range(m):
        print(f"Index {i}: key={table[i]}, DIB={dibs[i]}")

    # Early-termination lookup
    key = 9
    home = key % m
    pos = home
    search_dib = 0

    for _ in range(m):
        if table[pos] is None:
            print("NOT FOUND: empty slot")
            return

        if search_dib > dibs[pos]:
            print("NOT FOUND: early termination")
            return

        if table[pos] == key:
            print("FOUND:", key)
            return

        pos = (pos + 1) % m
        search_dib += 1

    print("NOT FOUND: table fully scanned")


if __name__ == "__main__":
    demonstrate_f4b()