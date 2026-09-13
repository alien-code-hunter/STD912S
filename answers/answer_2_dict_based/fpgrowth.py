"""
FP-Growth algorithm -- DICTIONARY-BASED implementation (no custom classes).

Same algorithm and same dataset.csv as the other three answer folders --
this one just avoids defining any classes at all. Every tree node is a
plain Python dict, and "the header table" is a dict of plain lists
instead of a linked list of node objects. This is a more procedural,
beginner-friendly style: useful if you haven't covered classes yet, or
you just find nested dicts easier to reason about than objects.

Trade-off worth knowing: this is a bit more verbose at the call site
(node["count"] instead of node.count) and there's nothing stopping you
from accidentally putting the wrong keys in a node dict, which a class
would catch. In exchange, there's no class boilerplate at all.
"""

# csv/os are only needed for load_transactions() (reading dataset.csv
# from disk) -- nothing to do with the algorithm itself.
import csv
import os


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


def new_node(item, parent):
    """A tree node, as a plain dict instead of a class instance. Keys:
    "item"     -- the item name (None for the invisible root)
    "count"    -- how many transactions pass through this exact node
    "parent"   -- the node dict one level up (None for the root); used
                  to walk back up when building a conditional pattern base
    "children" -- {item: node dict}, this node's direct children
    """
    return {"item": item, "count": 0, "parent": parent, "children": {}}


def build_tree(transactions, min_support):
    """PASS 1 (one scan): count every item, keep only the frequent
    ones, fix a global item order (most frequent first, ties broken by
    which item appeared FIRST in the transaction data). PASS 2 (one
    scan): insert each transaction using that order, reusing a branch
    if one already matches.

    Returns (root_node, header_table). header_table[item] is a LIST of
    every node dict carrying that item -- a plain list standing in for
    what the OOP version does with node.link pointers; same
    information, simpler to write without a node class.
    """
    # --- PASS 1: count every item across every transaction ---
    item_counts = {}
    # Also record the position (0, 1, 2, ...) each item was FIRST seen
    # at -- this breaks ties in the ordering step below. Regular dicts
    # preserve insertion order, so `len(first_seen)` at the moment an
    # item is first added is exactly how many distinct items came
    # before it.
    first_seen = {}
    for t in transactions:
        for item in t:
            item_counts[item] = item_counts.get(item, 0) + 1
            if item not in first_seen:
                first_seen[item] = len(first_seen)

    # Keep only items meeting min_support -- anything rarer can never
    # be part of a frequent itemset.
    frequent_items = {i: c for i, c in item_counts.items() if c >= min_support}

    # Decide the GLOBAL item order every transaction gets sorted into:
    # most frequent first. Ties (equal counts) are broken by
    # first_seen -- whichever item showed up earliest in the data wins
    # -- rather than alphabetically, so the tree matches the order the
    # assignment's own dataset already lists items in (T1: "Bread,
    # Milk, Butter"). This shared order is why transactions that start
    # with the same items end up sharing a branch -- the entire reason
    # FP-Growth only needs 2 scans.
    order = sorted(frequent_items, key=lambda i: (-frequent_items[i], first_seen[i]))
    rank = {item: position for position, item in enumerate(order)}   # item -> its position in that order, for fast sorting

    # Every frequent item starts with an empty list of nodes -- entries
    # get appended to as _insert() creates the first node for each item.
    header_table = {item: [] for item in order}

    # --- PASS 2: insert every transaction into the tree ---
    root = new_node(None, None)
    for t in transactions:
        # Keep only the frequent items from this transaction, sorted
        # into the shared global order.
        items = [i for i in t if i in frequent_items]
        items.sort(key=lambda i: rank[i])
        _insert(items, root, header_table)

    return root, header_table


def _insert(items, node, header_table):
    """Recursively walk/extend one root-to-leaf path for one
    (already filtered + sorted) transaction.

    `items` is whatever's left of this transaction still to be
    inserted; `node` is where we currently are in the tree (starts at
    the root, moves one level down per recursive call).
    """
    if not items:
        # Nothing left to insert -- every item in this transaction has
        # been placed, so this recursive chain is done.
        return

    first, rest = items[0], items[1:]
    if first in node["children"]:
        # This branch already exists (an earlier transaction went this
        # way too) -- reuse it instead of creating a duplicate.
        child = node["children"][first]
    else:
        # First transaction to take this path -- create a brand new
        # node and register it in the header table immediately (only
        # once, at creation time).
        child = new_node(first, node)
        node["children"][first] = child
        header_table[first].append(child)

    # Either way, one more transaction just passed through this node.
    child["count"] += 1
    # Recurse one level deeper with whatever's left of this transaction.
    _insert(rest, child, header_table)


