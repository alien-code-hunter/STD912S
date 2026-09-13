"""
Apriori algorithm -- OBJECT-ORIENTED implementation.

Companion to fpgrowth.py in this same folder: same dataset, same
min_support, same OOP style (a class owning the whole run, methods
instead of free functions), so the two are easy to compare side by
side. Apriori finds the same frequent itemsets a completely different
way: instead of compressing the data into one tree, it repeatedly
generates candidate itemsets one size at a time and re-scans the
transaction list to count each one.

  AprioriModel.run(transactions) does, level by level:
    1. Count every single item (1 database scan) -> L1 (frequent
       1-itemsets).
    2. Join L(k-1) with itself to build candidate k-itemsets, but
       first PRUNE: a candidate is only worth counting if every one
       of its (k-1)-item subsets is already frequent (the "apriori
       property" -- a superset of an infrequent set can never be
       frequent, so don't even bother counting it).
    3. Scan the database again, count the survivors, keep >= min_support
       -> Lk.
    4. Repeat until a level comes back empty.
"""

# csv/os are only needed for load_transactions() (reading the dataset
# file from disk) -- nothing to do with the algorithm itself.
import csv
import os

# `combinations` generates every way to choose r items out of an
# iterable, ignoring order. We use it below to list every (k-1)-item
# subset of a candidate k-itemset, which is exactly what the
# apriori-property prune step needs to check. 
from itertools import combinations


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated.

    Returns a plain list of lists, e.g.
        [["Bread", "Milk", "Butter"], ["Bread", "Butter"], ...]
    This is the only place the file format is dealt with -- everything
    below this function just works with plain Python lists of strings.
    """
    transactions = []
    # csv.reader handles the comma-splitting and quoting for us; we
    # still strip whitespace ourselves in case the CSV has stray
    # spaces after a comma (e.g. "Bread, Milk").
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            # Drop empty strings (a blank trailing cell, a blank line)
            # and surrounding whitespace on every item.
            row = [item.strip() for item in row if item.strip()]
            if row:  # skip fully blank rows entirely
                transactions.append(row)
    return transactions


class AprioriModel:
    """Owns one Apriori run: knows the transactions and min_support, and
    exposes the level-by-level process as methods.

    Why a class here (matching fpgrowth.py's FPTree class in this same
    folder): a single Apriori run has several pieces of state that need
    to be shared across steps -- the transactions themselves, the
    min_support threshold, a running count of how many database scans
    have happened, and the results found so far. Bundling all of that
    into `self` (instance attributes) avoids having to thread five
    separate arguments through every function call, the way a purely
    functional version (see answer_2_dict_based/apriori.py) has to.
    """

    def __init__(self, transactions, min_support):
        # The raw data this run will mine, and the threshold an
        # itemset's count must clear to be called "frequent".
        self.transactions = transactions
        self.min_support = min_support

        # --- bookkeeping, purely for reporting/teaching purposes ---
        # `scans` counts how many times we've had to walk the FULL
        # transaction list -- this is the number Apriori is criticised
        # for: one scan per itemset size, unlike FP-Growth's fixed 2.
        self.scans = 0
        # `candidates_generated` counts every itemset we ever bothered
        # to count support for (after pruning) -- this is the other
        # number used to compare Apriori against FP-Growth (which
        # generates 0 candidates, since it never guesses combinations
        # up front).
        self.candidates_generated = 0

        # --- results, filled in once run() has been called ---
        # `levels` keeps L1, L2, L3, ... separately, so you can print
        # "L2 has these 3 itemsets" the way the manual calculation in
        # ANSWER.md does.
        self.levels = {}          # k -> {frozenset(itemset): count}
        # `all_frequent` is just every level merged into one dict --
        # the actual "final answer" to the assignment.
        self.all_frequent = {}    # union of every level, once run() finishes

    # ---- level 1 --------------------------------------------------------
    # L1 is special: there's nothing to "join" yet, you just count how
    # many transactions contain each single item.

    def count_single_items(self):
        """One database scan: count every distinct item across every
        transaction, then keep only the ones that meet min_support.
        This produces L1, the frequent 1-itemsets."""
        counts = {}
        for t in self.transactions:
            for item in t:
                # Wrap each item name in a frozenset so that, from here
                # on, EVERY itemset in this whole file -- whether it
                # has 1 item or 5 -- is represented the same way: a
                # frozenset of item names. That uniformity is what lets
                # join/prune/count treat itemsets of any size the same.
                key = frozenset([item])
                counts[key] = counts.get(key, 0) + 1

        # This loop over `self.transactions` above IS the database
        # scan, so count it once here.
        self.scans += 1
        # Every distinct item we saw was a "candidate" 1-itemset, even
        # the ones we're about to throw away below -- that's why this
        # line comes before the filtering, not after.
        self.candidates_generated += len(counts)

        # Keep only the itemsets whose count reaches min_support --
        # this dict comprehension IS the "prune the infrequent ones"
        # step for level 1.
        return {iset: c for iset, c in counts.items() if c >= self.min_support}

    # ---- level k (k >= 2) ------------------------------------------------

    def generate_candidates(self, prev_level, k):
        """Join step + prune step, producing the candidate k-itemsets
        that are actually worth counting. `prev_level` is L(k-1), a
        dict of {frozenset: count} -- we only need its KEYS (the
        itemsets), the counts from the previous level aren't used here.
        """
        prev_itemsets = list(prev_level.keys())

        # --- JOIN STEP ---
        # Take every PAIR of (k-1)-itemsets from the previous level and
        # union them together. If the union has exactly k items, that
        # means the two (k-1)-itemsets shared (k-2) items in common --
        # e.g. two 2-itemsets {Bread,Milk} and {Bread,Butter} share
        # {Bread}, so their union {Bread,Milk,Butter} is a valid
        # 3-itemset candidate. Using a `set` (not a list) for
        # `candidates` automatically de-duplicates identical unions
        # produced by different pairs.
        joined = set()
        for i in range(len(prev_itemsets)):
            for j in range(i + 1, len(prev_itemsets)):  # j > i avoids pairing an itemset with itself or re-checking the same pair twice
                union = prev_itemsets[i] | prev_itemsets[j]  # frozenset union operator
                if len(union) == k:
                    joined.add(union)

        # --- PRUNE STEP (the "apriori property") ---
        # A k-itemset can only be frequent if ALL of its (k-1)-item
        # subsets are frequent too (if even one subset is infrequent,
        # the bigger set can't possibly occur more often than that
        # subset does, so it can't clear min_support either). Checking
        # this BEFORE spending a database scan counting the candidate
        # is the entire efficiency idea behind Apriori -- it avoids
        # wasting a count on something doomed to fail.
        survivors = set()
        for candidate in joined:
            # combinations(candidate, k - 1) lists every way to drop
            # exactly one item from `candidate` -- i.e. every one of
            # its (k-1)-item subsets.
            subsets = combinations(candidate, k - 1)
            # `all(...)` short-circuits: as soon as one subset is
            # missing from prev_level (meaning it wasn't frequent),
            # this candidate is rejected immediately.
            if all(frozenset(s) in prev_level for s in subsets):
                survivors.add(candidate)
        return survivors

    def count_candidates(self, candidates):
        """The second half of one level: scan the WHOLE transaction
        list once, and for every candidate itemset that survived
        pruning, count how many transactions contain it. This is the
        expensive step Apriori has to repeat once per itemset size --
        the thing FP-Growth avoids entirely."""
        # Start every candidate's count at 0 up front, so we can just
        # increment as we scan rather than checking "have we seen this
        # one yet" each time.
        counts = {c: 0 for c in candidates}

        for t in self.transactions:
            t_set = set(t)  # convert this transaction to a set once, so `issubset` checks below are fast
            for c in candidates:
                # A candidate itemset "occurs in" this transaction if
                # every item in the candidate is also in the
                # transaction -- exactly what issubset() checks.
                if c.issubset(t_set):
                    counts[c] += 1

        # The loop over self.transactions just above is exactly one
        # more full database scan.
        self.scans += 1
        # Every candidate passed in here got counted, whether or not
        # it turns out to be frequent -- that's the "candidates
        # generated" total this run report at the end.
        self.candidates_generated += len(candidates)

        # Finally, keep only the itemsets that actually met
        # min_support -- this IS level Lk.
        return {c: cnt for c, cnt in counts.items() if cnt >= self.min_support}

    # ---- the whole run -----------------------------------------------------

    def run(self):
        """Runs every level until no new frequent itemsets are found,
        and returns the union of all of them (self.all_frequent).

        This is the "outer loop" that ties count_single_items(),
        generate_candidates() and count_candidates() together -- it's
        deliberately short, because all the real work happens in the
        three methods above; this just sequences them.
        """
        k = 1
        # Level 1 is handled specially (see count_single_items above) --
        # there's no "join" possible until you already have at least
        # one level to join from.
        level = self.count_single_items()

        # Keep growing itemset sizes for as long as the PREVIOUS level
        # produced something to build on. The very first time a level
        # comes back empty (either because no candidates survived
        # pruning, or none of the survivors met min_support), the loop
        # stops -- that's Apriori's natural termination condition.
        while level:
            # Record this level (L1, then L2, then L3, ...) both in the
            # per-size dict (for printing "L2 has these itemsets") and
            # merged into the overall running result.
            self.levels[k] = level
            self.all_frequent.update(level)

            k += 1  # we're about to try building the NEXT size up
            candidates = self.generate_candidates(level, k)
            if not candidates:
                # Every candidate got pruned before we even had a
                # chance to count it -- nothing left to scan for, so
                # we're done. (This also means we save a database scan
                # we'd otherwise have wasted counting itemsets we
                # already knew couldn't be frequent.)
                break

            # Candidates survived pruning -- actually go count them
            # against the data. Whatever comes back becomes `level`,
            # and the `while level:` check at the top decides whether
            # to keep going.
            level = self.count_candidates(candidates)

        return self.all_frequent


# This block only runs when you execute `python apriori.py` directly
# (not when this file is imported by something else, e.g. a test or
# draw_tree.py) -- the standard Python idiom for "only run this as a
# script, not as a library".
if __name__ == "__main__":
    # Load the exact dataset given in the assignment brief from the
    # dataset.csv sitting next to this file.
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    # Build one AprioriModel for this dataset/threshold and run the
    # whole level-by-level algorithm in one call.
    model = AprioriModel(transactions, min_support)
    result = model.run()

    # Print each level (L1, L2, ...) on its own, sorted alphabetically
    # within a level purely so the output is deterministic and easy to
    # read/compare run to run.
    for k, level in model.levels.items():
        print(f"L{k} ({len(level)} itemsets):")
        for iset, cnt in sorted(level.items(), key=lambda x: sorted(x[0])):
            print(f"  {set(iset)} : {cnt}")

    # These two numbers are exactly what the ANSWER.md "manual
    # calculation" and "performance" sections quote -- printed here so
    # running the code reproduces the same figures written by hand.
    print(f"\nTotal DB scans: {model.scans}")
    print(f"Total candidates generated: {model.candidates_generated}")

    # Finally, the flattened final answer: every frequent itemset of
    # every size, sorted by size then alphabetically so it lines up
    # with the table in ANSWER.md.
    print("\nAll frequent itemsets found by Apriori (OOP implementation):")
    for iset, cnt in sorted(result.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
