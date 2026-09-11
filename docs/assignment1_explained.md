# Assignment 1, explained in plain language

A script for talking a person through this assignment — what it's for, what it's
asking, what real problem sits underneath it, and how the two algorithms solve
that problem. Pairs with `docs/assignment1_guide.md`, which has the technical
worked examples; this file is the "why" you'd say out loud before diving into
any of that.

---

## What's the purpose of this assignment?

The course (Software Tools for Data Science) is ultimately about big-data
tooling — Hadoop, Spark, cluster computing. But before any of that makes
sense, students need one foundational data-mining skill: **finding patterns
in transactional data**. This assignment is that first building block. It's
not really about grocery stores — it's about learning the two classic
algorithms for pattern discovery (Apriori and FP-Growth), understanding why a
faster one (FP-Growth) was invented to replace a slower, more obvious one
(Apriori), and being able to both compute and code the answer. That's a skill
that generalises directly to what they'll do later with real large-scale
tools: the same "find frequent things, and rules about frequent things"
question shows up everywhere in data science, just at bigger scale.

## What's the actual problem the assignment gives you?

You're handed a small list of shopping transactions — each one just a set of
items one customer bought together. Something like:

```
Transaction 1: Bread, Milk
Transaction 2: Bread, Diaper, Beer, Eggs
Transaction 3: Milk, Diaper, Beer, Cola
...
```

The task is: **find every group of items that gets bought together often
enough** — "often enough" being defined by a threshold called minimum
support (here, a group has to appear in at least 2 transactions to count).
You have to find these groups two different ways (Apriori and FP-Growth),
show the step-by-step arithmetic behind each answer by hand, draw one of the
two methods' internal data structure (the FP-tree), write working Python code
for both, and then explain which method is better and why.

## What real-world problem is this actually solving?

This is called **market basket analysis** or **frequent itemset mining**, and
it's one of the oldest, most commercially useful ideas in data mining — it's
literally why the technique was invented (a supermarket chain wanted to know
what to put next to what on the shelves). The underlying question is: *out of
everything a business records happening together, which combinations aren't
random?* If "diapers" and "beer" show up together far more than chance would
predict, that's worth acting on — recommend one when someone buys the other,
bundle them, place them near each other, or feed that pattern into `if X then
Y` rules for pricing or marketing.

The hard part is scale. A store might stock 10,000 products. The number of
*possible* combinations of items is astronomically larger than the number of
items — you cannot just list every possible combination and count how often
each appears; there are far too many. So the real problem being solved isn't
"count how often things occur together" (that part's trivial) — it's **how do
you find the frequent combinations without checking every possible
combination**, because checking every possible combination doesn't finish in
any reasonable amount of time once the item catalogue gets large. Both
algorithms in this assignment are two different clever answers to that one
question.

## How does each algorithm actually solve it?

**Apriori's idea:** if a group of items is bought together frequently, then
every smaller group inside it must *also* be bought together at least as
frequently — you can't have a frequent triplet without its three frequent
pairs already existing. So Apriori builds up size by size: count single
items, throw away the rare ones; combine what's left into pairs, but only
*count* a pair if there's a reason to believe it might be frequent, then
throw away rare pairs; combine survivors into triples, again only bothering
to count a triple if all of its smaller pairs already survived. Keep growing
one size at a time until nothing new survives. This is called "candidate
generation and pruning" — it works, and it's easy to reason about by hand,
but it means re-scanning the entire transaction list once per size (once for
singles, once for pairs, once for triples...) and it can generate a lot of
combinations that ultimately turn out to be rare and get thrown away — wasted
work.

**FP-Growth's idea:** instead of repeatedly generating and testing
combinations, compress the entire transaction list into one tree structure
(the "FP-tree") in just two passes over the data. The trick: order the items
in every transaction the same way (most frequent items first), then insert
each transaction into the tree from the root down — if two transactions
start with the same frequent items, they share the same branch of the tree
instead of being stored twice. Shopping data is usually repetitive in exactly
this way (lots of people buy bread and milk together), so the tree ends up
far smaller than the raw transaction list. Once that tree exists, you never
touch the original transaction list again — you find frequent combinations
by walking the tree's branches directly, which is fast precisely because
nothing ever needed to be individually generated and tested the way Apriori
does.

**Why compare them at all:** they're guaranteed to find exactly the same
answer — same frequent itemsets, same counts. The interesting part, and the
point of the "compare performance metrics" part of the brief, is that they
get there very differently: Apriori scans the raw data over and over and
manufactures a lot of candidate combinations along the way; FP-Growth scans
the data twice, builds one compact structure, and never manufactures
candidates at all. On a tiny 5-transaction example the difference doesn't
matter — both finish instantly. The whole reason FP-Growth exists is that at
real-world scale (millions of transactions, thousands of products), Apriori's
repeated scanning and candidate explosion becomes the bottleneck, and
FP-Growth's one-time compression avoids it.

---

**One-paragraph version, if you only have thirty seconds:** *"You're given a
list of shopping baskets and asked to find which items keep showing up
together at least twice. You do it two ways: the classic way (Apriori), which
builds up bigger and bigger combinations step by step and keeps re-scanning
the data — simple to follow by hand, but slow to repeat at scale; and the
faster way (FP-Growth), which compresses the entire dataset into one tree in
two passes and then reads the frequent combinations straight off that tree
without ever re-scanning the raw data. Both give the identical answer — the
assignment is about understanding why one is faster than the other, not just
computing the answer."*
