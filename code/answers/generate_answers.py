"""
Generates 4 complete, independently-verified "answers" to Assignment 1,
each on its own dataset, as markdown files under docs/answers/.

Every number in the generated files comes straight out of running the
real algorithms (apriori.py / fpgrowth.py) plus the diagnostic logic
below (which exposes the *steps* those algorithms take: which candidates
got pruned and why, the FP-tree's header table, the conditional-pattern
-base trace) -- nothing here is hand-typed arithmetic, so it can't
contain a hand-calculation slip.

Run: python code/answers/generate_answers.py
"""

import itertools
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from apriori import apriori  # noqa: E402  (used only for the final cross-check)
from fpgrowth import (  # noqa: E402
    build_fptree,
    ascii_tree,
    fpgrowth,
)


# --------------------------------------------------------------------------
# Apriori, instrumented to explain every candidate/prune/count decision.
# --------------------------------------------------------------------------

def apriori_explained(transactions, min_support):
    """Returns a list of "levels". Level 1 is special (no pruning, just
    raw item counts). Each later level records: the raw joined
    candidates, which were pruned (and why), which were counted, and
    which of those turned out frequent."""
    levels = []

    c1 = Counter()
    for t in transactions:
        for item in t:
            c1[frozenset([item])] += 1
    l1 = {iset: c for iset, c in c1.items() if c >= min_support}
    levels.append({
        "k": 1,
        "counts": dict(c1),
        "frequent": l1,
    })

    prev_L = l1
    k = 2
    while prev_L:
        prev_items = list(prev_L.keys())
        pruned_out = []
        raw_candidates = []

        if k == 2:
            # every pair of frequent 1-itemsets is a valid candidate --
            # there's nothing smaller than a single item to prune against.
            for i in range(len(prev_items)):
                for j in range(i + 1, len(prev_items)):
                    raw_candidates.append(prev_items[i] | prev_items[j])
        else:
            raw_joins = set()
            for i in range(len(prev_items)):
                for j in range(i + 1, len(prev_items)):
                    union = prev_items[i] | prev_items[j]
                    if len(union) == k:
                        raw_joins.add(union)
            for cand in raw_joins:
                subsets = [frozenset(s) for s in itertools.combinations(cand, k - 1)]
                missing = [s for s in subsets if s not in prev_L]
                if missing:
                    pruned_out.append((cand, missing))
                else:
                    raw_candidates.append(cand)

        counts = {c: 0 for c in raw_candidates}
        for t in transactions:
            ts = set(t)
            for c in raw_candidates:
                if c.issubset(ts):
                    counts[c] += 1
        frequent = {c: cnt for c, cnt in counts.items() if cnt >= min_support}

        levels.append({
            "k": k,
            "raw_candidates": raw_candidates,
            "pruned_out": pruned_out,
            "counts": counts,
            "frequent": frequent,
        })

        if not raw_candidates:
            break
        prev_L = frequent
        k += 1

    return levels


def fmt_iset(iset):
    return ", ".join(sorted(iset))


