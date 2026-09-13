"""
Apriori algorithm -- DICTIONARY-BASED / no-classes implementation.

Companion to fpgrowth.py in this same folder: same dataset, same
min_support, same "no custom classes" style -- plain functions and
built-in containers (dicts, sets, frozensets) only. Apriori doesn't
actually need a tree, so there's no dict-vs-object node choice to make
the way there is for FP-Growth; the "no classes" theme here just means
everything is a free function operating on plain dicts/sets.

Finds the same frequent itemsets FP-Growth does, a completely different
way: instead of compressing the data into one tree, it repeatedly
generates candidate itemsets one size at a time and re-scans the
transaction list to count each one.

  1. Count every single item (1 database scan) -> L1.
  2. Join L(k-1) with itself to build candidate k-itemsets, but first
     PRUNE: a candidate is only worth counting if every one of its
     (k-1)-item subsets is already frequent (the "apriori property").
  3. Scan the database again, count the survivors, keep >= min_support
     -> Lk.
  4. Repeat until a level comes back empty.
"""

# csv/os are only needed for load_transactions() (reading dataset.csv
# from disk) -- nothing to do with the algorithm itself.
import csv
import os

# `combinations` generates every way to choose r items out of an
# iterable, ignoring order. Used below to list every (k-1)-item subset
# of a candidate k-itemset -- exactly what the prune step needs.
from itertools import combinations


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated.

    Returns a plain list of lists, e.g.
        [["Bread", "Milk", "Butter"], ["Bread", "Butter"], ...]
    """
    transactions = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            # Strip whitespace and drop empty cells (a trailing comma,
            # stray spaces after a comma, etc.)
            row = [item.strip() for item in row if item.strip()]
            if row:
                transactions.append(row)
    return transactions


def count_single_items(transactions, min_support, stats):
    """L1 step: one database scan counting every distinct item across
    every transaction, then keep only the items meeting min_support.

    `stats` is a plain dict {"scans": int, "candidates_generated": int}
    that the caller creates once and passes into every step of this
    run, so every function can update the same shared counters without
    needing a class instance to hold them on `self` the way the OOP
    answer does.
    """
    counts = {}
    for t in transactions:
        for item in t:
            # Wrap each item name in a frozenset so every itemset in
            # this file -- 1 item or 5 -- is represented the exact same
            # way: a frozenset of item names.
            key = frozenset([item])
            counts[key] = counts.get(key, 0) + 1

    # The loop above IS the database scan -- record it.
    stats["scans"] += 1
    # Every distinct item seen was a "candidate" 1-itemset, even the
    # ones about to be dropped below.
    stats["candidates_generated"] += len(counts)

    # Keep only the itemsets whose count reaches min_support.
    return {iset: c for iset, c in counts.items() if c >= min_support}


def generate_candidates(prev_level, k):
    """Join step + prune step. `prev_level` is L(k-1), a dict of
    {frozenset: count} -- only its keys (the itemsets) matter here."""
    prev_itemsets = list(prev_level.keys())

    # --- JOIN STEP ---
    # Union every PAIR of (k-1)-itemsets from the previous level. If
    # the union has exactly k items, the two source itemsets shared
    # (k-2) items in common -- e.g. {Bread,Milk} + {Bread,Butter} share
    # {Bread}, giving the valid 3-item candidate {Bread,Milk,Butter}.
    # `joined` is a set so identical unions from different pairs
    # automatically collapse into one entry.
    joined = set()
    for i in range(len(prev_itemsets)):
        for j in range(i + 1, len(prev_itemsets)):  # j > i: never pair an itemset with itself, never check the same pair twice
            union = prev_itemsets[i] | prev_itemsets[j]  # frozenset union
            if len(union) == k:
                joined.add(union)

    # --- PRUNE STEP (the "apriori property") ---
    # A k-itemset can only be frequent if EVERY one of its (k-1)-item
    # subsets is already frequent -- checking this before spending a
    # database scan on it is the whole efficiency idea behind Apriori.
    survivors = set()
    for candidate in joined:
        subsets = combinations(candidate, k - 1)   # every way to drop exactly one item from `candidate`
        if all(frozenset(s) in prev_level for s in subsets):
            survivors.add(candidate)
    return survivors


def count_candidates(transactions, candidates, min_support, stats):
    """Scan the whole transaction list once, counting how many
    transactions contain each surviving candidate itemset."""
    counts = {c: 0 for c in candidates}   # start every candidate at 0
    for t in transactions:
        t_set = set(t)   # convert once per transaction so issubset() checks below are fast
        for c in candidates:
            if c.issubset(t_set):
                counts[c] += 1

    stats["scans"] += 1                              # this loop is exactly one more full database scan
    stats["candidates_generated"] += len(candidates)  # every candidate here got counted, frequent or not

    # Keep only what actually met min_support -- this IS level Lk.
    return {c: cnt for c, cnt in counts.items() if cnt >= min_support}


def apriori(transactions, min_support):
    """Runs the whole algorithm level by level. Returns
    (all_frequent, levels, stats):
      - all_frequent: {frozenset: count} for every frequent itemset of
        every size -- the actual "final answer".
      - levels: {k: {frozenset: count}} so L1, L2, ... can be printed
        separately, matching the manual calculation in ANSWER.md.
      - stats: {"scans": ..., "candidates_generated": ...} for the
        performance numbers.
    """
    # A single plain dict standing in for what the OOP answer keeps as
    # instance attributes (self.scans, self.candidates_generated) --
    # passed into every helper function so they can all update it.
    stats = {"scans": 0, "candidates_generated": 0}
    levels = {}
    all_frequent = {}

    k = 1
    # Level 1 is handled specially -- there's nothing to "join" until
    # there's already at least one level to build on.
    level = count_single_items(transactions, min_support, stats)

    # Keep growing itemset sizes for as long as the PREVIOUS level
    # produced something. The loop stops the first time a level comes
    # back empty -- either no candidates survived pruning, or none of
    # the survivors met min_support.
    while level:
        levels[k] = level
        all_frequent.update(level)

        k += 1  # about to try the next size up
        candidates = generate_candidates(level, k)
        if not candidates:
            # Everything was pruned before we'd even count it --
            # nothing left to scan for, so stop (and skip a wasted
            # database scan).
            break
        level = count_candidates(transactions, candidates, min_support, stats)

    return all_frequent, levels, stats


# Only runs when this file is executed directly (`python apriori.py`),
# not when it's imported elsewhere.
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    result, levels, stats = apriori(transactions, min_support)

    # Print each level (L1, L2, ...) on its own, sorted alphabetically
    # within a level so the output is deterministic and easy to read.
    for k, level in levels.items():
        print(f"L{k} ({len(level)} itemsets):")
        for iset, cnt in sorted(level.items(), key=lambda x: sorted(x[0])):
            print(f"  {set(iset)} : {cnt}")

    # These two numbers are exactly what ANSWER.md's manual-calculation
    # and performance sections quote.
    print(f"\nTotal DB scans: {stats['scans']}")
    print(f"Total candidates generated: {stats['candidates_generated']}")

    # The flattened final answer: every frequent itemset of every
    # size, sorted by size then alphabetically.
    print("\nAll frequent itemsets found by Apriori (dictionary-based implementation):")
    for iset, cnt in sorted(result.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
