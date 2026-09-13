"""
Renders the FP-tree this folder's fpgrowth.py actually builds as an
image (fptree.png) -- the "drawn FP-Tree" deliverable. Generated from
the real FPTree object rather than drawn free-hand, so it can't drift
out of sync with what the code (or the manual calculation in
ANSWER.md) says. Self-contained: only imports fpgrowth.py from this
same folder. Requires matplotlib.

Solid boxes = tree nodes (item:count). Solid lines = parent-child edges
(the ones walked while inserting a transaction). Dashed red lines =
the header table's node-links -- every occurrence of the same item,
chained in the order they were added to the tree. Those dashed chains
are exactly what conditional_pattern_base() walks along when mining.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from fpgrowth import load_transactions, FPTree

here = os.path.dirname(os.path.abspath(__file__))
transactions = load_transactions(os.path.join(here, "dataset.csv"))
min_support = 2

tree = FPTree(min_support).build(transactions)

# ---- layout: give every node an (x, y) position -------------------------
# Simple tidy-tree layout: leaves get consecutive x positions left to
# right; an internal node sits above the midpoint of its children.
# Depth becomes y (root at the top, y=0, children below at negative y).
positions = {}
_next_leaf_x = [0]


def layout(node, depth):
    children = list(node.children.values())
    if not children:
        x = _next_leaf_x[0]
        _next_leaf_x[0] += 1
    else:
        for child in children:
            layout(child, depth + 1)
        x = sum(positions[id(c)][0] for c in children) / len(children)
    positions[id(node)] = (x, -depth)


layout(tree.root, 0)

# ---- draw the tree --------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 5.5))


def draw_node(node):
    x, y = positions[id(node)]
    is_root = node.item is None
    label = "Root" if is_root else f"{node.item}:{node.count}"
    box = FancyBboxPatch(
        (x - 0.45, y - 0.22), 0.9, 0.44,
        boxstyle="round,pad=0.05", linewidth=1.5,
        edgecolor="#333333", facecolor="#4C72B0" if is_root else "#DCE6F1",
    )
    ax.add_patch(box)
    ax.text(x, y, label, ha="center", va="center", fontsize=10,
            color="white" if is_root else "black", weight="bold")
    for child in node.children.values():
        cx, cy = positions[id(child)]
        ax.plot([x, cx], [y - 0.22, cy + 0.22], color="#333333", linewidth=1.3, zorder=0)
        draw_node(child)


draw_node(tree.root)

# ---- header table + dashed node-link chains --------------------------------
items_in_order = list(tree.header_table.keys())
table_x = max(x for x, _ in positions.values()) + 1.8
for row, item in enumerate(items_in_order):
    ty = -row * 0.6
    ax.text(table_x, ty, item, ha="left", va="center", fontsize=10, weight="bold")
    prev_x, prev_y = table_x - 0.15, ty
    for node in tree.nodes_for(item):
        nx, ny = positions[id(node)]
        ax.plot([prev_x, nx], [prev_y, ny], color="#C44E52", linestyle="--", linewidth=1, zorder=0)
        prev_x, prev_y = nx, ny

ax.set_xlim(-1, table_x + 1.2)
ax.set_ylim(min(y for _, y in positions.values()) - 0.6, 0.6)
ax.axis("off")
ax.set_title(
    "FP-tree for dataset.csv (min_support = 2) -- OOP implementation\n"
    "solid = parent-child edge   |   dashed red = header-table node-link (same item)",
    fontsize=10,
)
fig.tight_layout()
fig.savefig(os.path.join(here, "fptree.png"), dpi=150)
print(f"wrote fptree.png in {here}")
