# Assignment 1 -- Answer: Bakery & Breakfast Counter

A bakery counter that also sells breakfast basics.

**Items:** Bread, Butter, Jam, Coffee, Sugar, Cereal, Milk
**Transactions:** 7
**Minimum support count:** 2

```
T1: Bread, Butter
T2: Bread, Butter, Jam
T3: Coffee, Sugar, Milk
T4: Bread, Butter, Jam, Coffee
T5: Cereal, Milk, Sugar
T6: Bread, Coffee, Sugar
T7: Bread, Butter, Coffee
```

---

## Part 1 -- Apriori (manual calculation)

**C1 -> L1** (scan 1 -- count every single item):

| Item | Count | Frequent (>= 2)? |
|---|---|---|
| Bread | 5 | yes |
| Butter | 4 | yes |
| Coffee | 4 | yes |
| Sugar | 3 | yes |
| Jam | 2 | yes |
| Milk | 2 | yes |
| Cereal | 1 | no (dropped) |

**C2 -> L2** (scan 2):

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Bread, Butter | 4 | yes |
| Bread, Coffee | 3 | yes |
| Bread, Jam | 2 | yes |
| Butter, Coffee | 2 | yes |
| Butter, Jam | 2 | yes |
| Coffee, Sugar | 2 | yes |
| Milk, Sugar | 2 | yes |
| Bread, Sugar | 1 | no |
| Coffee, Jam | 1 | no |
| Coffee, Milk | 1 | no |
| Bread, Milk | 0 | no |
| Butter, Milk | 0 | no |
| Butter, Sugar | 0 | no |
| Jam, Milk | 0 | no |
| Jam, Sugar | 0 | no |

**C3 -> L3** (scan 3):

First, prune: a candidate 3-itemset only gets counted if *every* one of its 2-item subsets was already frequent in L2. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Bread, Coffee, Jam | {Coffee, Jam} |
| Bread, Coffee, Sugar | {Bread, Sugar} |
| Butter, Coffee, Jam | {Coffee, Jam} |
| Butter, Coffee, Sugar | {Butter, Sugar} |
| Coffee, Milk, Sugar | {Coffee, Milk} |

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Bread, Butter, Coffee | 2 | yes |
| Bread, Butter, Jam | 2 | yes |

**C4 -> L4** (scan 4):

First, prune: a candidate 4-itemset only gets counted if *every* one of its 3-item subsets was already frequent in L3. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Bread, Butter, Coffee, Jam | {Butter, Coffee, Jam}; {Bread, Coffee, Jam} |

No frequent 4-itemsets survive -- Apriori stops here.

**Result: 15 frequent itemsets total, found in 4 database scans, after generating 30 candidates.**


---

## Part 2 -- FP-Growth (manual calculation + FP-tree)

FP-tree (item:count, indented by depth):

```
Root
Bread:5
    Butter:4
        Jam:1
        Coffee:2
            Jam:1
    Coffee:1
        Sugar:1
Coffee:1
    Sugar:1
        Milk:1
Sugar:1
    Milk:1
```

Header table (every occurrence of each item, with its path from the root):

| Item | Node chain (path -> count) |
|---|---|
| Bread | (root) Bread:5 |
| Butter | (Bread) Butter:4 |
| Coffee | (root) Coffee:1 ; (Bread -> Butter) Coffee:2 ; (Bread) Coffee:1 |
| Sugar | (Coffee) Sugar:1 ; (root) Sugar:1 ; (Bread -> Coffee) Sugar:1 |
| Jam | (Bread -> Butter) Jam:1 ; (Bread -> Butter -> Coffee) Jam:1 |
| Milk | (Coffee -> Sugar) Milk:1 ; (Sugar) Milk:1 |

Mining trace (least frequent item first, recursing into each conditional tree):

- mine **Jam** (suffix so far: {-}) -> support 2 -> frequent itemset **{Jam} : 2**
  conditional pattern base: {Bread, Butter}:1; {Bread, Butter, Coffee}:1
  - mine **Bread** (suffix so far: {Jam}) -> support 2 -> frequent itemset **{Bread, Jam} : 2**
    conditional pattern base: (none -- item sits at the root)
  - mine **Butter** (suffix so far: {Jam}) -> support 2 -> frequent itemset **{Butter, Jam} : 2**
    conditional pattern base: {Bread}:2
    - mine **Bread** (suffix so far: {Butter, Jam}) -> support 2 -> frequent itemset **{Bread, Butter, Jam} : 2**
      conditional pattern base: (none -- item sits at the root)
