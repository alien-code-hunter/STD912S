import csv
import os


def load_transactions(path):
    """Read dataset.csv: one transaction per row, items comma-separated."""
    transactions = []

    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.reader(f):
            row = [item.strip() for item in row if item.strip()]

            if row:
                transactions.append(row)

    return transactions


def new_node(item, parent):
    """Create a tree node as a plain dictionary."""
    return {
        "item": item,
        "count": 0,
        "parent": parent,
        "children": {}
    }


def build_tree(transactions, min_support):
    """Build the FP-tree and header table."""
    item_counts = {}
    first_seen = {}

    for t in transactions:
        for item in t:
            item_counts[item] = item_counts.get(item, 0) + 1

            if item not in first_seen:
                first_seen[item] = len(first_seen)

    frequent_items = {
        i: c
        for i, c in item_counts.items()
        if c >= min_support
    }

    order = sorted(
        frequent_items,
        key=lambda i: (-frequent_items[i], first_seen[i])
    )

    rank = {
        item: position
        for position, item in enumerate(order)
    }

    header_table = {
        item: []
        for item in order
    }

    root = new_node(None, None)

    for t in transactions:
        items = [
            i for i in t
            if i in frequent_items
        ]

        items.sort(key=lambda i: rank[i])

        _insert(items, root, header_table)

    return root, header_table


def _insert(items, node, header_table):
    """Insert a transaction path into the FP-tree."""
    if not items:
        return

    first, rest = items[0], items[1:]

    if first in node["children"]:
        child = node["children"][first]
    else:
        child = new_node(first, node)
        node["children"][first] = child
        header_table[first].append(child)

    child["count"] += 1

    _insert(rest, child, header_table)


def prefix_path(node):
    """Return the prefix path leading to a node."""
    path = []
    parent = node["parent"]

    while parent is not None and parent["item"] is not None:
        path.append(parent["item"])
        parent = parent["parent"]

    return list(reversed(path))


def support_of(item, header_table):
    """Return the total support of an item."""
    return sum(
        node["count"]
        for node in header_table[item]
    )


def conditional_pattern_base(item, header_table):
    """Build the conditional pattern base for an item."""
    base = []

    for node in header_table[item]:
        path = prefix_path(node)

        if path:
            base.append((path, node["count"]))

    return base


def mine(header_table, min_support, suffix, results):
    """Recursively mine frequent itemsets from the FP-tree."""
    items_by_support_ascending = sorted(
        header_table,
        key=lambda i: support_of(i, header_table)
    )

    for item in items_by_support_ascending:
        support = support_of(item, header_table)

        itemset = frozenset(suffix | {item})
        results[itemset] = support

        base = conditional_pattern_base(
            item,
            header_table
        )

        conditional_transactions = []

        for path, count in base:
            conditional_transactions.extend(
                [path] * count
            )

        if conditional_transactions:
            _, conditional_header_table = build_tree(
                conditional_transactions,
                min_support
            )

            if conditional_header_table:
                mine(
                    conditional_header_table,
                    min_support,
                    suffix | {item},
                    results
                )


def ascii_tree(node, prefix=""):
    """Build text lines representing the FP-tree."""
    lines = []

    if node["item"] is not None:
        lines.append(
            f"{prefix}{node['item']}:{node['count']}"
        )

        prefix += "    "

    for child in node["children"].values():
        lines.extend(
            ascii_tree(child, prefix)
        )

    return lines


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))

    transactions = load_transactions(
        os.path.join(here, "dataset.csv")
    )

    min_support = 2

    print(
        f"Transactions: {len(transactions)}, "
        f"min_support count = {min_support}\n"
    )

    root, header_table = build_tree(
        transactions,
        min_support
    )

    print("FP-tree (item:count, indented by depth):")

    for line in ascii_tree(root):
        print(" ", line)

    print(
        "\nAll frequent itemsets found by FP-Growth "
        "(dictionary-based implementation):"
    )

    results = {}

    mine(
        header_table,
        min_support,
        frozenset(),
        results
    )

    for iset, count in sorted(
        results.items(),
        key=lambda x: (len(x[0]), sorted(x[0]))
    ):
        print(f"  {set(iset)} : {count}")