# Assignment 1 -- Answer: Snacks & Drinks Kiosk

A kiosk selling snacks and drinks near a cinema.

**Items:** Chips, Soda, Chocolate, Popcorn, Juice, Cookies, IceCream
**Transactions:** 8
**Minimum support count:** 2

```
T1: Chips, Soda
T2: Chocolate, Cookies
T3: Chips, Soda, Popcorn
T4: Juice, IceCream
T5: Chips, Chocolate, Cookies
T6: Chips, Soda, Popcorn, Juice
T7: Chocolate, Cookies, IceCream
T8: Chips, Soda, Chocolate
```

---

## Part 1 -- Apriori (manual calculation)

**C1 -> L1** (scan 1 -- count every single item):

| Item | Count | Frequent (>= 2)? |
|---|---|---|
| Chips | 5 | yes |
| Chocolate | 4 | yes |
| Soda | 4 | yes |
| Cookies | 3 | yes |
| IceCream | 2 | yes |
| Juice | 2 | yes |
| Popcorn | 2 | yes |

**C2 -> L2** (scan 2):

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Chips, Soda | 4 | yes |
| Chocolate, Cookies | 3 | yes |
| Chips, Chocolate | 2 | yes |
| Chips, Popcorn | 2 | yes |
| Popcorn, Soda | 2 | yes |
| Chips, Cookies | 1 | no |
| Chips, Juice | 1 | no |
| Chocolate, IceCream | 1 | no |
| Chocolate, Soda | 1 | no |
| Cookies, IceCream | 1 | no |
| IceCream, Juice | 1 | no |
| Juice, Popcorn | 1 | no |
| Juice, Soda | 1 | no |
| Chips, IceCream | 0 | no |
| Chocolate, Juice | 0 | no |
| Chocolate, Popcorn | 0 | no |
| Cookies, Juice | 0 | no |
| Cookies, Popcorn | 0 | no |
| Cookies, Soda | 0 | no |
| IceCream, Popcorn | 0 | no |
| IceCream, Soda | 0 | no |

**C3 -> L3** (scan 3):

First, prune: a candidate 3-itemset only gets counted if *every* one of its 2-item subsets was already frequent in L2. These were thrown out before counting:

| Candidate | Missing subset(s) |
|---|---|
| Chips, Chocolate, Cookies | {Chips, Cookies} |
| Chips, Chocolate, Popcorn | {Chocolate, Popcorn} |
| Chips, Chocolate, Soda | {Chocolate, Soda} |

Survivors get counted against the data:

| Candidate | Count | Frequent? |
|---|---|---|
| Chips, Popcorn, Soda | 2 | yes |

**C4 -> L4** (scan 4):

No frequent 4-itemsets survive -- Apriori stops here.

**Result: 13 frequent itemsets total, found in 4 database scans, after generating 32 candidates.**


---

## Part 2 -- FP-Growth (manual calculation + FP-tree)

FP-tree (item:count, indented by depth):

```
Root
Chips:5
    Soda:3
        Popcorn:1
        Juice:1
            Popcorn:1
    Chocolate:2
        Cookies:1
        Soda:1
Chocolate:2
    Cookies:2
        IceCream:1
IceCream:1
    Juice:1
```

Header table (every occurrence of each item, with its path from the root):

| Item | Node chain (path -> count) |
|---|---|
| Chips | (root) Chips:5 |
| Chocolate | (root) Chocolate:2 ; (Chips) Chocolate:2 |
| Soda | (Chips) Soda:3 ; (Chips -> Chocolate) Soda:1 |
| Cookies | (Chocolate) Cookies:2 ; (Chips -> Chocolate) Cookies:1 |
| IceCream | (root) IceCream:1 ; (Chocolate -> Cookies) IceCream:1 |
| Juice | (IceCream) Juice:1 ; (Chips -> Soda) Juice:1 |
| Popcorn | (Chips -> Soda) Popcorn:1 ; (Chips -> Soda -> Juice) Popcorn:1 |

Mining trace (least frequent item first, recursing into each conditional tree):

- mine **IceCream** (suffix so far: {-}) -> support 2 -> frequent itemset **{IceCream} : 2**
  conditional pattern base: {Chocolate, Cookies}:1
