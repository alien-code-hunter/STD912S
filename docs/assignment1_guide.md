# Assignment 1 - Tutor's Guide 

Deadline in the brief: **15 Sept 2026**. Source: `STD912S FIRST PRACTICAL ASSIGNMENT AUG 2026.pdf`.

Everything below has been run and checked (`code/apriori.py`, `code/fpgrowth.py`,
`code/compare.py` all execute and agree). Use this document to prep, and use the
worked examples to *teach the method* - do not hand students this exact dataset
to submit (see "Integrity" below).

---

## 1. What the assignment actually asks for (6 deliverables)

| # | Requirement                                                           | What that means concretely                                                                                                             |
| - | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 1 | A small grocery transaction dataset                                   | 5–8 transactions, 5–8 distinct items. Each student invents their own.                                                                |
| 2 | Apply Apriori**and** FP-Growth, min support **count** = 2 | Note:*count*, not a percentage/fraction. This trips people up with libraries like `mlxtend`, which want a fraction.                |
| 3 | Draw the FP-Tree                                                      | A hand/diagram drawing of the actual tree structure + header table, not just the code output.                                          |
| 4 | Python program implementing both algorithms                           | Real code, not just calling a library.`mlxtend` (or similar) is fine as a *cross-check*, not as "the implementation."              |
| 5 | Manual calculations for both                                          | Show the C1→L1→C2→L2… steps for Apriori, and the tree-build + conditional-pattern-base steps for FP-Growth, by hand, with numbers. |
| 6 | Compare performance metrics                                           | Conceptual/quantitative comparison - DB scans, candidates generated, memory, scalability (see §5).                                   |

**Grading risk to flag with students up front:** items 3 and 5 are where marks are
usually lost - people run the code, get the right *answer*, but never show the
*working*. Spend more teaching time on the manual steps than on the code.

---

## 2. Integrity - read this before teaching

The course outline explicitly bans "syndication… by a group of students" and
"borrowing… another person's assignment." If everyone uses the same dataset,
every submission will produce identical numbers and trees - that reads as
copying even if it isn't.

**Rule for the class:** teach the method on *this* document's example dataset
(Bread/Milk/Diaper/Beer/Eggs/Cola). Each student then picks their **own** 5–8
items and builds their own transaction table before applying the method to it.
Takes 2 minutes, removes the whole problem.

---

## 3. The approach, in order

1. **Pick/construct the dataset.** Keep it small enough to do by hand: 5–8
   transactions, 5–8 items. Too few transactions and nothing interesting is
   frequent; too many and manual calculation becomes infeasible in an hour.
2. **Manual Apriori** - do this before writing any code. It's what builds the
   intuition FP-Growth needs, and it's a required deliverable anyway.
3. **Manual FP-Tree** - build the tree by hand from the *same* dataset, draw
   it, then hand-derive a couple of itemsets via conditional pattern bases so
   students see *why* it agrees with Apriori.
4. **Python implementation** - translate the by-hand steps directly into code
   (this repo's `code/apriori.py` / `code/fpgrowth.py` are exactly that
   translation - use them to teach from, live-trace them line by line).
5. **Cross-check** with `mlxtend` (`code/verify_with_mlxtend.py`) - if the
   from-scratch code and the library disagree, there's a bug to find.
6. **Performance metrics write-up** - pull the numbers straight out of
   `code/compare.py`'s output plus the conceptual points in §5.

---

## 4. Worked example (teaching dataset - do not let students submit this one)

```
T1: Bread, Milk
T2: Bread, Diaper, Beer, Eggs
T3: Milk, Diaper, Beer, Cola
T4: Bread, Milk, Diaper, Beer
T5: Bread, Milk, Diaper, Cola
```

`min_support count = 2` (out of 5 transactions).

### 4a. Manual Apriori

**C1 → L1** (scan 1 - count every item):

| Item   | Count | Frequent (≥2)? |
| ------ | ----- | --------------- |
| Bread  | 4     | ✅              |
| Milk   | 4     | ✅              |
| Diaper | 4     | ✅              |
| Beer   | 3     | ✅              |
| Eggs   | 1     | ❌ dropped      |
| Cola   | 2     | ✅              |

**C2 → L2** (scan 2 - join L1 with itself → 10 pairs, count each):

| Pair          | Count | Frequent? |
| ------------- | ----- | --------- |
| Bread–Milk   | 3     | ✅        |
| Bread–Diaper | 3     | ✅        |
| Bread–Beer   | 2     | ✅        |
| Bread–Cola   | 1     | ❌        |
| Milk–Diaper  | 3     | ✅        |
| Milk–Beer    | 2     | ✅        |
| Milk–Cola    | 2     | ✅        |
| Diaper–Beer  | 3     | ✅        |
| Diaper–Cola  | 2     | ✅        |
| Beer–Cola    | 1     | ❌        |

L2 = 8 pairs.

