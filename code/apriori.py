"""
Apriori algorithm - from-scratch implementation for teaching.

Finds frequent itemsets in a list of transactions using a minimum
SUPPORT COUNT (an absolute number of transactions, not a fraction),
exactly as the assignment asks ("minimum support count of 2").

How it works (this is the part to say out loud while stepping through
the code with students):
  1. Scan the DB once to count every single item -> C1.
  2. Drop anything below min_support -> L1 (frequent 1-itemsets).
  3. Join L(k-1) with itself to build candidate k-itemsets Ck.
  4. Prune: throw away any candidate that has a (k-1)-subset which is
     NOT in L(k-1) - the "apriori property" (a superset of an
     infrequent set can never be frequent, so don't even bother
     counting it).
  5. Scan the DB again, count the survivors, keep those >= min_support
     -> Lk.
  6. Repeat 3-5 until a Lk comes back empty.
"""

from itertools import combinations


def get_frequent_1_itemsets(transactions, min_support):
    """Step 1-2: count single items, keep the frequent ones."""
    counts = {}
    for t in transactions:
        for item in t:
            key = frozenset([item])
            counts[key] = counts.get(key, 0) + 1
    return {iset: c for iset, c in counts.items() if c >= min_support}


def apriori_gen(prev_frequent_itemsets, k):
    """Step 3-4: join L(k-1) with itself, then prune using the
    apriori property. `prev_frequent_itemsets` is a dict {frozenset: count}."""
    prev_itemsets = list(prev_frequent_itemsets.keys())
    candidates = set()

    # Join step: union two (k-1)-itemsets that share k-2 items.
    for i in range(len(prev_itemsets)):
        for j in range(i + 1, len(prev_itemsets)):
            union = prev_itemsets[i] | prev_itemsets[j]
            if len(union) == k:
                candidates.add(union)

    # Prune step: every (k-1)-subset of a candidate must already be frequent.
    pruned = set()
    for cand in candidates:
        subsets = combinations(cand, k - 1)
        if all(frozenset(s) in prev_frequent_itemsets for s in subsets):
            pruned.add(cand)

    return pruned


def count_candidates(transactions, candidates, min_support):
    """Step 5: scan the DB, count each candidate, keep the frequent ones."""
    counts = {c: 0 for c in candidates}
    for t in transactions:
        t_set = set(t)
        for cand in candidates:
            if cand.issubset(t_set):
                counts[cand] += 1
    return {c: cnt for c, cnt in counts.items() if cnt >= min_support}


def apriori(transactions, min_support, verbose=False):
    """Returns {frozenset(itemset): support_count} for ALL frequent
    itemsets of every size (the union of L1, L2, L3, ...)."""
    all_frequent = {}
    scans = 0

    Lk = get_frequent_1_itemsets(transactions, min_support)
    scans += 1
    k = 1
    while Lk:
        if verbose:
            print(f"L{k} ({len(Lk)} itemsets):")
            for iset, cnt in sorted(Lk.items(), key=lambda x: sorted(x[0])):
                print(f"  {set(iset)} : {cnt}")
        all_frequent.update(Lk)

        k += 1
        Ck = apriori_gen(Lk, k)
        if not Ck:
            break
        Lk = count_candidates(transactions, Ck, min_support)
        scans += 1

    if verbose:
        print(f"\nTotal DB scans: {scans}")
    return all_frequent


if __name__ == "__main__":
    # The classic 5-transaction grocery example (Tan/Steinbach/Kumar),
    # used here only as a TEACHING example - build a different dataset
    # for the students' own submission.
    transactions = [
        ["Bread", "Milk"],
        ["Bread", "Diaper", "Beer", "Eggs"],
        ["Milk", "Diaper", "Beer", "Cola"],
        ["Bread", "Milk", "Diaper", "Beer"],
        ["Bread", "Milk", "Diaper", "Cola"],
    ]

    min_support = 2
    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")
    frequent = apriori(transactions, min_support, verbose=True)

    print("\nAll frequent itemsets found by Apriori:")
    for iset, cnt in sorted(frequent.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
