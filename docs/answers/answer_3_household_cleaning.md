# Assignment 1 -- Answer: Household Cleaning Aisle

Basket data from the household-cleaning aisle.

**Items:** Soap, Detergent, Sponge, Bleach, Gloves, PaperTowel
**Transactions:** 6
**Minimum support count:** 2

```
T1: Soap, Detergent
T2: Detergent, Sponge, Gloves
T3: Soap, Bleach, Gloves
T4: Detergent, Sponge, PaperTowel
T5: Soap, Detergent, Sponge, Gloves
T6: Detergent, Sponge, Gloves, PaperTowel
```

---

## Part 1 -- Apriori (manual calculation)

**C1 -> L1** (scan 1 -- count every single item):

| Item | Count | Frequent (>= 2)? |
|---|---|---|
| Detergent | 5 | yes |
| Gloves | 4 | yes |
| Sponge | 4 | yes |
| Soap | 3 | yes |
| PaperTowel | 2 | yes |
| Bleach | 1 | no (dropped) |

**C2 -> L2** (scan 2):

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Detergent, Sponge | 4 | yes |
| Detergent, Gloves | 3 | yes |
| Gloves, Sponge | 3 | yes |
| Detergent, PaperTowel | 2 | yes |
| Detergent, Soap | 2 | yes |
| Gloves, Soap | 2 | yes |
| PaperTowel, Sponge | 2 | yes |
| Gloves, PaperTowel | 1 | no |
| Soap, Sponge | 1 | no |
| PaperTowel, Soap | 0 | no |

**C3 -> L3** (scan 3):

First, prune: a candidate 3-itemset only gets counted if *every* one of its 2-item subsets was already frequent in L2. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Detergent, Gloves, PaperTowel | {Gloves, PaperTowel} |
| Detergent, PaperTowel, Soap | {PaperTowel, Soap} |
| Detergent, Soap, Sponge | {Soap, Sponge} |
| Gloves, PaperTowel, Sponge | {Gloves, PaperTowel} |
| Gloves, Soap, Sponge | {Soap, Sponge} |

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Detergent, Gloves, Sponge | 3 | yes |
| Detergent, PaperTowel, Sponge | 2 | yes |
| Detergent, Gloves, Soap | 1 | no |

**C4 -> L4** (scan 4):

First, prune: a candidate 4-itemset only gets counted if *every* one of its 3-item subsets was already frequent in L3. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Detergent, Gloves, PaperTowel, Sponge | {Gloves, PaperTowel, Sponge}; {Detergent, Gloves, PaperTowel} |

No frequent 4-itemsets survive -- Apriori stops here.

**Result: 14 frequent itemsets total, found in 4 database scans, after generating 25 candidates.**


---

## Part 2 -- FP-Growth (manual calculation + FP-tree)

FP-tree (item:count, indented by depth):

```
Root
Detergent:5
    Soap:1
    Gloves:3
        Sponge:3
            Soap:1
            PaperTowel:1
    Sponge:1
        PaperTowel:1
Gloves:1
    Soap:1
```

Header table (every occurrence of each item, with its path from the root):

| Item | Node chain (path -> count) |
|---|---|
| Detergent | (root) Detergent:5 |
| Gloves | (Detergent) Gloves:3 ; (root) Gloves:1 |
| Sponge | (Detergent -> Gloves) Sponge:3 ; (Detergent) Sponge:1 |
| Soap | (Detergent) Soap:1 ; (Gloves) Soap:1 ; (Detergent -> Gloves -> Sponge) Soap:1 |
| PaperTowel | (Detergent -> Sponge) PaperTowel:1 ; (Detergent -> Gloves -> Sponge) PaperTowel:1 |

Mining trace (least frequent item first, recursing into each conditional tree):

- mine **PaperTowel** (suffix so far: {-}) -> support 2 -> frequent itemset **{PaperTowel} : 2**
  conditional pattern base: {Detergent, Sponge}:1; {Detergent, Gloves, Sponge}:1
  - mine **Detergent** (suffix so far: {PaperTowel}) -> support 2 -> frequent itemset **{Detergent, PaperTowel} : 2**
    conditional pattern base: (none -- item sits at the root)
  - mine **Sponge** (suffix so far: {PaperTowel}) -> support 2 -> frequent itemset **{PaperTowel, Sponge} : 2**
    conditional pattern base: {Detergent}:2
    - mine **Detergent** (suffix so far: {PaperTowel, Sponge}) -> support 2 -> frequent itemset **{Detergent, PaperTowel, Sponge} : 2**
      conditional pattern base: (none -- item sits at the root)