def prefix_path(node):
    """Items from just above this node up to (but not including) the
    root, closest-to-root first -- what a conditional pattern base is
    built out of.

    Example: for the "Milk" node reached via Root -> Bread -> Butter ->
    Milk, this returns ["Bread", "Butter"].
    """
    path = []
    parent = node["parent"]
    # `parent["item"] is not None` stops us before including the
    # invisible root itself (whose item is always None).
    while parent is not None and parent["item"] is not None:
        path.append(parent["item"])
        parent = parent["parent"]
    # Built root-ward (closest node first) -- reverse so it reads
    # root->leaf, matching insertion order.
    return list(reversed(path))


def support_of(item, header_table):
    """Total occurrences of `item` across the WHOLE tree -- add up the
    count on every node dict carrying it."""
    return sum(node["count"] for node in header_table[item])


def conditional_pattern_base(item, header_table):
    """Every prefix path leading to an occurrence of `item`, each
    weighted by how many transactions took that exact path.

    Returns a list of (path, count) pairs -- the data structure the
    whole mining step is built on: for every item, look at everything
    that came before it on every path that reaches it.
    """
    base = []
    for node in header_table[item]:
        path = prefix_path(node)
        # A node with an empty prefix path sits directly under the
        # root -- nothing to combine `item` with, so skip it.
        if path:
            base.append((path, node["count"]))
    return base


def mine(header_table, min_support, suffix, results):
    """Recursively fill `results` ({frozenset: support}) with every
    frequent itemset ending in `suffix`. Processes the LEAST frequent
    item in this (sub-)table first, exactly like the other three
    implementations -- only the data structures underneath differ.

    `results` is passed in and mutated in place (rather than returned
    and merged) so every recursive call anywhere in the whole mining
    process shares the exact same dict.
    """
    # Process items least-frequent-first -- keeps every conditional
    # pattern base built below as small as possible.
    items_by_support_ascending = sorted(header_table, key=lambda i: support_of(i, header_table))

    for item in items_by_support_ascending:
        support = support_of(item, header_table)

        # `suffix` plus this single item is ALWAYS a frequent itemset
        # (we already know `item` meets min_support, since it's in
        # this table at all) -- record it immediately.
        itemset = frozenset(suffix | {item})
        results[itemset] = support

        # Gather every prefix path leading to this item, weighted by
        # how many transactions took it.
        base = conditional_pattern_base(item, header_table)

        # Turn the weighted paths back into plain "pretend
        # transactions" (a path with weight 2 becomes two copies) so
        # build_tree() can consume it exactly like raw input data.
        conditional_transactions = []
        for path, count in base:
            conditional_transactions.extend([path] * count)

        if conditional_transactions:
            # Build a brand new, smaller tree from JUST the paths that
            # led to `item` -- everything that tends to co-occur with
            # it. This conditional tree might end up with zero, one, or
            # several frequent items in its own header table.
            _, conditional_header_table = build_tree(conditional_transactions, min_support)
            if conditional_header_table:
                # Recurse: every frequent itemset found inside this
                # conditional tree, combined with `item` (and whatever
                # suffix got us here), is itself a frequent itemset of
                # the original data -- no candidate generation needed.
                mine(conditional_header_table, min_support, suffix | {item}, results)


def ascii_tree(node, prefix=""):
    """Recursively build a list of text lines showing the tree
    structure, indented by depth -- purely for printing/comparing
    against a hand-drawn tree, not used by the algorithm itself."""
    lines = []
    if node["item"] is not None:   # skip the invisible root, only print real items
        lines.append(f"{prefix}{node['item']}:{node['count']}")
        prefix += "    "           # each level of depth indents 4 more spaces
    for child in node["children"].values():
        lines.extend(ascii_tree(child, prefix))
    return lines


# Only runs when this file is executed directly (`python fpgrowth.py`),
# not when imported elsewhere (e.g. by draw_tree.py).
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    # Build the tree (both database scans happen inside build_tree()).
    root, header_table = build_tree(transactions, min_support)
    print("FP-tree (item:count, indented by depth):")
    for line in ascii_tree(root):
        print(" ", line)

    # Mine it (no more database scans from here -- everything below
    # comes from walking the tree already built above).
    print("\nAll frequent itemsets found by FP-Growth (dictionary-based implementation):")
    results = {}
    mine(header_table, min_support, frozenset(), results)
    # Sort by itemset size first, then alphabetically within a size, to
    # line up with the table in ANSWER.md.
    for iset, cnt in sorted(results.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
