# Assignment 1 -- Tutor's Guide

Deadline: **15 Sept 2026**. Source: the assignment slide "First Assignment
on FP-Growth Algorithm" (this supersedes the earlier
`STD912S FIRST PRACTICAL ASSIGNMENT AUG 2026.pdf` reading, which implied
both Apriori and FP-Growth plus a performance comparison -- the actual
slide only asks for FP-Growth, on a dataset the lecturer already gives
you).

Everything below has been run and checked against `answers/*/fpgrowth.py`
(four independent implementations, verified to agree with each other).

---

## 1. What the assignment actually asks for (4 deliverables)

| # | Requirement | What that means concretely |
|---|---|---|
| 1 | Apply FP-Growth to the given dataset, min support **count** = 2 | The dataset is **given**, not invented -- see §2. *Count*, not a percentage/fraction. |
| 2 | Draw the FP-Tree | A hand/diagram drawing of the actual tree structure (+ ideally the header table), not just code output. |
| 3 | Write a Python program implementing FP-Growth | Real from-scratch code, not just calling a library. |
| 4 | Show the manual calculation | The counting pass + tree-build pass + conditional-pattern-base mining, by hand, with numbers. |

There is **no Apriori requirement and no performance-metrics comparison**
in this version of the brief. If students already know Apriori from
class discussion, it's fine to mention it as "the method FP-Growth
improves on" for context, but it is not a graded deliverable here.

**Grading risk to flag with students up front:** item 2 (the drawn tree)
and item 4 (manual calc) are where marks are usually lost -- people run
the code, get the right *answer*, but never show the *working*. Spend
more teaching time on the manual steps than on the code.

---

## 2. The dataset is given -- use it as-is

Unlike a lot of "consider a small dataset" briefs, this one comes with an
actual transaction table on the slide:

| Transaction | Items |
|---|---|
| T1 | Bread, Milk, Butter |
| T2 | Bread, Butter |
| T3 | Bread, Milk |
| T4 | Milk, Butter |
| T5 | Bread |

`min_support count = 2`. Because the lecturer provided this exact table,
every student using it is expected and correct -- this is not the
"invent your own dataset" situation from a fully open-ended brief, so
there's no academic-integrity concern about everyone's numbers matching
on this part. What should differ between students is their own
explanation and their own code, not the data.

---

## 3. The approach, in order

1. **Count every item** (one database scan) -- this gives you the
   frequent 1-itemsets and the item order the tree will be built in
   (most frequent first).
2. **Build the FP-tree** (one more database scan) -- insert each
   transaction, keeping only frequent items, sorted into that order,
   reusing shared branches.
3. **Draw the tree** -- boxes/circles, counts inside each node, plus
   (ideally) the header table showing every node for each item.
4. **Mine the tree by hand** -- for each item (least frequent first),
   find its conditional pattern base (the prefix paths above it), build
   a small conditional tree from that, and recurse. This is the "manual
   calculation" deliverable.
5. **Translate that into Python** -- see §5, there are 4 different
   working implementations in this repo to teach from.

---

## 4. Worked example (the actual given dataset)

```
T1: Bread, Milk, Butter
T2: Bread, Butter
T3: Bread, Milk
T4: Milk, Butter
T5: Bread
```

`min_support count = 2` (out of 5 transactions).

### 4a. Count every item (scan 1)

| Item | Count | Frequent (>= 2)? |
|---|---|---|
| Bread | 4 | yes |
| Butter | 3 | yes |
| Milk | 3 | yes |

All three are frequent. Order most-frequent-first: **Bread, Butter,
Milk** (Butter and Milk are tied at 3 -- either tie-break order is
valid and gives the same final itemsets; this guide breaks ties
alphabetically).

### 4b. Build the tree (scan 2)

| Transaction | Frequent items, in tree order | What happens |
|---|---|---|
| T1 | Bread, Butter, Milk | new path: Bread(1)->Butter(1)->Milk(1) |
| T2 | Bread, Butter | reuses Bread->Butter, both +1 |
| T3 | Bread, Milk | reuses Bread; new branch Milk(1) off Bread |
| T4 | Butter, Milk | new: Butter(1)->Milk(1), a second branch off the root (no Bread) |
| T5 | Bread | reuses Bread, +1 |

**The tree** (draw this on the board):

```
Root
├── Bread:4
│   ├── Butter:2
│   │   └── Milk:1        (T1)
│   └── Milk:1             (T3)
└── Butter:1
    └── Milk:1             (T4)
```

**Header table:**

