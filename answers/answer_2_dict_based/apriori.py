import csv
import os
from itertools import combinations


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated."""
    transactions = []

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            row = [item.strip() for item in row if item.strip()]

            if row:
                transactions.append(row)

    return transactions


def count_single_items(transactions, min_support, stats):
    """Count single items and keep those meeting min_support."""
    counts = {}

    for t in transactions:
        for item in t:
            key = frozenset([item])
            counts[key] = counts.get(key, 0) + 1

    stats["scans"] += 1
    stats["candidates_generated"] += len(counts)

    return {
        iset: count
        for iset, count in counts.items()
        if count >= min_support
    }


def generate_candidates(prev_level, k):
    """Generate and prune candidate k-itemsets from the previous level."""
    prev_itemsets = list(prev_level.keys())

    joined = set()

    for i in range(len(prev_itemsets)):
        for j in range(i + 1, len(prev_itemsets)):
            union = prev_itemsets[i] | prev_itemsets[j]

            if len(union) == k:
                joined.add(union)

    survivors = set()

    for candidate in joined:
        subsets = combinations(candidate, k - 1)

        if all(frozenset(s) in prev_level for s in subsets):
            survivors.add(candidate)

    return survivors


def count_candidates(transactions, candidates, min_support, stats):
    """Count candidate itemsets and keep those meeting min_support."""
    counts = {c: 0 for c in candidates}

    for t in transactions:
        t_set = set(t)

        for c in candidates:
            if c.issubset(t_set):
                counts[c] += 1

    stats["scans"] += 1
    stats["candidates_generated"] += len(candidates)

    return {
        c: count
        for c, count in counts.items()
        if count >= min_support
    }


def apriori(transactions, min_support):
    """Run the Apriori algorithm level by level."""
    stats = {
        "scans": 0,
        "candidates_generated": 0
    }

    levels = {}
    all_frequent = {}

    k = 1

    level = count_single_items(
        transactions,
        min_support,
        stats
    )

    while level:
        levels[k] = level
        all_frequent.update(level)

        k += 1

        candidates = generate_candidates(level, k)

        if not candidates:
            break

        level = count_candidates(
            transactions,
            candidates,
            min_support,
            stats
        )

    return all_frequent, levels, stats


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))

    transactions = load_transactions(
        os.path.join(here, "dataset.csv")
    )

    min_support = 2

    print(
        f"Transactions: {len(transactions)}, "
        f"min_support count = {min_support}\n"
    )

    result, levels, stats = apriori(
        transactions,
        min_support
    )

    for k, level in levels.items():
        print(f"L{k} ({len(level)} itemsets):")

        for iset, count in sorted(
            level.items(),
            key=lambda x: sorted(x[0])
        ):
            print(f"  {set(iset)} : {count}")

    print(f"\nTotal DB scans: {stats['scans']}")
    print(
        f"Total candidates generated: "
        f"{stats['candidates_generated']}"
    )

    print(
        "\nAll frequent itemsets found by Apriori "
        "(dictionary-based implementation):"
    )

    for iset, count in sorted(
        result.items(),
        key=lambda x: (len(x[0]), sorted(x[0]))
    ):
        print(f"  {set(iset)} : {count}")