def render_apriori_md(levels, min_support):
    out = []
    total_scans = 0
    total_candidates = 0

    for level in levels:
        k = level["k"]
        if k == 1:
            total_scans += 1
            total_candidates += len(level["counts"])
            out.append(f"**C1 -> L1** (scan {total_scans} -- count every single item):\n")
            out.append("| Item | Count | Frequent (>= %d)? |" % min_support)
            out.append("|---|---|---|")
            for iset, c in sorted(level["counts"].items(), key=lambda x: (-x[1], fmt_iset(x[0]))):
                mark = "yes" if c >= min_support else "no (dropped)"
                out.append(f"| {fmt_iset(iset)} | {c} | {mark} |")
            out.append("")
            continue

        total_scans += 1
        total_candidates += len(level.get("raw_candidates", [])) + sum(
            1 for _ in level.get("pruned_out", [])
        )
        out.append(f"**C{k} -> L{k}** (scan {total_scans}):\n")

        if level["pruned_out"]:
            out.append(
                f"First, prune: a candidate {k}-itemset only gets counted if "
                f"*every* one of its {k-1}-item subsets was already frequent "
                f"in L{k-1}. These were thrown out before counting:\n"
            )
            out.append(f"| Candidate | Missing subset(s) |")
            out.append("|---|---|")
            for cand, missing in sorted(level["pruned_out"], key=lambda x: fmt_iset(x[0])):
                missing_str = "; ".join(f"{{{fmt_iset(m)}}}" for m in missing)
                out.append(f"| {fmt_iset(cand)} | {missing_str} |")
            out.append("")

        if level["raw_candidates"]:
            out.append("Survivors get counted against the data:\n")
            out.append("| Candidate | Count | Frequent? |")
            out.append("|---|---|---|")
            for cand, c in sorted(level["counts"].items(), key=lambda x: (-x[1], fmt_iset(x[0]))):
                mark = "yes" if c >= min_support else "no"
                out.append(f"| {fmt_iset(cand)} | {c} | {mark} |")
            out.append("")

        if not level["frequent"]:
            out.append(f"No frequent {k}-itemsets survive -- Apriori stops here.\n")

    all_frequent = {}
    for level in levels:
        all_frequent.update(level["frequent"])

    out.append(
        f"**Result: {len(all_frequent)} frequent itemsets total, found in "
        f"{total_scans} database scans, after generating {total_candidates} "
        f"candidates.**\n"
    )
    return "\n".join(out), all_frequent, total_scans, total_candidates


# --------------------------------------------------------------------------
# FP-Growth, instrumented to show the header table and the mining trace.
# --------------------------------------------------------------------------

def node_prefix_path(node):
    """Root-to-parent item path for a node (excludes the node's own item
    and the invisible root)."""
    path = []
    p = node.parent
    while p is not None and p.item is not None:
        path.append(p.item)
        p = p.parent
    return list(reversed(path))


def render_header_table_md(header_table):
    out = ["| Item | Node chain (path -> count) |", "|---|---|"]
    for item, node in header_table.items():
        chains = []
        n = node
        while n is not None:
            prefix = node_prefix_path(n)
            prefix_str = "root" if not prefix else " -> ".join(prefix)
            chains.append(f"({prefix_str}) {item}:{n.count}")
            n = n.link
        out.append(f"| {item} | {' ; '.join(chains)} |")
    return "\n".join(out)


def conditional_pattern_base(item, header_table):
    paths = []
    node = header_table[item]
    while node is not None:
        prefix = node_prefix_path(node)
        if prefix:
            paths.append((prefix, node.count))
        node = node.link
    return paths


def mine_tree_traced(header_table, min_support, suffix, results, lines, depth=0):
    def total_count(item):
        n = header_table[item]
        s = 0
        while n is not None:
            s += n.count
            n = n.link
        return s

    items_asc = sorted(header_table.keys(), key=lambda i: total_count(i))
    indent = "  " * depth
    for item in items_asc:
        support = total_count(item)
        itemset = frozenset(suffix | {item})
        results[itemset] = support
        base = conditional_pattern_base(item, header_table)
        base_str = "; ".join(f"{{{', '.join(p)}}}:{c}" for p, c in base) or "(none -- item sits at the root)"
        lines.append(
            f"{indent}- mine **{item}** (suffix so far: {{{fmt_iset(suffix) or '-'}}}) "
            f"-> support {support} -> frequent itemset **{{{fmt_iset(itemset)}}} : {support}**"
        )
        lines.append(f"{indent}  conditional pattern base: {base_str}")

        cond_transactions = []
        for path, count in base:
            cond_transactions.extend([path] * count)
        cond_root, cond_header = build_fptree(cond_transactions, min_support)
        if cond_root is not None and cond_header:
            mine_tree_traced(cond_header, min_support, suffix | {item}, results, lines, depth + 1)


