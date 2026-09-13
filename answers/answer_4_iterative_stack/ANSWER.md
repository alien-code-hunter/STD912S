# STD912S -- Software Tools for Data Science

## First Assignment: FP-Growth Algorithm

**Student Name:** _______________________________
**Student Number:** _______________________________
**Date:** _______________________________

---

## Problem Statement

Consider a small grocery store transaction dataset. Each entry shows the
set of items purchased together by a customer. Apply the FP-Growth
algorithm to identify frequent itemsets (groups of items frequently
bought together), using a minimum support count of 2. Draw the FP-Tree
for the transactions, write a Python program for the implementation,
and show the manual calculations.

## Dataset

| Transaction | Items               |
| ----------- | ------------------- |
| T1          | Bread, Milk, Butter |
| T2          | Bread, Butter       |
| T3          | Bread, Milk         |
| T4          | Milk, Butter        |
| T5          | Bread               |

**Minimum support count:** 2

---

## Part 1: FP-Growth -- Manual Calculation

**Step 1 -- count every item (one database scan):**

| Item   | Count | Frequent (>= 2)? |
| ------ | ----- | ---------------- |
| Bread  | 4     | yes              |
| Butter | 3     | yes              |
| Milk   | 3     | yes              |

All three items clear the min_support = 2 cutoff, so all three stay in the tree.