- mine **Soap** (suffix so far: {-}) -> support 3 -> frequent itemset **{Soap} : 3**
  conditional pattern base: {Detergent}:1; {Gloves}:1; {Detergent, Gloves, Sponge}:1
  - mine **Detergent** (suffix so far: {Soap}) -> support 2 -> frequent itemset **{Detergent, Soap} : 2**
    conditional pattern base: (none -- item sits at the root)
  - mine **Gloves** (suffix so far: {Soap}) -> support 2 -> frequent itemset **{Gloves, Soap} : 2**
    conditional pattern base: {Detergent}:1
- mine **Gloves** (suffix so far: {-}) -> support 4 -> frequent itemset **{Gloves} : 4**
  conditional pattern base: {Detergent}:3
  - mine **Detergent** (suffix so far: {Gloves}) -> support 3 -> frequent itemset **{Detergent, Gloves} : 3**
    conditional pattern base: (none -- item sits at the root)
- mine **Sponge** (suffix so far: {-}) -> support 4 -> frequent itemset **{Sponge} : 4**
  conditional pattern base: {Detergent, Gloves}:3; {Detergent}:1
  - mine **Gloves** (suffix so far: {Sponge}) -> support 3 -> frequent itemset **{Gloves, Sponge} : 3**
    conditional pattern base: {Detergent}:3
    - mine **Detergent** (suffix so far: {Gloves, Sponge}) -> support 3 -> frequent itemset **{Detergent, Gloves, Sponge} : 3**
      conditional pattern base: (none -- item sits at the root)
  - mine **Detergent** (suffix so far: {Sponge}) -> support 4 -> frequent itemset **{Detergent, Sponge} : 4**
    conditional pattern base: (none -- item sits at the root)
- mine **Detergent** (suffix so far: {-}) -> support 5 -> frequent itemset **{Detergent} : 5**
  conditional pattern base: (none -- item sits at the root)

**Result: 14 frequent itemsets total, in 2 database scans (one to count items, one to build the tree), 0 candidates generated.**


---

## Part 3 -- Final frequent itemsets (both algorithms agree)

| Itemset | Support count |
|---|---|
| {Detergent} | 5 |
| {Gloves} | 4 |
| {PaperTowel} | 2 |
| {Soap} | 3 |
| {Sponge} | 4 |
| {Detergent, Gloves} | 3 |
| {Detergent, PaperTowel} | 2 |
| {Detergent, Soap} | 2 |
| {Detergent, Sponge} | 4 |
| {Gloves, Soap} | 2 |
| {Gloves, Sponge} | 3 |
| {PaperTowel, Sponge} | 2 |
| {Detergent, Gloves, Sponge} | 3 |
| {Detergent, PaperTowel, Sponge} | 2 |

---

## Part 4 -- Python implementation

```python
transactions = [
    ['Soap', 'Detergent'],
    ['Detergent', 'Sponge', 'Gloves'],
    ['Soap', 'Bleach', 'Gloves'],
    ['Detergent', 'Sponge', 'PaperTowel'],
    ['Soap', 'Detergent', 'Sponge', 'Gloves'],
    ['Detergent', 'Sponge', 'Gloves', 'PaperTowel'],
]
min_support = 2

from apriori import apriori
from fpgrowth import fpgrowth

apriori_result = apriori(transactions, min_support, verbose=True)
fpgrowth_result = fpgrowth(transactions, min_support, verbose=True)

assert apriori_result == fpgrowth_result  # both algorithms must agree
```

(`apriori()` and `fpgrowth()` are the from-scratch implementations in
`code/apriori.py` and `code/fpgrowth.py` -- this dataset is just dropped
into them. See those files for the full algorithm code with comments.)


---

## Part 5 -- Performance comparison

| Metric | Apriori | FP-Growth |
|---|---|---|
| Database scans | 4 | 2 |
| Candidate itemsets generated | 25 | 0 |
| Frequent itemsets found | 14 | 14 |
| Core data structure | flat candidate lists, rebuilt every level | one compressed prefix tree, built once |
| Repeats DB scan per itemset size? | yes | no (2 scans total, regardless of itemset size) |

Apriori re-scans the transaction list once per itemset size and spends time
generating and discarding candidates that turn out infrequent. FP-Growth
scans the data exactly twice, builds one compressed tree, and then finds
every frequent itemset by walking that tree -- no candidate generation at
all. Both land on the exact same 14 frequent itemsets; the
difference is entirely in *how much work* it takes to get there, which only
starts to matter once the transaction list gets much larger than this
teaching-sized example.