def render_fptree_md(transactions, min_support):
    root, header_table = build_fptree(transactions, min_support)
    out = []
    out.append("FP-tree (item:count, indented by depth):\n")
    out.append("```")
    out.append("Root")
    for line in ascii_tree(root):
        out.append(line)
    out.append("```\n")
    out.append("Header table (every occurrence of each item, with its path from the root):\n")
    out.append(render_header_table_md(header_table))
    out.append("")

    results = {}
    trace_lines = []
    mine_tree_traced(header_table, min_support, frozenset(), results, trace_lines)
    out.append("Mining trace (least frequent item first, recursing into each conditional tree):\n")
    out.extend(trace_lines)
    out.append("")
    out.append(f"**Result: {len(results)} frequent itemsets total, in 2 database scans "
                f"(one to count items, one to build the tree), 0 candidates generated.**\n")
    return "\n".join(out), results


# --------------------------------------------------------------------------
# Performance table + full answer assembly
# --------------------------------------------------------------------------

def render_performance_md(a_scans, a_cands, a_n, f_scans, f_cands, f_n):
    return "\n".join([
        "| Metric | Apriori | FP-Growth |",
        "|---|---|---|",
        f"| Database scans | {a_scans} | {f_scans} |",
        f"| Candidate itemsets generated | {a_cands} | {f_cands} |",
        f"| Frequent itemsets found | {a_n} | {f_n} |",
        "| Core data structure | flat candidate lists, rebuilt every level | one compressed prefix tree, built once |",
        "| Repeats DB scan per itemset size? | yes | no (2 scans total, regardless of itemset size) |",
    ])


def build_answer(title, story, transactions, min_support, items_line):
    apriori_md, apriori_freq, a_scans, a_cands = render_apriori_md(
        apriori_explained(transactions, min_support), min_support
    )
    fptree_md, fp_freq = render_fptree_md(transactions, min_support)

    # cross-check against the plain (non-instrumented) implementations too
    check_apriori = apriori(transactions, min_support)
    check_fp = fpgrowth(transactions, min_support)
    assert apriori_freq == check_apriori, "explained apriori disagrees with apriori.py"
    assert fp_freq == check_fp, "traced fpgrowth disagrees with fpgrowth.py"
    assert apriori_freq == fp_freq, f"{title}: Apriori and FP-Growth disagree!"

    perf_md = render_performance_md(
        a_scans, a_cands, len(apriori_freq), 2, 0, len(fp_freq)
    )

    txn_lines = "\n".join(f"T{i+1}: {', '.join(t)}" for i, t in enumerate(transactions))

    final_table = "\n".join(
        ["| Itemset | Support count |", "|---|---|"]
        + [f"| {{{fmt_iset(iset)}}} | {cnt} |"
           for iset, cnt in sorted(apriori_freq.items(), key=lambda x: (len(x[0]), fmt_iset(x[0])))]
    )

    txn_repr = "[\n" + "".join(f"    {t!r},\n" for t in transactions) + "]"
    code_block = f'''```python
transactions = {txn_repr}
min_support = {min_support}

from apriori import apriori
from fpgrowth import fpgrowth

apriori_result = apriori(transactions, min_support, verbose=True)
fpgrowth_result = fpgrowth(transactions, min_support, verbose=True)

assert apriori_result == fpgrowth_result  # both algorithms must agree
```

(`apriori()` and `fpgrowth()` are the from-scratch implementations in
`code/apriori.py` and `code/fpgrowth.py` -- this dataset is just dropped
into them. See those files for the full algorithm code with comments.)
'''

    return f"""# Assignment 1 -- Answer: {title}

{story}

**Items:** {items_line}
**Transactions:** {len(transactions)}
**Minimum support count:** {min_support}

```
{txn_lines}
```

---

## Part 1 -- Apriori (manual calculation)

{apriori_md}

---

## Part 2 -- FP-Growth (manual calculation + FP-tree)

{fptree_md}

---

## Part 3 -- Final frequent itemsets (both algorithms agree)

{final_table}

---

## Part 4 -- Python implementation

{code_block}

---

## Part 5 -- Performance comparison

{perf_md}

Apriori re-scans the transaction list once per itemset size and spends time
generating and discarding candidates that turn out infrequent. FP-Growth
scans the data exactly twice, builds one compressed tree, and then finds
every frequent itemset by walking that tree -- no candidate generation at
all. Both land on the exact same {len(apriori_freq)} frequent itemsets; the
difference is entirely in *how much work* it takes to get there, which only
starts to matter once the transaction list gets much larger than this
teaching-sized example.
"""


