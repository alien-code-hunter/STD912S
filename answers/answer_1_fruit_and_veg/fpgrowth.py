"""
FP-Growth algorithm -- from-scratch implementation.

Same job as apriori.py (find every itemset with support count >=
min_support) but WITHOUT ever generating candidate itemsets. Instead
it compresses dataset.csv into one tree (the FP-tree) in two scans,
then mines that tree recursively.

  PASS 1 (one DB scan): count every item. Drop anything below
  min_support. Sort what's left, most frequent first.

  PASS 2 (one DB scan): for each transaction, keep only the frequent
  items, sort them into that same global order, and walk them down
  from the tree's root -- reuse a branch if one already matches
  (bump its count), otherwise create a new branch.

  MINING (no more DB scans, just walking the tree): for each item,
  starting with the LEAST frequent, look at every root-to-node path
  that ends in that item -- its "conditional pattern base". Build a
  small FP-tree out of just those paths (a "conditional FP-tree") and
  recurse.

This file is self-contained: it only reads dataset.csv from its own
folder. It does not import anything from any other answer folder.
"""

import csv
import os
from collections import defaultdict


def load_transactions(path):
    transactions = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            row = [item.strip() for item in row if item.strip()]
            if row:
                transactions.append(row)
    return transactions


class FPNode:
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item = item
        self.count = 0
        self.parent = parent
        self.children = {}
        self.link = None

def order_frequent_items(transactions, min_support):
    counts = defaultdict(int)
    for t in transactions:
        for item in t:
            counts[item] += 1
    frequent = {item: c for item, c in counts.items() if c >= min_support}
    order = sorted(frequent, key=lambda item: (-frequent[item], item))
    return frequent, order


def insert_transaction(items, node, header_table):
    if not items:
        return
    first, rest = items[0], items[1:]
    if first in node.children:
        child = node.children[first]
    else:
        child = FPNode(first, node)
        node.children[first] = child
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
    lines = []
    if node.item is not None:
        lines.append(f"{prefix}{node.item}:{node.count}")
        prefix += "    "
    for child in node.children.values():
        lines.extend(ascii_tree(child, prefix))
    return lines


def conditional_pattern_base(item, header_table):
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
    items_by_freq_asc = sorted(
        header_table.keys(),
        key=lambda i: sum(n.count for n in _walk(header_table[i])),
    )
    for item in items_by_freq_asc:
        support = sum(n.count for n in _walk(header_table[item]))
        new_itemset = frozenset(suffix | {item})
        frequent_itemsets[new_itemset] = support

        base = conditional_pattern_base(item, header_table)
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
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")
    frequent = fpgrowth(transactions, min_support, verbose=True)

    print("All frequent itemsets found by FP-Growth:")
    for iset, cnt in sorted(frequent.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
