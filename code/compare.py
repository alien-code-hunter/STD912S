"""
Sanity check + the "performance metrics" part of the assignment.

Runs both from-scratch algorithms on the same transactions, proves
they find the exact same frequent itemsets, and prints the numbers
you need for the Apriori vs FP-Growth comparison table (DB scans and
candidates generated). Timing is included too, but on a 5-row toy
dataset it is not meaningful on its own -- see the note printed at
the bottom.
"""

import time
from apriori import apriori, get_frequent_1_itemsets, apriori_gen, count_candidates
from fpgrowth import fpgrowth

transactions = [
    ["Bread", "Milk"],
    ["Bread", "Diaper", "Beer", "Eggs"],
    ["Milk", "Diaper", "Beer", "Cola"],
    ["Bread", "Milk", "Diaper", "Beer"],
    ["Bread", "Milk", "Diaper", "Cola"],
]
min_support = 2


def apriori_with_stats(transactions, min_support):
    """Same as apriori() but also returns db_scans and candidates_generated,
    so we have real numbers instead of only the Big-O story."""
    all_frequent = {}
    scans, candidates_generated = 0, 0

    candidates_generated += len({item for t in transactions for item in t})  # raw C1
    Lk = get_frequent_1_itemsets(transactions, min_support)
    scans += 1
    k = 1
    while Lk:
        all_frequent.update(Lk)
        k += 1
        Ck = apriori_gen(Lk, k)
        if not Ck:
            break
        candidates_generated += len(Ck)
        Lk = count_candidates(transactions, Ck, min_support)
        scans += 1

    return all_frequent, scans, candidates_generated


t0 = time.perf_counter()
apriori_result, scans, candidates = apriori_with_stats(transactions, min_support)
t1 = time.perf_counter()
fpgrowth_result = fpgrowth(transactions, min_support)
t2 = time.perf_counter()

same = apriori_result == fpgrowth_result
print(f"Same frequent itemsets from both algorithms? {same}")
print(f"  Apriori   -> {len(apriori_result)} frequent itemsets, "
      f"{scans} DB scans, {candidates} candidates generated, "
      f"{(t1 - t0) * 1000:.3f} ms")
print(f"  FP-Growth -> {len(fpgrowth_result)} frequent itemsets, "
      f"2 DB scans, 0 candidates generated, "
      f"{(t2 - t1) * 1000:.3f} ms")

print(
    "\nNote: on a 5-row dataset both finish instantly and the ms figures\n"
    "are noise, not a real comparison. The metric that actually tells the\n"
    "story at this scale is DB SCANS and CANDIDATES GENERATED (printed\n"
    "above) -- those come straight from the algorithm design, not from the\n"
    "machine. The runtime gap only shows up once the dataset/dimensionality\n"
    "grows and Apriori's candidate explosion starts to bite."
)