**C3 → L3** (scan 3): join L2 pairs, but first **prune** using the Apriori
property - a candidate triple is only worth counting if *all three* of its
pairs are already in L2. Because Bread–Cola and Beer–Cola are infrequent, any
triple containing both Cola and Bread, or both Cola and Beer, is pruned
*before* counting:

| Candidate triple    | All pairs in L2?            | Counted? | Count | Frequent? |
| ------------------- | --------------------------- | -------- | ----- | --------- |
| Bread, Milk, Diaper | yes                         | counted  | 2     | ✅        |
| Bread, Milk, Beer   | yes                         | counted  | 1     | ❌        |
| Bread, Diaper, Beer | yes                         | counted  | 2     | ✅        |
| Bread, Diaper, Cola | has Bread–Cola             | pruned   | -    | -        |
| Bread, Beer, Cola   | has Bread–Cola, Beer–Cola | pruned   | -    | -        |
| Milk, Diaper, Beer  | yes                         | counted  | 2     | ✅        |
| Milk, Diaper, Cola  | yes                         | counted  | 2     | ✅        |
| Milk, Beer, Cola    | has Beer–Cola              | pruned   | -    | -        |
| Diaper, Beer, Cola  | has Beer–Cola              | pruned   | -    | -        |

L3 = {Bread,Milk,Diaper}, {Bread,Diaper,Beer}, {Milk,Diaper,Beer}, {Milk,Diaper,Cola} - 4 triples, each count 2.

