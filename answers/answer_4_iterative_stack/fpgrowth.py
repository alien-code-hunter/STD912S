"""
FP-Growth algorithm -- ITERATIVE / STACK-BASED implementation.

Same algorithm and same dataset.csv as the other three answer folders,
but this one deliberately avoids Python recursion entirely, in both
building the tree AND mining it, and uses an explicit stack (a plain
list used with .append()/.pop()) instead.

Why this is a real, different implementation choice and not just a
style preference: the other three answers' mining step calls itself
recursively once per conditional sub-tree, so the recursion depth grows
with how many items deep the frequent itemsets go. That is harmless
here (this dataset is tiny), but on a wide, deep FP-tree built from a
large real dataset it can approach Python's default recursion limit
(sys.getrecursionlimit(), usually 1000) and adds real function-call
overhead. Trading recursive calls for an explicit stack removes both
concerns, at the cost of managing the "what's left to process" list by
hand instead of letting the call stack do it.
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


class FPNode:
    """One node in the FP-tree. Same shape/role as the other answers'
    node -- what's different in this folder is how the tree gets built
    and mined (loops + an explicit stack, no recursion), not the node
    itself."""

    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item = item          # item name (None only for the invisible root)
        self.count = 0            # transactions passing through this exact node
        self.parent = parent      # node one level up, for walking back to build a conditional pattern base
        self.children = {}        # item -> FPNode
        self.link = None          # next node elsewhere in the tree carrying the same item


def build_tree(transactions, min_support):
    """PASS 1 (one scan): count every item, keep only the frequent
    ones, fix a global item order (most frequent first, ties broken by
    which item appeared FIRST in the transaction data). PASS 2 (one
    scan): insert each transaction -- with a plain `for` loop walking
    down the tree one item at a time, instead of a recursive helper
    function. A single transaction's insert is naturally linear (item
    1, then item 2, then item 3...) so a loop is a direct, honest fit
    -- no stack needed for this part, only for mining below."""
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

    # Keep only items meeting min_support -- rarer items can never be
    # part of a frequent itemset.
    frequent_items = {i: c for i, c in item_counts.items() if c >= min_support}

    # Decide the GLOBAL item order every transaction gets sorted into:
    # most frequent first. Ties (equal counts) are broken by
    # first_seen -- whichever item showed up earliest in the data wins
    # -- rather than alphabetically, so the tree matches the order the
    # assignment's own dataset already lists items in (T1: "Bread,
    # Milk, Butter"). This shared order is why transactions sharing
    # their most frequent items end up sharing a branch.
    order = sorted(frequent_items, key=lambda i: (-frequent_items[i], first_seen[i]))
    rank = {item: position for position, item in enumerate(order)}   # item -> position, for fast sorting
    header_table = {item: None for item in order}   # filled in as nodes get created below

    # --- PASS 2: insert every transaction into the tree ---
    root = FPNode(None, None)
    for t in transactions:
        # Keep only frequent items, sorted into the shared order.
        items = [i for i in t if i in frequent_items]
        items.sort(key=lambda i: rank[i])

        # Walk down the tree one item at a time with a plain loop --
        # this is the part that's recursive in the other three
        # answers' _insert() helper; here it's just a `for` loop
        # because a single transaction's path is inherently linear
        # (no branching decision needs a stack).
        node = root
        for item in items:            # <-- loop, not recursion
            if item in node.children:
                # Branch already exists -- reuse it.
                child = node.children[item]
            else:
                # First transaction to take this path -- create the
                # node and register it in the header table's linked
                # list right away.
                child = FPNode(item, node)
                node.children[item] = child
                if header_table[item] is None:
                    header_table[item] = child   # first node for this item becomes the head of the chain
                else:
                    # Walk to the end of the existing chain and attach there.
                    last = header_table[item]
                    while last.link is not None:
                        last = last.link
                    last.link = child
            child.count += 1
            node = child   # move one level deeper for the next item in this transaction

    return root, header_table


def _nodes_for(item, header_table):
    """Every FPNode carrying this item, via the header table's linked
    list -- a generator, so callers can iterate without building a full
    list up front."""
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
        path = []
        parent = node.parent
        while parent is not None and parent.item is not None:   # loop, not recursion
            path.append(parent.item)
            parent = parent.parent
        path.reverse()   # built root-ward (closest node first); reverse so it reads root -> ... -> just-before-this-node
        if path:          # a node directly under the root has nothing to combine `item` with
            base.append((path, node.count))
    return base


def mine_iterative(root_header_table, min_support):
    """Find every frequent itemset WITHOUT any recursive function
    calls. Instead of `mine(conditional_header_table, ...)` calling
    itself, each conditional sub-problem (a header table + the item
    prefix, i.e. "suffix", that got us here) is pushed onto an explicit
    work stack, and the `while stack:` loop below keeps pulling work
    off it until there's none left -- a manual stand-in for what the
    Python call stack does automatically in a recursive version.
    """
    results = {}

    # Every entry on this stack is one "sub-problem" still to mine: a
    # header table to look at, plus the itemset "suffix" that led to
    # it (empty on the very first entry -- the whole original tree).
    work_stack = [(root_header_table, frozenset())]

    while work_stack:
        # .pop() removes and returns the LAST item added -- this makes
        # `work_stack` a LIFO stack, so we fully process one branch of
        # the "mining tree" (in the recursive sense, not the FP-tree)
        # before backtracking, similar order to how recursion would
        # visit things, just made explicit.
        header_table, suffix = work_stack.pop()

        # Process items least-frequent-first, exactly like the
        # recursive answers -- keeps every conditional pattern base
        # built below as small as possible.
        items_by_support_ascending = sorted(header_table, key=lambda i: support_of(i, header_table))

        for item in items_by_support_ascending:
            support = support_of(item, header_table)

            # `suffix` plus this item is always a frequent itemset in
            # its own right -- record it immediately.
            itemset = frozenset(suffix | {item})
            results[itemset] = support

            base = conditional_pattern_base(item, header_table)

            # Turn the weighted paths back into plain "pretend
            # transactions" so build_tree() can consume them like raw
            # input data.
            conditional_transactions = []
            for path, count in base:
                conditional_transactions.extend([path] * count)

            if conditional_transactions:
                _, conditional_header_table = build_tree(conditional_transactions, min_support)
                if conditional_header_table:
                    # Instead of recursing right here (`mine(...)`
                    # calling itself), queue this sub-problem for later
                    # -- it'll be popped and processed on some future
                    # iteration of the `while work_stack:` loop above.
                    work_stack.append((conditional_header_table, suffix | {item}))

    return results


def ascii_tree(node, prefix=""):
    """Printing the tree IS naturally recursive (a tree is a
    recursive data structure), so this one helper stays recursive for
    clarity -- the "no recursion" rule above applies to the FP-Growth
    algorithm itself (build + mine), not incidentally to every
    function in the file."""
    lines = []
    if node.item is not None:   # skip the invisible root
        lines.append(f"{prefix}{node.item}:{node.count}")
        prefix += "    "        # each level of depth indents 4 more spaces
    for child in node.children.values():
        lines.extend(ascii_tree(child, prefix))
    return lines


# Only runs when this file is executed directly (`python fpgrowth.py`),
# not when imported elsewhere (e.g. by draw_tree.py or apriori.py's
# cross-check).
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

    # Mine it iteratively (no recursion, no more database scans --
    # everything below comes from walking the tree already built above).
    print("\nAll frequent itemsets found by FP-Growth (iterative/stack-based implementation):")
    results = mine_iterative(header_table, min_support)
    # Sort by itemset size first, then alphabetically within a size, to
    # line up with the table in ANSWER.md.
    for iset, cnt in sorted(results.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