# --------------------------------------------------------------------------
# The 4 datasets
# --------------------------------------------------------------------------

DATASETS = [
    dict(
        filename="answer_1_fruit_and_veg.md",
        title="Fruit & Veg Stall",
        items_line="Apple, Banana, Orange, Spinach, Carrot, Yogurt",
        story="A small fruit-and-veg stall's basket data for one morning.",
        min_support=2,
        transactions=[
            ["Apple", "Banana", "Yogurt"],
            ["Apple", "Orange", "Carrot"],
            ["Banana", "Spinach", "Carrot"],
            ["Apple", "Banana", "Carrot", "Yogurt"],
            ["Apple", "Banana", "Orange", "Carrot"],
            ["Banana", "Carrot", "Yogurt"],
        ],
    ),
    dict(
        filename="answer_2_bakery_and_breakfast.md",
        title="Bakery & Breakfast Counter",
        items_line="Bread, Butter, Jam, Coffee, Sugar, Cereal, Milk",
        story="A bakery counter that also sells breakfast basics.",
        min_support=2,
        transactions=[
            ["Bread", "Butter"],
            ["Bread", "Butter", "Jam"],
            ["Coffee", "Sugar", "Milk"],
            ["Bread", "Butter", "Jam", "Coffee"],
            ["Cereal", "Milk", "Sugar"],
            ["Bread", "Coffee", "Sugar"],
            ["Bread", "Butter", "Coffee"],
        ],
    ),
    dict(
        filename="answer_3_household_cleaning.md",
        title="Household Cleaning Aisle",
        items_line="Soap, Detergent, Sponge, Bleach, Gloves, PaperTowel",
        story="Basket data from the household-cleaning aisle.",
        min_support=2,
        transactions=[
            ["Soap", "Detergent"],
            ["Detergent", "Sponge", "Gloves"],
            ["Soap", "Bleach", "Gloves"],
            ["Detergent", "Sponge", "PaperTowel"],
            ["Soap", "Detergent", "Sponge", "Gloves"],
            ["Detergent", "Sponge", "Gloves", "PaperTowel"],
        ],
    ),
    dict(
        filename="answer_4_snacks_and_drinks.md",
        title="Snacks & Drinks Kiosk",
        items_line="Chips, Soda, Chocolate, Popcorn, Juice, Cookies, IceCream",
        story="A kiosk selling snacks and drinks near a cinema.",
        min_support=2,
        transactions=[
            ["Chips", "Soda"],
            ["Chocolate", "Cookies"],
            ["Chips", "Soda", "Popcorn"],
            ["Juice", "IceCream"],
            ["Chips", "Chocolate", "Cookies"],
            ["Chips", "Soda", "Popcorn", "Juice"],
            ["Chocolate", "Cookies", "IceCream"],
            ["Chips", "Soda", "Chocolate"],
        ],
    ),
]


def main():
    out_dir = os.path.join(os.path.dirname(__file__), "..", "..", "docs", "answers")
    out_dir = os.path.normpath(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    for spec in DATASETS:
        md = build_answer(
            spec["title"], spec["story"], spec["transactions"],
            spec["min_support"], spec["items_line"],
        )
        path = os.path.join(out_dir, spec["filename"])
        with open(path, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