| Item | Nodes (path -> count) |
|---|---|
| Bread | (root) Bread:4 |
| Butter | (Bread) Butter:2 ; (root) Butter:1 |
| Milk | (Bread, Butter) Milk:1 ; (Bread) Milk:1 ; (Butter) Milk:1 |

### 4c. Mine the tree by hand (no more database scans)

*Mine Butter (support 3):* conditional pattern base = `{Bread}:2` (from
the node under Bread) -- the root-level Butter node has no prefix, so it
contributes nothing. Bread survives at count 2 -> **{Bread, Butter} : 2**.

*Mine Milk (support 3):* conditional pattern base = `{Bread, Butter}:1`,
`{Bread}:1`, `{Butter}:1`. Across these, Bread appears twice and Butter
appears twice -- both frequent -- giving **{Bread, Milk} : 2** and
**{Butter, Milk} : 2**.

*Mine Bread (support 4):* sits at the root, nothing above it to combine
with -> just **{Bread} : 4**.

### 4d. Final answer

| Itemset | Support count |
|---|---|
| {Bread} | 4 |
| {Butter} | 3 |
| {Milk} | 3 |
| {Bread, Butter} | 2 |
| {Bread, Milk} | 2 |
| {Butter, Milk} | 2 |

**6 frequent itemsets, no 3-itemset** -- {Bread, Milk, Butter} only
occurs together in T1 (support 1, below the threshold of 2). This is
exactly what every implementation in `answers/` prints.

---

## 5. Code in this repo -- 4 different implementations

Each of `answers/answer_1_oop_classes/`, `answer_2_dict_based/`,
`answer_3_pandas_assisted/`, `answer_4_iterative_stack/` is a fully
self-contained FP-Growth implementation (own `dataset.csv`, own
`fpgrowth.py`, own `ANSWER.md`) -- same algorithm, same given dataset,
same verified result, deliberately different coding style each time,
useful for showing students that "the algorithm" and "the code" aren't
the same thing:

- **`answer_1_oop_classes`** -- `FPNode` and `FPTree` classes with
  methods. The textbook object-oriented shape.
- **`answer_2_dict_based`** -- no classes at all, every node is a plain
  dict, header table is a dict of lists. More procedural/beginner style.
- **`answer_3_pandas_assisted`** -- uses `pandas` for the item-counting
  and sorting step (`.value_counts()`), and returns the final result as
  a DataFrame. The tree-building and mining logic is still hand-written.
- **`answer_4_iterative_stack`** -- avoids recursion entirely for both
  building and mining, using a plain loop for insertion and an explicit
  work-stack (`list` + `.append()`/`.pop()`) instead of recursive calls
  for mining. Good for discussing recursion-depth/call-overhead
  trade-offs.

Live-coding order for class: start with `answer_2_dict_based/fpgrowth.py`
(no class syntax to explain first), then show `answer_1_oop_classes` to
contrast the OOP version, then `answer_3_pandas_assisted` to tie it back
to the course's data-science-tools theme. `answer_4_iterative_stack` is
a good "if we have time" extension on recursion vs iteration.

Each folder's `python fpgrowth.py` prints the tree and the same 6
frequent itemsets derived by hand in §4.

---

## 6. Common mistakes to warn students about

- Using **support as a percentage** somewhere and a **count** somewhere
  else in the same submission -- the brief specifies a count of 2.
- Drawing the FP-tree from an **arbitrary item order** instead of the
  frequency-descending order -- changes what the tree looks like and
  usually breaks the later manual mining steps.
- Treating a library's output (`mlxtend`, etc.) as "the implementation"
  instead of writing the algorithm themselves.
- Forgetting that a tie in frequency (Butter vs Milk here, both 3) can
  be broken either way -- don't mark a student wrong just because their
  tree looks different from yours if the underlying tie-break is
  consistent and the final itemsets match.

---

## 7. Compressed teaching sequence for this assignment (given the tight deadline)

**Session A (~1h):** Python needed to follow along -- lists, `for`,
`if`, dicts, sets, `frozenset` -- taught *by building the item counter
and tree insertion live* on the given dataset, not as an abstract
syntax tour.

**Session B (~1h):** Manual FP-tree construction and drawing (§4b-4c),
then mining by hand. End with students able to redo the full trace
themselves on paper.

**Session C (~1h):** Translate the by-hand process into Python -- walk
through `answer_2_dict_based` (simplest to read) then `answer_1_oop_classes`.
Leave 15 minutes for questions on writing up the manual calculation
clearly.
