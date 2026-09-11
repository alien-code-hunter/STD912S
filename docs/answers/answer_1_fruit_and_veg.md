# Assignment 1 -- Answer: Fruit & Veg Stall

A small fruit-and-veg stall's basket data for one morning.

**Items:** Apple, Banana, Orange, Spinach, Carrot, Yogurt
**Transactions:** 6
**Minimum support count:** 2

```
T1: Apple, Banana, Yogurt
T2: Apple, Orange, Carrot
T3: Banana, Spinach, Carrot
T4: Apple, Banana, Carrot, Yogurt
T5: Apple, Banana, Orange, Carrot
T6: Banana, Carrot, Yogurt
```

---

## Part 1 -- Apriori (manual calculation)

**C1 -> L1** (scan 1 -- count every single item):

| Item | Count | Frequent (>= 2)? |
|---|---|---|
| Banana | 5 | yes |
| Carrot | 5 | yes |
| Apple | 4 | yes |
| Yogurt | 3 | yes |
| Orange | 2 | yes |
| Spinach | 1 | no (dropped) |

**C2 -> L2** (scan 2):

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Banana, Carrot | 4 | yes |
| Apple, Banana | 3 | yes |
| Apple, Carrot | 3 | yes |
| Banana, Yogurt | 3 | yes |
| Apple, Orange | 2 | yes |
| Apple, Yogurt | 2 | yes |
| Carrot, Orange | 2 | yes |
| Carrot, Yogurt | 2 | yes |
| Banana, Orange | 1 | no |
| Orange, Yogurt | 0 | no |

**C3 -> L3** (scan 3):

First, prune: a candidate 3-itemset only gets counted if *every* one of its 2-item subsets was already frequent in L2. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Apple, Banana, Orange | {Banana, Orange} |
| Apple, Orange, Yogurt | {Orange, Yogurt} |
| Banana, Carrot, Orange | {Banana, Orange} |
| Carrot, Orange, Yogurt | {Orange, Yogurt} |

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Apple, Banana, Carrot | 2 | yes |
| Apple, Banana, Yogurt | 2 | yes |
| Apple, Carrot, Orange | 2 | yes |
| Banana, Carrot, Yogurt | 2 | yes |
| Apple, Carrot, Yogurt | 1 | no |

**C4 -> L4** (scan 4):

First, prune: a candidate 4-itemset only gets counted if *every* one of its 3-item subsets was already frequent in L3. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Apple, Banana, Carrot, Orange | {Apple, Banana, Orange}; {Banana, Carrot, Orange} |
| Apple, Banana, Carrot, Yogurt | {Apple, Carrot, Yogurt} |

No frequent 4-itemsets survive -- Apriori stops here.

**Result: 17 frequent itemsets total, found in 4 database scans, after generating 27 candidates.**


---

## Part 2 -- FP-Growth (manual calculation + FP-tree)

FP-tree (item:count, indented by depth):

```
Root
Banana:5
    Apple:1
        Yogurt:1
    Carrot:4
        Apple:2
            Yogurt:1
            Orange:1
        Yogurt:1
Carrot:1
    Apple:1
        Orange:1
```

Header table (every occurrence of each item, with its path from the root):

| Item | Node chain (path -> count) |
|---|---|
| Banana | (root) Banana:5 |
| Carrot | (root) Carrot:1 ; (Banana) Carrot:4 |
| Apple | (Banana) Apple:1 ; (Carrot) Apple:1 ; (Banana -> Carrot) Apple:2 |
| Yogurt | (Banana -> Apple) Yogurt:1 ; (Banana -> Carrot -> Apple) Yogurt:1 ; (Banana -> Carrot) Yogurt:1 |
| Orange | (Carrot -> Apple) Orange:1 ; (Banana -> Carrot -> Apple) Orange:1 |

Mining trace (least frequent item first, recursing into each conditional tree):

- mine **Orange** (suffix so far: {-}) -> support 2 -> frequent itemset **{Orange} : 2**
  conditional pattern base: {Carrot, Apple}:1; {Banana, Carrot, Apple}:1
  - mine **Apple** (suffix so far: {Orange}) -> support 2 -> frequent itemset **{Apple, Orange} : 2**
    conditional pattern base: (none -- item sits at the root)
  - mine **Carrot** (suffix so far: {Orange}) -> support 2 -> frequent itemset **{Carrot, Orange} : 2**
    conditional pattern base: {Apple}:2
    - mine **Apple** (suffix so far: {Carrot, Orange}) -> support 2 -> frequent itemset **{Apple, Carrot, Orange} : 2**
      conditional pattern base: (none -- item sits at the root)