**C4:** every 4-item candidate you can join from L3 fails the prune step (its
required 3-item subsets aren't all in L3) - no candidates survive, so the
algorithm **stops after 3 scans**.

**Final answer:** 5 + 8 + 4 = **17 frequent itemsets**, found in **3 database scans**,
after generating **21 candidates total** (6 + 10 + 5 survived pruning into the count step).
This is exactly what `code/apriori.py` prints.

### 4b. Manual FP-Tree

**Pass 1** - reuse the L1 counts above, order items by descending frequency
(ties broken alphabetically so the order is unambiguous):

```
Bread(4), Diaper(4), Milk(4), Beer(3), Cola(2)
```

**Pass 2** - for each transaction, keep only frequent items, sort into that
order, insert into the tree from the root, reusing any branch that already
matches and incrementing its count:

```
T1 Bread,Milk           -> Bread,Milk
T2 Bread,Diaper,Beer     -> Bread,Diaper,Beer   (Eggs dropped)
T3 Diaper,Milk,Beer,Cola -> Diaper,Milk,Beer,Cola (Bread absent)
T4 Bread,Milk,Diaper,Beer -> Bread,Diaper,Milk,Beer
T5 Bread,Milk,Diaper,Cola -> Bread,Diaper,Milk,Cola
```

**The tree** (draw this on the board - boxes for nodes, one root at top,
counts inside each node):

```
Root
├── Bread:4
│   ├── Milk:1                (T1)
│   └── Diaper:3
│       ├── Beer:1            (T2)
│       └── Milk:2
│           ├── Beer:1        (T4)
│           └── Cola:1        (T5)
└── Diaper:1
    └── Milk:1
        └── Beer:1
            └── Cola:1        (T3)
```

**Header table** (draw as a side table, one dashed arrow per row pointing to
each node for that item, chained node-to-node):

| Item   | → nodes (in tree)                                                                                      |
| ------ | ------------------------------------------------------------------------------------------------------- |
| Bread  | Bread:4                                                                                                 |
| Diaper | Diaper:3 (under Bread) → Diaper:1 (root)                                                               |
| Milk   | Milk:1 (under Bread) → Milk:2 (under Bread→Diaper) → Milk:1 (under root→Diaper)                     |
| Beer   | Beer:1 (under Bread→Diaper) → Beer:1 (under Bread→Diaper→Milk) → Beer:1 (under root→Diaper→Milk) |
| Cola   | Cola:1 (under Bread→Diaper→Milk) → Cola:1 (under root→Diaper→Milk→Beer)                           |

**Mining by hand - two full worked traces** (do at least one of these live
with the class):

*Mining "Cola" (least frequent item first):*

- Its two nodes give conditional pattern base: `{Bread,Diaper,Milk}:1` and `{Diaper,Milk,Beer}:1`
- `{Cola}` support = 1+1 = **2** → frequent
- Build the conditional tree from those two paths: only Diaper(2) and Milk(2)
  survive min_support (Bread and Beer each only appear once) → a single path
  `Diaper:2 → Milk:2`
- A single-path conditional tree means: take every subset of that path and
  pair it with Cola →
  `{Diaper,Cola}:2`, `{Milk,Cola}:2`, `{Diaper,Milk,Cola}:2`

*Mining "Beer" (next least frequent):*

- Its three nodes give conditional pattern base: `{Bread,Diaper}:1`, `{Bread,Diaper,Milk}:1`, `{Diaper,Milk}:1`
- `{Beer}` support = 1+1+1 = **3** → frequent
- Conditional tree: Diaper(3) is common to all three; Bread(2) and Milk(2)
  survive too → tree is `Diaper:3` with two children `Bread:2` and (under
  Bread) `Milk:1`, plus a separate `Milk:1` directly under `Diaper` - i.e. NOT
  a single path this time, so recurse one level further on Milk, Bread, Diaper
  *within this sub-tree*:
  - Milk here has support 2 (one under Bread, one direct) → `{Milk,Beer}:2`;
    its own conditional base is `{Diaper}:2` → `{Diaper,Milk,Beer}:2`
  - Bread here has support 2 → `{Bread,Beer}:2`; its conditional base is
    `{Diaper}:2` → `{Diaper,Bread,Beer}:2`
  - Diaper here has support 3, nothing above it to combine with → `{Diaper,Beer}:3`

The same process applied to Milk, Diaper and Bread produces the rest -
`code/compare.py` proves the full result is identical to the Apriori answer
(17 itemsets, both algorithms agree). Showing students *one* itemset where the
two methods land on the same count (e.g. `{Diaper,Milk,Cola}:2` via both
routes) is a good "aha" moment.

---

## 5. Performance metrics - Apriori vs FP-Growth

Run `code/compare.py` for the real numbers on your dataset. On the teaching
example:

| Metric                       | Apriori                                                                                         | FP-Growth                                                                                                                                  |
| ---------------------------- | ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Database scans               | 3 (one per itemset size)                                                                        | 2 (build tree once, then mine in memory)                                                                                                   |
| Candidate itemsets generated | 21                                                                                              | 0                                                                                                                                          |
| Frequent itemsets found      | 17                                                                                              | 17 (identical set)                                                                                                                         |
| Core data structure          | Flat lists of candidate itemsets                                                                | Compressed prefix tree                                                                                                                     |
| Memory pattern               | Grows with number of candidates, can explode combinatorially                                    | Grows with number of*distinct prefixes*; shared prefixes cost nothing extra                                                              |
| How it scales                | Gets worse as itemsets get longer (join+prune blow-up) - the "candidate generation bottleneck" | Stays efficient as long as the tree stays compact (dense, correlated data compresses well; very sparse random data does not compress much) |
| Best case                    | Small data, short frequent itemsets, teaching/verifying by hand                                 | Larger/denser transaction data, long frequent itemsets                                                                                     |

**Have students write this comparison in their own words, citing the actual
counts from their own `compare.py` run** - not just recite the theory.

---

## 6. Code in this repo

- `code/apriori.py` - from-scratch Apriori, `python apriori.py` runs the
  teaching example with verbose L1/L2/L3 output.
- `code/fpgrowth.py` - from-scratch FP-Growth, prints the tree structure and
  the final frequent itemsets.
- `code/compare.py` - runs both, proves they agree, prints the DB-scan /
  candidate-count numbers for §5.
- `code/verify_with_mlxtend.py` - cross-check only. **Note the min_support
  unit difference**: mlxtend wants a *fraction* (`count / num_transactions`),
  the assignment gives a *count* - this is a real, common mistake, call it out
  explicitly.

Live-coding order for class: `apriori.py` top to bottom (it's ~80 lines and
maps 1:1 onto the manual C1→L1→C2→L2 steps) → `fpgrowth.py`'s tree-building
half only (skip live-coding the recursive mining function, it's dense - trace
through it with a debugger/print statements instead of typing it live) →
`compare.py` to tie it back to §5.

---

## 7. Common mistakes to warn students about

- Using **support as a percentage** somewhere and a **count** somewhere else
  in the same submission - the assignment specifies a count of 2.
- Forgetting the **Apriori pruning step** (checking that every subset of a
  candidate is frequent) and just brute-force counting every combination -
  works but loses marks (it's not "Apriori" without the prune step, and it's
  the whole point of the efficiency comparison in part 6 of the brief).
- Drawing the FP-tree from an **arbitrary item order** instead of the
  frequency-descending order - changes what the tree looks like and usually
  breaks the later manual mining steps.
- Quoting the **same dataset** as classmates (see §2).
- Treating `mlxtend`'s output as "the implementation" instead of a check.

---

## 8. Compressed teaching sequence for this assignment (given the tight deadline)

**Session A (≈1h):** Python needed to follow along - lists, `for`, `if`,
dicts, sets, `frozenset`, `itertools.combinations` - taught *by building the
Apriori C1→L1 counter live*, not as an abstract syntax tour. End with students
hand-computing L1/L2 for their own dataset.

**Session B (≈1h):** Manual Apriori to completion (L3, stopping condition) +
manual FP-tree construction and drawing, using §4 as the script. End with
students drawing their own tree.

**Session C (≈1h):** Translate both by-hand processes into the Python in
`code/`, run `compare.py`, write the performance-metrics section together.
Leave 15 minutes for individual questions on their own dataset.

If you only get 2 sessions before the 15th, merge A and B (Python is taught
*through* the manual Apriori walkthrough rather than as a separate warm-up).
