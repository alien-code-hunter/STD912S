"""
FP-Growth algorithm - from-scratch implementation for teaching.

Same job as apriori.py (find every itemset with support count >=
min_support) but WITHOUT ever generating candidate itemsets. Instead
it compresses the whole database into one tree (the FP-tree) in two
scans, then mines that tree recursively.

Talk through it in this order with students:

  PASS 1 (one DB scan): count every item. Drop anything below
  min_support. Sort what's left, most frequent first -> this order
  matters for the whole algorithm and is why FP-Growth only needs
  2 scans total.

  PASS 2 (one DB scan): for each transaction, keep only the frequent
  items, sort them into that same global order, and walk them down
  from the tree's root -- reuse a branch if one already matches
  (bump its count), otherwise create a new branch. Transactions that
  start with the same frequent items share a path -> that sharing IS
  the compression.

  MINING (no more DB scans, just walking the tree): for each item,
  starting with the LEAST frequent, look at every root-to-node path
  that ends in that item -- its "conditional pattern base". Build a
  small FP-tree out of just those paths (a "conditional FP-tree") and
  recurse. Every path you can still find there, combined with the
  item you started from, is a frequent itemset.
"""

from collections import defaultdict


class FPNode:
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item = item
        self.count = 0
        self.parent = parent
        self.children = {}   # item -> FPNode
        self.link = None     # next node with the same item (header table linked list)


def order_frequent_items(transactions, min_support):
    """PASS 1: item -> support count, frequent items only, sorted by
    descending count (ties broken alphabetically so results are
    reproducible -- point this out, it's a real implementation detail
    that affects what the tree looks like, not what itemsets it finds)."""
    counts = defaultdict(int)
    for t in transactions:
        for item in t:
            counts[item] += 1
    frequent = {item: c for item, c in counts.items() if c >= min_support}
    order = sorted(frequent, key=lambda item: (-frequent[item], item))
    return frequent, order


def insert_transaction(items, node, header_table):
    """PASS 2 helper: walk/extend one root-to-leaf path for one transaction."""
    if not items:
        return
    first, rest = items[0], items[1:]
    if first in node.children:
        child = node.children[first]
    else:
        child = FPNode(first, node)
        node.children[first] = child
        # splice into the header table's linked list for this item
        if header_table[first] is None:
            header_table[first] = child
        else:
            n = header_table[first]
            while n.link is not None:
                n = n.link
            n.link = child
    child.count += 1
    insert_transaction(rest, child, header_table)


def build_fptree(transactions, min_support):
    frequent, order = order_frequent_items(transactions, min_support)
    if not order:
        return None, {}
    rank = {item: i for i, item in enumerate(order)}
    header_table = {item: None for item in order}

    root = FPNode(None, None)
    for t in transactions:
        items = [i for i in t if i in frequent]
        items.sort(key=lambda i: rank[i])
        insert_transaction(items, root, header_table)

    return root, header_table


def ascii_tree(node, prefix=""):
    """Small helper so you can print the tree structure to compare
    against what students drew by hand."""
    lines = []
    if node.item is not None:
        lines.append(f"{prefix}{node.item}:{node.count}")
        prefix += "    "
    for child in node.children.values():
        lines.extend(ascii_tree(child, prefix))
    return lines


def conditional_pattern_base(item, header_table):
    """All root-to-parent prefix paths that lead to `item`, each
    weighted by that occurrence's count."""
    paths = []
    node = header_table[item]
    while node is not None:
        path = []
        parent = node.parent
        while parent is not None and parent.item is not None:
            path.append(parent.item)
            parent = parent.parent
        if path:
            paths.append((list(reversed(path)), node.count))
        node = node.link
    return paths


def mine_tree(header_table, min_support, suffix, frequent_itemsets):
    # Mine starting from the LEAST frequent item upward.
    items_by_freq_asc = sorted(
        header_table.keys(),
        key=lambda i: sum(n.count for n in _walk(header_table[i])),
    )
    for item in items_by_freq_asc:
        support = sum(n.count for n in _walk(header_table[item]))
        new_itemset = frozenset(suffix | {item})
        frequent_itemsets[new_itemset] = support

        base = conditional_pattern_base(item, header_table)
        # Build a conditional FP-tree from the (weighted) prefix paths.
        cond_transactions = []
        for path, count in base:
            cond_transactions.extend([path] * count)

        cond_root, cond_header = build_fptree(cond_transactions, min_support)
        if cond_root is not None and cond_header:
            mine_tree(cond_header, min_support, suffix | {item}, frequent_itemsets)


def _walk(node):
    while node is not None:
        yield node
        node = node.link


def fpgrowth(transactions, min_support, verbose=False):
    """Returns {frozenset(itemset): support_count} for every frequent
    itemset (matches apriori()'s return shape so results can be
    diffed directly)."""
    root, header_table = build_fptree(transactions, min_support)
    if verbose and root is not None:
        print("FP-tree (item:count, indented by depth):")
        for line in ascii_tree(root):
            print(" ", line)
        print()

    frequent_itemsets = {}
    if root is not None:
        mine_tree(header_table, min_support, frozenset(), frequent_itemsets)
    return frequent_itemsets


if __name__ == "__main__":
    # Same teaching dataset as apriori.py, so the two outputs can be
    # compared directly.
    transactions = [
        ["Bread", "Milk"],
        ["Bread", "Diaper", "Beer", "Eggs"],
        ["Milk", "Diaper", "Beer", "Cola"],
        ["Bread", "Milk", "Diaper", "Beer"],
        ["Bread", "Milk", "Diaper", "Cola"],
    ]

    min_support = 2
    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")
    frequent = fpgrowth(transactions, min_support, verbose=True)

    print("All frequent itemsets found by FP-Growth:")
    for iset, cnt in sorted(frequent.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