- mine **Yogurt** (suffix so far: {-}) -> support 3 -> frequent itemset **{Yogurt} : 3**
  conditional pattern base: {Banana, Apple}:1; {Banana, Carrot, Apple}:1; {Banana, Carrot}:1
  - mine **Apple** (suffix so far: {Yogurt}) -> support 2 -> frequent itemset **{Apple, Yogurt} : 2**
    conditional pattern base: {Banana}:2
    - mine **Banana** (suffix so far: {Apple, Yogurt}) -> support 2 -> frequent itemset **{Apple, Banana, Yogurt} : 2**
      conditional pattern base: (none -- item sits at the root)
  - mine **Carrot** (suffix so far: {Yogurt}) -> support 2 -> frequent itemset **{Carrot, Yogurt} : 2**
    conditional pattern base: {Banana, Apple}:1; {Banana}:1
    - mine **Banana** (suffix so far: {Carrot, Yogurt}) -> support 2 -> frequent itemset **{Banana, Carrot, Yogurt} : 2**
      conditional pattern base: (none -- item sits at the root)
  - mine **Banana** (suffix so far: {Yogurt}) -> support 3 -> frequent itemset **{Banana, Yogurt} : 3**
    conditional pattern base: (none -- item sits at the root)
- mine **Apple** (suffix so far: {-}) -> support 4 -> frequent itemset **{Apple} : 4**
  conditional pattern base: {Banana}:1; {Carrot}:1; {Banana, Carrot}:2
  - mine **Banana** (suffix so far: {Apple}) -> support 3 -> frequent itemset **{Apple, Banana} : 3**
    conditional pattern base: (none -- item sits at the root)
  - mine **Carrot** (suffix so far: {Apple}) -> support 3 -> frequent itemset **{Apple, Carrot} : 3**
    conditional pattern base: {Banana}:2
    - mine **Banana** (suffix so far: {Apple, Carrot}) -> support 2 -> frequent itemset **{Apple, Banana, Carrot} : 2**
      conditional pattern base: (none -- item sits at the root)
- mine **Banana** (suffix so far: {-}) -> support 5 -> frequent itemset **{Banana} : 5**
  conditional pattern base: (none -- item sits at the root)
- mine **Carrot** (suffix so far: {-}) -> support 5 -> frequent itemset **{Carrot} : 5**
  conditional pattern base: {Banana}:4
  - mine **Banana** (suffix so far: {Carrot}) -> support 4 -> frequent itemset **{Banana, Carrot} : 4**
    conditional pattern base: (none -- item sits at the root)

**Result: 17 frequent itemsets total, in 2 database scans (one to count items, one to build the tree), 0 candidates generated.**


---

## Part 3 -- Final frequent itemsets (both algorithms agree)

| Itemset | Support count |
|---|---|
| {Apple} | 4 |
| {Banana} | 5 |
| {Carrot} | 5 |
| {Orange} | 2 |
| {Yogurt} | 3 |
| {Apple, Banana} | 3 |
| {Apple, Carrot} | 3 |
| {Apple, Orange} | 2 |
| {Apple, Yogurt} | 2 |
| {Banana, Carrot} | 4 |
| {Banana, Yogurt} | 3 |
| {Carrot, Orange} | 2 |
| {Carrot, Yogurt} | 2 |
| {Apple, Banana, Carrot} | 2 |
| {Apple, Banana, Yogurt} | 2 |
| {Apple, Carrot, Orange} | 2 |
| {Banana, Carrot, Yogurt} | 2 |

---

## Part 4 -- Python implementation

```python
transactions = [
    ['Apple', 'Banana', 'Yogurt'],
    ['Apple', 'Orange', 'Carrot'],
    ['Banana', 'Spinach', 'Carrot'],
    ['Apple', 'Banana', 'Carrot', 'Yogurt'],
    ['Apple', 'Banana', 'Orange', 'Carrot'],
    ['Banana', 'Carrot', 'Yogurt'],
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
| Candidate itemsets generated | 27 | 0 |
| Frequent itemsets found | 17 | 17 |
| Core data structure | flat candidate lists, rebuilt every level | one compressed prefix tree, built once |
| Repeats DB scan per itemset size? | yes | no (2 scans total, regardless of itemset size) |

Apriori re-scans the transaction list once per itemset size and spends time
generating and discarding candidates that turn out infrequent. FP-Growth
scans the data exactly twice, builds one compressed tree, and then finds
every frequent itemset by walking that tree -- no candidate generation at
all. Both land on the exact same 17 frequent itemsets; the
difference is entirely in *how much work* it takes to get there, which only
starts to matter once the transaction list gets much larger than this
teaching-sized example.