- mine **Milk** (suffix so far: {-}) -> support 2 -> frequent itemset **{Milk} : 2**
  conditional pattern base: {Coffee, Sugar}:1; {Sugar}:1
  - mine **Sugar** (suffix so far: {Milk}) -> support 2 -> frequent itemset **{Milk, Sugar} : 2**
    conditional pattern base: (none -- item sits at the root)
- mine **Sugar** (suffix so far: {-}) -> support 3 -> frequent itemset **{Sugar} : 3**
  conditional pattern base: {Coffee}:1; {Bread, Coffee}:1
  - mine **Coffee** (suffix so far: {Sugar}) -> support 2 -> frequent itemset **{Coffee, Sugar} : 2**
    conditional pattern base: (none -- item sits at the root)
- mine **Butter** (suffix so far: {-}) -> support 4 -> frequent itemset **{Butter} : 4**
  conditional pattern base: {Bread}:4
  - mine **Bread** (suffix so far: {Butter}) -> support 4 -> frequent itemset **{Bread, Butter} : 4**
    conditional pattern base: (none -- item sits at the root)
- mine **Coffee** (suffix so far: {-}) -> support 4 -> frequent itemset **{Coffee} : 4**
  conditional pattern base: {Bread, Butter}:2; {Bread}:1
  - mine **Butter** (suffix so far: {Coffee}) -> support 2 -> frequent itemset **{Butter, Coffee} : 2**
    conditional pattern base: {Bread}:2
    - mine **Bread** (suffix so far: {Butter, Coffee}) -> support 2 -> frequent itemset **{Bread, Butter, Coffee} : 2**
      conditional pattern base: (none -- item sits at the root)
  - mine **Bread** (suffix so far: {Coffee}) -> support 3 -> frequent itemset **{Bread, Coffee} : 3**
    conditional pattern base: (none -- item sits at the root)
- mine **Bread** (suffix so far: {-}) -> support 5 -> frequent itemset **{Bread} : 5**
  conditional pattern base: (none -- item sits at the root)

**Result: 15 frequent itemsets total, in 2 database scans (one to count items, one to build the tree), 0 candidates generated.**


---

## Part 3 -- Final frequent itemsets (both algorithms agree)

| Itemset | Support count |
|---|---|
| {Bread} | 5 |
| {Butter} | 4 |
| {Coffee} | 4 |
| {Jam} | 2 |
| {Milk} | 2 |
| {Sugar} | 3 |
| {Bread, Butter} | 4 |
| {Bread, Coffee} | 3 |
| {Bread, Jam} | 2 |
| {Butter, Coffee} | 2 |
| {Butter, Jam} | 2 |
| {Coffee, Sugar} | 2 |
| {Milk, Sugar} | 2 |
| {Bread, Butter, Coffee} | 2 |
| {Bread, Butter, Jam} | 2 |

---

## Part 4 -- Python implementation

```python
transactions = [
    ['Bread', 'Butter'],
    ['Bread', 'Butter', 'Jam'],
    ['Coffee', 'Sugar', 'Milk'],
    ['Bread', 'Butter', 'Jam', 'Coffee'],
    ['Cereal', 'Milk', 'Sugar'],
    ['Bread', 'Coffee', 'Sugar'],
    ['Bread', 'Butter', 'Coffee'],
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
| Candidate itemsets generated | 30 | 0 |
| Frequent itemsets found | 15 | 15 |
| Core data structure | flat candidate lists, rebuilt every level | one compressed prefix tree, built once |
| Repeats DB scan per itemset size? | yes | no (2 scans total, regardless of itemset size) |

Apriori re-scans the transaction list once per itemset size and spends time
generating and discarding candidates that turn out infrequent. FP-Growth
scans the data exactly twice, builds one compressed tree, and then finds
every frequent itemset by walking that tree -- no candidate generation at
all. Both land on the exact same 15 frequent itemsets; the
difference is entirely in *how much work* it takes to get there, which only
starts to matter once the transaction list gets much larger than this
teaching-sized example.
