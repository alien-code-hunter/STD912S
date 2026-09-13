"""
Apriori algorithm -- PANDAS-ASSISTED implementation.

Companion to fpgrowth.py in this same folder: same dataset, same
min_support, same idea of leaning on pandas for the counting/bookkeeping
steps while the actual algorithm logic (candidate generation, the
apriori-property prune, the level-by-level loop) stays hand-written --
handing the whole algorithm to a library (e.g.
`mlxtend.frequent_patterns.apriori`) would just be using someone else's
implementation instead of writing one.

  1. Count every single item (1 database scan) -> L1. This step really
     is just "count rows in a table", so pandas' Series.value_counts()
     does it instead of a hand-rolled Counter.
  2. Join L(k-1) with itself to build candidate k-itemsets, but first
     PRUNE: a candidate is only worth counting if every one of its
     (k-1)-item subsets is already frequent (the "apriori property").
  3. Scan the database again, count the survivors, keep >= min_support
     -> Lk.
  4. Repeat until a level comes back empty.

Requires: pandas (`pip install pandas`).
"""

# csv/os are only needed for load_transactions() (reading dataset.csv
# from disk) -- nothing to do with the algorithm itself.
import csv
import os

# `combinations` lists every way to choose r items out of an iterable,
# ignoring order -- used below to enumerate every (k-1)-item subset of
# a candidate k-itemset for the prune step.
from itertools import combinations

# The one external dependency this file has that the other three
# answers don't: pandas is used for the counting/aggregation steps,
# never for the actual candidate-generation/prune/scan logic.
import pandas as pd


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
    """L1 step: count every distinct item using a pandas Series instead
    of a hand-rolled dict/Counter -- this really is just "count rows in
    a table", which is exactly what .value_counts() is for.

    `stats` is a plain dict {"scans": int, "candidates_generated": int}
    shared across every step of this run (created once by apriori()
    below and passed into each helper), the same role `self` plays in
    the OOP answer.
    """
    # Flatten every transaction into one long list of item names, one
    # entry per (transaction, item) pair -- e.g. transactions
    # [["Bread","Milk"], ["Bread"]] become the flat list
    # ["Bread", "Milk", "Bread"].
    all_items = pd.Series([item for t in transactions for item in t])

    # .value_counts() does the counting: for each distinct value in the
    # Series, how many times does it appear. This one line replaces the
    # manual `counts[item] = counts.get(item, 0) + 1` loop the other
    # three answers write by hand.
    counts = all_items.value_counts()

    # Flattening every transaction into `all_items` above IS the
    # database scan.
    stats["scans"] += 1
    # Every distinct item seen was a "candidate" 1-itemset, even the
    # ones about to be dropped below.
    stats["candidates_generated"] += len(counts)

    # Keep only items meeting min_support, and re-wrap each item name
    # in a frozenset so it matches the {frozenset: count} shape used
    # for every other level (L2, L3, ...) below -- pandas' counts
    # Series only knows about plain item names, not itemsets.
    return {frozenset([item]): int(c) for item, c in counts.items() if c >= min_support}


def generate_candidates(prev_level, k):
    """Join step + prune step. `prev_level` is L(k-1), a dict of
    {frozenset: count} -- only its keys (the itemsets) matter here.
    Plain Python, not pandas: joining and pruning itemsets is set
    logic, not tabular counting, so there's nothing for pandas to help
    with in this particular step."""
    prev_itemsets = list(prev_level.keys())

    # --- JOIN STEP ---
    # Union every PAIR of (k-1)-itemsets from the previous level. A
    # union with exactly k items means the two source itemsets shared
    # (k-2) items in common -- e.g. {Bread,Milk} + {Bread,Butter} share
    # {Bread}, giving the valid 3-item candidate {Bread,Milk,Butter}.
    joined = set()
    for i in range(len(prev_itemsets)):
        for j in range(i + 1, len(prev_itemsets)):  # j > i: never pair an itemset with itself or recheck the same pair twice
            union = prev_itemsets[i] | prev_itemsets[j]
            if len(union) == k:
                joined.add(union)

    # --- PRUNE STEP (the "apriori property") ---
    # A k-itemset can only be frequent if EVERY one of its (k-1)-item
    # subsets is already frequent -- checked here so we never waste a
    # database scan counting something doomed to fail.
    survivors = set()
    for candidate in joined:
        subsets = combinations(candidate, k - 1)
        if all(frozenset(s) in prev_level for s in subsets):
            survivors.add(candidate)
    return survivors


def count_candidates(transactions, candidates, min_support, stats):
    """Counting a fixed list of candidate itemsets against the
    transactions is naturally expressed as a pandas apply over rows:
    one row per transaction, one boolean check per candidate."""
    # Put every transaction into a one-column DataFrame, each cell a
    # Python set (so `.issubset()` below is fast and simple).
    df = pd.DataFrame({"transaction": [set(t) for t in transactions]})

    counts = {}
    for candidate in candidates:
        # For this one candidate, check EVERY row (transaction) at
        # once: `.apply(...)` runs the lambda once per row, producing
        # a column of True/False; `.sum()` on a boolean column counts
        # how many Trues there are -- i.e. how many transactions
        # contain this candidate. This replaces the explicit
        # `for t in transactions: if candidate.issubset(t): ...` loop
        # the other three answers write by hand.
        counts[candidate] = int(df["transaction"].apply(lambda t: candidate.issubset(t)).sum())

    # Scanning `df` once per candidate above is still, in total, one
    # more full pass over the transaction list.
    stats["scans"] += 1
    stats["candidates_generated"] += len(candidates)

    # Keep only what actually met min_support -- this IS level Lk.
    return {c: cnt for c, cnt in counts.items() if cnt >= min_support}


def apriori(transactions, min_support):
    """Runs the whole algorithm level by level. Returns
    (all_frequent, levels, stats) -- see the docstrings on
    count_single_items()/count_candidates() for what `stats` holds.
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
    # empty (nothing survived pruning, or nothing met min_support).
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


def result_to_dataframe(result):
    """Present the final frequent itemsets as a tidy pandas DataFrame,
    same touch as fpgrowth.py's results_to_dataframe() -- closer to how
    you'd actually want to report this in a data-science context than a
    raw {frozenset: count} dict."""
    rows = [
        {"itemset": ", ".join(sorted(iset)), "size": len(iset), "support": support}
        for iset, support in result.items()
    ]
    df = pd.DataFrame(rows)
    # Sort by itemset size, then alphabetically within a size, so the
    # printed table lines up with ANSWER.md's final-itemsets table.
    return df.sort_values(by=["size", "itemset"]).reset_index(drop=True)


# Only runs when this file is executed directly (`python apriori.py`),
# not when imported elsewhere.
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    result, levels, stats = apriori(transactions, min_support)

    # Print each level (L1, L2, ...) on its own, sorted alphabetically
    # within a level for a deterministic, readable order.
    for k, level in levels.items():
        print(f"L{k} ({len(level)} itemsets):")
        for iset, cnt in sorted(level.items(), key=lambda x: sorted(x[0])):
            print(f"  {set(iset)} : {cnt}")

    # These two numbers are exactly what ANSWER.md's manual-calculation
    # and performance sections quote.
    print(f"\nTotal DB scans: {stats['scans']}")
    print(f"Total candidates generated: {stats['candidates_generated']}")

    # The flattened final answer, as a DataFrame this time.
    print("\nAll frequent itemsets found by Apriori (pandas-assisted implementation):")
    print(result_to_dataframe(result).to_string(index=False))
