"""
Apriori algorithm -- ITERATIVE implementation.

Companion to fpgrowth.py in this same folder. Worth noting up front: the
"eliminate recursion with an explicit stack" theme that matters for
fpgrowth.py in this folder doesn't really apply here, because the
*standard* Apriori algorithm is already iterative/level-wise by
construction -- there is no recursive call anywhere in a normal Apriori
implementation to begin with (it's a `while` loop over itemset sizes,
not a function that calls itself). So this file is iterative for the
same reason fpgrowth.py had to be deliberately rewritten to be: to keep
every file in this folder consistent in style, not because there was
recursion here to remove.

  1. Count every single item (1 database scan) -> L1.
  2. Join L(k-1) with itself to build candidate k-itemsets, but first
     PRUNE: a candidate is only worth counting if every one of its
     (k-1)-item subsets is already frequent (the "apriori property").
  3. Scan the database again, count the survivors, keep >= min_support
     -> Lk.
  4. Repeat (the `while level:` loop below) until a level comes back
     empty.
"""

# csv/os are only needed for load_transactions() (reading dataset.csv
# from disk) -- nothing to do with the algorithm itself.
import csv
import os

# `combinations` lists every way to choose r items out of an iterable,
# ignoring order -- used below to enumerate a candidate's (k-1)-item
# subsets for the prune step.
from itertools import combinations


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated.

    Returns a plain list of lists, e.g.
        [["Bread", "Milk", "Butter"], ["Bread", "Butter"], ...]
    """
    transactions = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            row = [item.strip() for item in row if item.strip()]
            if row:
                transactions.append(row)
    return transactions


def count_single_items(transactions, min_support, stats):
    """L1 step: one database scan counting every distinct item, then
    keep only items meeting min_support.

    `stats` is a plain dict {"scans": int, "candidates_generated": int}
    shared across every step of this run (created once in apriori()
    below, passed into each helper) -- a plain-dict stand-in for what
    the OOP answer keeps as instance attributes."""
    counts = {}
    for t in transactions:
        for item in t:
            # Wrap the item name in a frozenset so every itemset in
            # this file -- 1 item or 5 -- is represented the same way.
            key = frozenset([item])
            counts[key] = counts.get(key, 0) + 1

    stats["scans"] += 1                       # the loop above IS the database scan
    stats["candidates_generated"] += len(counts)   # every distinct item seen was a candidate 1-itemset

    return {iset: c for iset, c in counts.items() if c >= min_support}


def generate_candidates(prev_level, k):
    """Join step + prune step. `prev_level` is L(k-1), a dict of
    {frozenset: count}. Both steps are plain loops -- nothing here
    was ever recursive, in this implementation or the standard
    textbook one."""
    prev_itemsets = list(prev_level.keys())

    # --- JOIN STEP ---
    # Union every PAIR of (k-1)-itemsets. A union with exactly k items
    # means the two source itemsets shared (k-2) items in common --
    # e.g. {Bread,Milk} + {Bread,Butter} share {Bread}, giving the
    # valid 3-item candidate {Bread,Milk,Butter}. `joined` is a set so
    # duplicate unions from different pairs collapse automatically.
    joined = set()
    for i in range(len(prev_itemsets)):
        for j in range(i + 1, len(prev_itemsets)):  # j > i: never pair an itemset with itself or recheck the same pair twice
            union = prev_itemsets[i] | prev_itemsets[j]
            if len(union) == k:
                joined.add(union)

    # --- PRUNE STEP (the "apriori property") ---
    # A k-itemset can only be frequent if EVERY one of its (k-1)-item
    # subsets is already frequent -- checked here so a database scan
    # is never wasted counting something doomed to fail.
    survivors = set()
    for candidate in joined:
        subsets = combinations(candidate, k - 1)   # every way to drop exactly one item from `candidate`
        if all(frozenset(s) in prev_level for s in subsets):
            survivors.add(candidate)
    return survivors


def count_candidates(transactions, candidates, min_support, stats):
    """Scan the whole transaction list once, counting how many
    transactions contain each surviving candidate itemset."""
    counts = {c: 0 for c in candidates}
    for t in transactions:
        t_set = set(t)   # convert once per transaction so issubset() checks below are fast
        for c in candidates:
            if c.issubset(t_set):
                counts[c] += 1

    stats["scans"] += 1                             # this loop is exactly one more full database scan
    stats["candidates_generated"] += len(candidates)  # every candidate here got counted, frequent or not

    return {c: cnt for c, cnt in counts.items() if cnt >= min_support}


def apriori(transactions, min_support):
    """The whole run, as one `while` loop over itemset sizes -- this IS
    the iterative structure; there's no recursive equivalent being
    avoided here the way there is in fpgrowth.py's mine_iterative().

    Returns (all_frequent, levels, stats):
      - all_frequent: {frozenset: count} for every frequent itemset of
        every size -- the final answer.
      - levels: {k: {frozenset: count}}, so L1, L2, ... can be printed
        separately, matching ANSWER.md's manual calculation.
      - stats: {"scans": ..., "candidates_generated": ...} for the
        performance numbers.
    """
    stats = {"scans": 0, "candidates_generated": 0}
    levels = {}
    all_frequent = {}

    k = 1
    # Level 1 is handled specially -- nothing to "join" until there's
    # already at least one level to build on.
    level = count_single_items(transactions, min_support, stats)

    # Keep growing itemset sizes for as long as the PREVIOUS level
    # produced something. Stops the first time a level comes back
    # empty (nothing survived pruning, or nothing met min_support) --
    # a plain loop condition, nothing recursive to unwind.
    while level:
        levels[k] = level
        all_frequent.update(level)

        k += 1  # about to try the next size up
        candidates = generate_candidates(level, k)
        if not candidates:
            # Everything pruned before we'd even count it -- stop here
            # (and skip a wasted database scan).
            break
        level = count_candidates(transactions, candidates, min_support, stats)

    return all_frequent, levels, stats


# Only runs when this file is executed directly (`python apriori.py`),
# not when imported elsewhere.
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
    print("\nAll frequent itemsets found by Apriori (iterative implementation):")
    for iset, cnt in sorted(result.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