**Step 2 -- fix the item order.** FP-Growth always inserts items into the
tree most-frequent-first: Bread (4) is the clear winner. Butter and Milk
are tied at 3 each. Ties are broken by which item appeared first in the
transaction data -- T1 lists "Bread, Milk, Butter", so Milk counts as
appearing before Butter. (A tie can be broken either way without
changing the final answer; only the tree's shape differs.) The order
used is **Bread, Milk, Butter**.

**Step 3 -- insert each transaction (second database scan)**, keeping
only frequent items and sorting them into that order:

| Transaction | Frequent items, in tree order | Path taken                                                 |
| ----------- | ----------------------------- | ---------------------------------------------------------- |
| T1          | Bread, Milk, Butter           | new: Bread(1)->Milk(1)->Butter(1)                          |
| T2          | Bread, Butter                 | reuses Bread; new branch Butter(1) off Bread (Milk absent) |
| T3          | Bread, Milk                   | reuses Bread->Milk, both counts +1                         |
| T4          | Milk, Butter                  | new: Milk(1)->Butter(1), a second root branch (no Bread)   |
| T5          | Bread                         | reuses Bread, count +1                                     |

**The FP-tree:**

```
Root
├── Bread:4
│   ├── Milk:2
│   │   └── Butter:1       (T1)
│   └── Butter:1            (T2)
└── Milk:1
    └── Butter:1            (T4)
```

**Drawn FP-tree:**

![FP-tree diagram](fptree.png)

Solid lines are parent-child edges. Dashed lines are the header table's
node-links -- every occurrence of the same item, chained together --
drawn here with the header table shown as a vertical stack of frames
per item (occurrence count = stack height) connecting to the tree nodes
they represent.

**Header table** (every node carrying each item, with its path from the root):

| Item   | Nodes (path -> count)                                       |
| ------ | ----------------------------------------------------------- |
| Bread  | (root) Bread:4                                              |
| Milk   | (Bread) Milk:2 ; (root) Milk:1                              |
| Butter | (Bread, Milk) Butter:1 ; (Bread) Butter:1 ; (Milk) Butter:1 |

**Step 4 -- mine the tree.** No more database scans from here -- every
frequent itemset comes from walking this tree. Process the least
frequent item first:

*Mine Milk (support 3):* its conditional pattern base is the prefix
paths above each Milk node: `{Bread}:2` (from the node under Bread) and
nothing from the root-level Milk node (it has no prefix). Only Bread
survives at count 2 -> conditional tree is just `Bread:2` ->
**{Bread, Milk} : 2**.

*Mine Butter (support 3):* conditional pattern base = `{Bread, Milk}:1`,
`{Bread}:1`, `{Milk}:1`. Counting across these: Bread appears twice,
Milk appears twice -- both frequent. Building the conditional tree from
them gives `Bread:2` (with `Milk:1` under it) plus a separate `Milk:1`
-- so mining that sub-tree gives **{Bread, Butter} : 2** and
**{Milk, Butter} : 2**.

*Mine Bread (support 4):* sits at the root with nothing above it to
combine with -> just **{Bread} : 4**.

---

## Part 2: Apriori -- Manual Calculation

Same dataset, same min_support = 2, a completely different method: grow
candidate itemsets one size at a time instead of building a tree.

**C1 -> L1** (scan 1 -- count every item, same counts as Step 1 above):

| Item   | Count | Frequent (>= 2)? |
| ------ | ----- | ---------------- |
| Bread  | 4     | yes              |
| Butter | 3     | yes              |
| Milk   | 3     | yes              |

**C2 -> L2** (scan 2 -- join L1 with itself, 3 possible pairs, count each):

| Pair          | Count      | Frequent? |
| ------------- | ---------- | --------- |
| Bread, Butter | 2 (T1, T2) | yes       |
| Bread, Milk   | 2 (T1, T3) | yes       |
| Butter, Milk  | 2 (T1, T4) | yes       |

All three pairs clear the threshold -> L2 = 3 pairs.

**C3 -> L3** (scan 3): only one candidate triple can be joined from L2 --
{Bread, Butter, Milk}. Prune check: its three 2-item subsets
(Bread-Butter, Bread-Milk, Butter-Milk) are all in L2, so it passes the
apriori-property prune and gets counted -- but it only actually occurs
together in **T1**, support count **1**, below the threshold of 2. L3 is
empty -> Apriori stops after 3 scans, having generated 3 + 3 + 1 = 7
candidates in total.

**Result: 3 + 3 = 6 frequent itemsets** -- exactly the same set FP-Growth
found in Part 1, reached by a different route.

---

## Part 3: Final Frequent Itemsets

| Itemset         | Support count |
| --------------- | ------------- |
| {Bread}         | 4             |
| {Butter}        | 3             |
| {Milk}          | 3             |
| {Bread, Butter} | 2             |
| {Bread, Milk}   | 2             |
| {Butter, Milk}  | 2             |

No 3-itemset is frequent: {Bread, Milk, Butter} only occurs together in
T1, support count 1, below the threshold of 2. Both algorithms were
implemented independently and produce identical results.

---

## Part 4: Python Implementation

`fpgrowth.py` avoids recursion in both building and mining the tree,
using explicit loops and a work-stack instead:

- **Building the tree:** inserting one transaction's items is naturally
  linear, so it is written as a plain loop walking down the tree one
  item at a time.
- **Mining the tree** (`mine_iterative()`): each conditional sub-problem
  (a header table plus the item prefix that led to it) is pushed onto an
  explicit stack, and a single loop keeps pulling work off it until
  none remains, instead of the function calling itself.

`apriori.py` is naturally iterative already -- the standard Apriori
algorithm is a single loop over itemset sizes, with no recursive call
in the first place.

To run:

```
python fpgrowth.py
python apriori.py
```

Each prints its own working (the tree, or L1/L2/L3) and the same 6
frequent itemsets derived by hand above.

---

## Conclusion

Both Apriori and FP-Growth were implemented from scratch in Python and
applied to the given dataset with a minimum support count of 2. Both
algorithms independently arrive at the same 6 frequent itemsets, which
confirms the correctness of both implementations. The FP-tree was
constructed by hand and verified against the program's output, and is
included both as a text diagram and as a rendered image
(`fptree.png`).

---

**Files submitted with this document:** `apriori.py`, `fpgrowth.py`,
`draw_tree.py`, `dataset.csv`, `fptree.png`.
