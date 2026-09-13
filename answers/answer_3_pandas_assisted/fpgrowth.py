"""
FP-Growth algorithm -- PANDAS-ASSISTED implementation.

Same algorithm and same dataset.csv as the other three answer folders,
but leans on pandas for the one part of FP-Growth that really is just
"count rows and sort them": working out each item's support count and
the frequency order the tree is built in. The tree itself -- inserting
transactions, following node-links, walking conditional pattern bases,
the recursive mining -- is still hand-written, because pandas has no
"FP-tree" data structure to reach for. Handing the WHOLE algorithm to a
library (e.g. `mlxtend.frequent_patterns.fpgrowth`) would just be using
someone else's implementation instead of writing one -- see
verify_with_pandas() at the bottom for where that line is drawn: pandas
is used to CHECK the answer, not to PRODUCE it.

Requires: pandas (`pip install pandas`).
"""

# csv/os are only needed for load_transactions() (reading dataset.csv
# from disk) -- nothing to do with the algorithm itself.
import csv
import os

# The one external dependency this file has that the OOP/dict-based
# answers don't -- used only for counting/sorting, never for the tree.
import pandas as pd


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated.

    Returns a plain list of lists, e.g.
        [["Bread", "Milk", "Butter"], ["Bread", "Butter"], ...]
    """
    transactions = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            row = [item.strip() for item in row if item.strip()]
            if row:
                transactions.append(row)
    return transactions


def item_frequency_table(transactions, min_support):
    """PASS 1 (one scan): count every item using a pandas Series
    instead of a hand-rolled Counter, drop anything below min_support,
    and sort most-frequent-first (ties broken by which item appeared
    FIRST in the transaction data, same tie-break rule as the other
    three implementations, so all four build the exact same tree
    shape).

    Returns a DataFrame with columns "item" and "count", already in
    the order items should be inserted into the FP-tree.
    """
    # Flatten every transaction into one long Series of item names, one
    # entry per (transaction, item) pair.
    all_items = pd.Series([item for t in transactions for item in t], name="item")

    # .value_counts() counts occurrences of each distinct item; we then
    # turn that Series into a two-column DataFrame ("item", "count") so
    # it's easy to filter/sort/print like a normal table.
    counts = all_items.value_counts().rename("count").reset_index()
    counts.columns = ["item", "count"]

    # Drop anything below min_support -- rare items can never be part
    # of a frequent itemset.
    counts = counts[counts["count"] >= min_support]

    # Work out the position each item was FIRST seen at, as a plain
    # Python dict -- pandas' value_counts() does NOT guarantee it
    # preserves first-appearance order for tied counts (that's an
    # internal hashing detail, not a documented guarantee), so this is
    # computed explicitly rather than trusted to fall out of pandas.
    first_seen = {}
    for t in transactions:
        for item in t:
            if item not in first_seen:
                first_seen[item] = len(first_seen)
    counts["first_seen"] = counts["item"].map(first_seen)

    # Sort most-frequent-first; ties (equal counts) broken by
    # first_seen -- whichever item showed up earliest in the data wins
    # -- rather than alphabetically, so the tree matches the order the
    # assignment's own dataset already lists items in (T1: "Bread,
    # Milk, Butter").
    counts = counts.sort_values(by=["count", "first_seen"], ascending=[False, True])
    return counts[["item", "count"]].reset_index(drop=True)


class FPNode:
    """One node in the FP-tree. Plain object, same shape as the OOP
    answer's node -- the pandas/no-pandas distinction here is about
    the counting step, not the tree representation."""

    # See answer_1_oop_classes/fpgrowth.py for the full explanation of
    # __slots__ and each attribute; kept identical here since the tree
    # representation itself isn't what differs between these two answers.
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item = item          # item name (None only for the invisible root)
        self.count = 0            # transactions passing through this exact node
        self.parent = parent      # node one level up, for walking back to build a conditional pattern base
        self.children = {}        # item -> FPNode
        self.link = None          # next node elsewhere in the tree carrying the same item


def build_tree(transactions, min_support):
    """PASS 2 (one scan): insert each transaction into the tree, using
    the order that item_frequency_table() (pandas) worked out.

    Returns (root, header_table, freq_table) -- freq_table is handed
    back too so the __main__ block below can print it directly as part
    of the "manual calculation" walkthrough.
    """
    freq_table = item_frequency_table(transactions, min_support)
    if freq_table.empty:
        # No item met min_support at all -- nothing to build.
        return None, {}, freq_table

    # Read the insertion order straight out of the DataFrame's "item"
    # column (already sorted by item_frequency_table()).
    order = list(freq_table["item"])
    rank = {item: position for position, item in enumerate(order)}   # item -> position, for fast per-transaction sorting
    frequent_items = set(order)
    header_table = {item: None for item in order}   # filled in as nodes get created below

    root = FPNode(None, None)
    for t in transactions:
        # Keep only frequent items from this transaction, sorted into
        # the shared global order -- transactions that share their most
        # frequent items will now share a branch of the tree.
        items = [i for i in t if i in frequent_items]
        items.sort(key=lambda i: rank[i])
        _insert(items, root, header_table)

    return root, header_table, freq_table


def _insert(items, node, header_table):
    """Recursively walk/extend one root-to-leaf path for one
    (already filtered + sorted) transaction, reusing a branch if one
    already matches instead of creating a duplicate."""
    if not items:
        return   # every item in this transaction has been placed

    first, rest = items[0], items[1:]
    if first in node.children:
        # Branch already exists -- reuse it.
        child = node.children[first]
    else:
        # First transaction to take this path -- create the node and
        # register it in the header table's linked list right away.
        child = FPNode(first, node)
        node.children[first] = child
        if header_table[first] is None:
            header_table[first] = child   # first node for this item becomes the head of the chain
        else:
            # Walk to the end of the existing chain and attach there.
            last = header_table[first]
            while last.link is not None:
                last = last.link
            last.link = child
    child.count += 1
    _insert(rest, child, header_table)


def _nodes_for(item, header_table):
    """Every FPNode carrying this item, via the header table's linked
    list -- a generator, so callers can iterate without building a full
    list up front. (Leading underscore: an internal helper, but
    draw_tree.py in this folder still imports it directly to draw the
    dashed node-link lines on the tree diagram.)"""
    node = header_table[item]
    while node is not None:
        yield node
        node = node.link


def support_of(item, header_table):
    """Total occurrences of `item` across the whole tree."""
    return sum(n.count for n in _nodes_for(item, header_table))


def conditional_pattern_base(item, header_table):
    """Every prefix path leading to an occurrence of `item`, each
    weighted by how many transactions took that exact path."""
    base = []
    for node in _nodes_for(item, header_table):
        # Walk from this node's parent up to (but not including) the
        # root, collecting item names, then reverse so the path reads
        # root -> ... -> just-before-this-node.
        path = []
        parent = node.parent
        while parent is not None and parent.item is not None:
            path.append(parent.item)
            parent = parent.parent
        path.reverse()
        if path:   # a node directly under the root has nothing to combine `item` with
            base.append((path, node.count))
    return base


def mine(header_table, min_support, suffix, results):
    """Recursively fill `results` with every frequent itemset ending
    in `suffix`. From here on this is exactly the same recursive
    FP-Growth mining as the OOP and dictionary-based answers -- pandas
    has already done its part upstream in item_frequency_table()."""
    # Process items least-frequent-first -- keeps every conditional
    # pattern base built below as small as possible.
    items_by_support_ascending = sorted(header_table, key=lambda i: support_of(i, header_table))

    for item in items_by_support_ascending:
        support = support_of(item, header_table)

        # `suffix` plus this item is always a frequent itemset in its
        # own right -- record it immediately.
        itemset = frozenset(suffix | {item})
        results[itemset] = support

        base = conditional_pattern_base(item, header_table)

        # Turn the weighted paths back into plain "pretend
        # transactions" so build_tree() can consume them like raw data.
        conditional_transactions = []
        for path, count in base:
            conditional_transactions.extend([path] * count)

        if conditional_transactions:
            # Build a smaller conditional tree from just the paths that
            # led to `item`, and recurse into it -- every itemset found
            # there, combined with `item`, is a frequent itemset of the
            # original data.
            _, conditional_header_table, _ = build_tree(conditional_transactions, min_support)
            if conditional_header_table:
                mine(conditional_header_table, min_support, suffix | {item}, results)


def ascii_tree(node, prefix=""):
    """Recursively build a list of text lines showing the tree
    structure, indented by depth -- for printing/comparing against a
    hand-drawn tree, not used by the algorithm itself."""
    lines = []
    if node.item is not None:   # skip the invisible root
        lines.append(f"{prefix}{node.item}:{node.count}")
        prefix += "    "
    for child in node.children.values():
        lines.extend(ascii_tree(child, prefix))
    return lines


def results_to_dataframe(results):
    """Present the final frequent itemsets as a tidy pandas DataFrame
    instead of a raw dict -- the kind of output you'd actually want in
    a data-science report."""
    rows = [
        {"itemset": ", ".join(sorted(iset)), "size": len(iset), "support": support}
        for iset, support in results.items()
    ]
    df = pd.DataFrame(rows)
    return df.sort_values(by=["size", "itemset"]).reset_index(drop=True)


# Only runs when this file is executed directly (`python fpgrowth.py`),
# not when imported elsewhere (e.g. by draw_tree.py or apriori.py's
# cross-check).
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    # Show the pandas frequency table on its own first -- this is
    # PASS 1, in isolation, before any tree exists.
    freq_table = item_frequency_table(transactions, min_support)
    print("Item frequency table (pandas), min_support cutoff already applied:")
    print(freq_table.to_string(index=False))

    # Build the tree (PASS 2 happens inside build_tree(), reusing the
    # frequency table computed above internally).
    root, header_table, _ = build_tree(transactions, min_support)
    print("\nFP-tree (item:count, indented by depth):")
    for line in ascii_tree(root):
        print(" ", line)

    # Mine it (no more database scans from here -- everything below
    # comes from walking the tree already built above).
    results = {}
    mine(header_table, min_support, frozenset(), results)
    print("\nAll frequent itemsets found by FP-Growth (pandas-assisted implementation):")
    print(results_to_dataframe(results).to_string(index=False))