- mine **Juice** (suffix so far: {-}) -> support 2 -> frequent itemset **{Juice} : 2**
  conditional pattern base: {IceCream}:1; {Chips, Soda}:1
- mine **Popcorn** (suffix so far: {-}) -> support 2 -> frequent itemset **{Popcorn} : 2**
  conditional pattern base: {Chips, Soda}:1; {Chips, Soda, Juice}:1
  - mine **Chips** (suffix so far: {Popcorn}) -> support 2 -> frequent itemset **{Chips, Popcorn} : 2**
    conditional pattern base: (none -- item sits at the root)
  - mine **Soda** (suffix so far: {Popcorn}) -> support 2 -> frequent itemset **{Popcorn, Soda} : 2**
    conditional pattern base: {Chips}:2
    - mine **Chips** (suffix so far: {Popcorn, Soda}) -> support 2 -> frequent itemset **{Chips, Popcorn, Soda} : 2**
      conditional pattern base: (none -- item sits at the root)
- mine **Cookies** (suffix so far: {-}) -> support 3 -> frequent itemset **{Cookies} : 3**
  conditional pattern base: {Chocolate}:2; {Chips, Chocolate}:1
  - mine **Chocolate** (suffix so far: {Cookies}) -> support 3 -> frequent itemset **{Chocolate, Cookies} : 3**
    conditional pattern base: (none -- item sits at the root)
- mine **Chocolate** (suffix so far: {-}) -> support 4 -> frequent itemset **{Chocolate} : 4**
  conditional pattern base: {Chips}:2
  - mine **Chips** (suffix so far: {Chocolate}) -> support 2 -> frequent itemset **{Chips, Chocolate} : 2**
    conditional pattern base: (none -- item sits at the root)
- mine **Soda** (suffix so far: {-}) -> support 4 -> frequent itemset **{Soda} : 4**
  conditional pattern base: {Chips}:3; {Chips, Chocolate}:1
  - mine **Chips** (suffix so far: {Soda}) -> support 4 -> frequent itemset **{Chips, Soda} : 4**
    conditional pattern base: (none -- item sits at the root)
- mine **Chips** (suffix so far: {-}) -> support 5 -> frequent itemset **{Chips} : 5**
  conditional pattern base: (none -- item sits at the root)

**Result: 13 frequent itemsets total, in 2 database scans (one to count items, one to build the tree), 0 candidates generated.**


---

## Part 3 -- Final frequent itemsets (both algorithms agree)

| Itemset | Support count |
|---|---|
| {Chips} | 5 |
| {Chocolate} | 4 |
| {Cookies} | 3 |
| {IceCream} | 2 |
| {Juice} | 2 |
| {Popcorn} | 2 |
| {Soda} | 4 |
| {Chips, Chocolate} | 2 |
| {Chips, Popcorn} | 2 |
| {Chips, Soda} | 4 |
| {Chocolate, Cookies} | 3 |
| {Popcorn, Soda} | 2 |
| {Chips, Popcorn, Soda} | 2 |

---

## Part 4 -- Python implementation

```python
transactions = [
    ['Chips', 'Soda'],
    ['Chocolate', 'Cookies'],
    ['Chips', 'Soda', 'Popcorn'],
    ['Juice', 'IceCream'],
    ['Chips', 'Chocolate', 'Cookies'],
    ['Chips', 'Soda', 'Popcorn', 'Juice'],
    ['Chocolate', 'Cookies', 'IceCream'],
    ['Chips', 'Soda', 'Chocolate'],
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
| Candidate itemsets generated | 32 | 0 |
| Frequent itemsets found | 13 | 13 |
| Core data structure | flat candidate lists, rebuilt every level | one compressed prefix tree, built once |
| Repeats DB scan per itemset size? | yes | no (2 scans total, regardless of itemset size) |

Apriori re-scans the transaction list once per itemset size and spends time
generating and discarding candidates that turn out infrequent. FP-Growth
scans the data exactly twice, builds one compressed tree, and then finds
every frequent itemset by walking that tree -- no candidate generation at
all. Both land on the exact same 13 frequent itemsets; the
difference is entirely in *how much work* it takes to get there, which only
starts to matter once the transaction list gets much larger than this
teaching-sized example.
