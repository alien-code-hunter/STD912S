# Assignment 1, explained in plain language

A script for talking a person through this assignment -- what it's for,
what it's asking, what real problem sits underneath it, and how
FP-Growth solves it. Pairs with `docs/assignment1_guide.md`, which has
the technical worked example on the actual given dataset; this file is
the "why" you'd say out loud before diving into any of that.

**Note:** this assignment (per the actual slide, "First Assignment on
FP-Growth Algorithm") asks for **FP-Growth only**, on a dataset the
lecturer already provides -- not a comparison against Apriori. Apriori
is still useful *context* for understanding why FP-Growth exists (see
below), but it is not something students need to implement or submit
here.

---

## What's the purpose of this assignment?

The course (Software Tools for Data Science) is ultimately about
big-data tooling -- Hadoop, Spark, cluster computing. But before any of
that makes sense, students need one foundational data-mining skill:
**finding patterns in transactional data**. This assignment is that
first building block: learning FP-Growth, one of the two classic
algorithms for pattern discovery, and being able to both compute and
code the answer by hand and in Python. That skill generalises directly
to what they'll do later with real large-scale tools: the same "find
frequent things bought/done together" question shows up everywhere in
data science, just at bigger scale.

## What's the actual problem the assignment gives you?

You're given a small, specific list of shopping transactions -- each one
just the set of items one customer bought together:

```
T1: Bread, Milk, Butter
T2: Bread, Butter
T3: Bread, Milk
T4: Milk, Butter
T5: Bread
```

The task is: **find every group of items that gets bought together
often enough** -- "often enough" being defined by a threshold called
minimum support (here, a group has to appear in at least 2 transactions
to count). You have to find these groups using FP-Growth specifically,
show the step-by-step arithmetic behind the answer by hand (including
drawing the algorithm's internal data structure, the FP-tree), and write
working Python code that reproduces it.

## What real-world problem is this actually solving?

This is called **market basket analysis** or **frequent itemset
mining**, and it's one of the oldest, most commercially useful ideas in
data mining -- it's literally why the technique was invented (a
supermarket chain wanted to know what to put next to what on the
shelves). The underlying question is: *out of everything a business
records happening together, which combinations aren't random?* If
"bread" and "butter" show up together far more than chance would
predict, that's worth acting on -- recommend one when someone buys the
other, bundle them, place them near each other, or feed that pattern
into `if X then Y` rules for pricing or marketing.

The hard part is scale. A store might stock 10,000 products. The number
of *possible* combinations of items is astronomically larger than the
number of items -- you cannot just list every possible combination and
count how often each appears; there are far too many. So the real
problem being solved isn't "count how often things occur together"
(that part's trivial) -- it's **how do you find the frequent
combinations without checking every possible combination**, because
checking every possible combination doesn't finish in any reasonable
amount of time once the item catalogue gets large.

## How does FP-Growth actually solve it?

Instead of generating and testing candidate combinations one size at a
time (the older Apriori approach: count singles, throw away the rare
ones, combine into pairs, throw away rare pairs, combine into
triples... re-scanning the whole transaction list at every step),
FP-Growth compresses the entire transaction list into one tree structure
(the "FP-tree") in just two passes over the data:

1. **Count every item once**, drop the ones that aren't frequent enough,
   and fix an order (most frequent item first).
2. **Insert every transaction into a shared tree**, using that same
   order every time -- if two transactions start with the same frequent
   items, they share the same branch instead of being stored twice.
   Shopping data is usually repetitive in exactly this way (lots of
   people who buy bread also buy butter), so the tree ends up far
   smaller than the raw transaction list.

Once that tree exists, you never touch the original transaction list
again -- every frequent combination is found by walking the tree's
branches and following each item's chain of occurrences (the "header
table"), which is fast precisely because nothing needs to be
individually generated and tested the way the older candidate-based
approach does. That's *why* FP-Growth exists and why it's the one this
assignment has you implement: two database scans total, no matter how
large the frequent itemsets end up being, instead of one scan per
itemset size.

---

**One-paragraph version, if you only have thirty seconds:** *"You're
given a list of shopping baskets and asked to find which items keep
showing up together at least twice. FP-Growth answers this by
compressing the entire dataset into one shared tree in just two passes
over the data -- transactions that start the same way share a branch --
and then reads every frequent combination straight off that tree by
walking it and following each item's chain of occurrences, without ever
re-scanning the raw data again. The assignment wants that process shown
three ways: drawn as a tree, worked out by hand with real numbers, and
implemented in Python."*
