"""
Renders the FP-tree this folder's fpgrowth.py actually builds as an
image (fptree.png) -- the "drawn FP-Tree" deliverable. Generated from
the real tree rather than drawn free-hand, so it can't drift out of
sync with what the code (or the manual calculation in ANSWER.md) says.
Self-contained: only imports fpgrowth.py from this same folder.
Requires matplotlib and pandas.

Visual style for THIS folder: a horizontal, left-to-right layout (root
on the left, leaves on the right -- like a file-explorer tree or an org
chart) with the header table rendered as an actual embedded pandas-style
data table (borders, header row, alternating row shading) instead of
plain text labels + dashed lines. Fits this folder's "pandas for the
bookkeeping" theme: the header table IS tabular data, so it's drawn as
one. The other three answer folders use their own distinct visual
styles (clean vertical boxes, a hand-drawn sketch, a dark stack-themed
diagram) -- see each folder's own draw_tree.py.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from fpgrowth import load_transactions, build_tree, _nodes_for

here = os.path.dirname(os.path.abspath(__file__))
transactions = load_transactions(os.path.join(here, "dataset.csv"))
min_support = 2

root, header_table, freq_table = build_tree(transactions, min_support)

# ---- layout: HORIZONTAL this time -- depth becomes x, siblings stack
# vertically (y). Root sits at x=0 on the left; deeper nodes move right.
positions = {}
_next_leaf_y = [0]


def layout(node, depth):
    children = list(node.children.values())
    if not children:
        y = -_next_leaf_y[0]
        _next_leaf_y[0] += 1
    else:
        for child in children:
            layout(child, depth + 1)
        y = sum(positions[id(c)][1] for c in children) / len(children)
    positions[id(node)] = (depth * 2.2, y)   # x = depth (spaced out), y = vertical slot


layout(root, 0)

# ---- draw the tree, horizontal layout --------------------------------------
fig, ax = plt.subplots(figsize=(10.5, 5))


def draw_node(node):
    x, y = positions[id(node)]
    is_root = node.item is None
    label = "Root" if is_root else f"{node.item}:{node.count}"
    box = FancyBboxPatch(
        (x - 0.55, y - 0.28), 1.1, 0.56,
        boxstyle="round,pad=0.06", linewidth=1.4,
        edgecolor="#5b4a8a", facecolor="#8172B2" if is_root else "#EDE9F5",
    )
    ax.add_patch(box)
    ax.text(x, y, label, ha="center", va="center", fontsize=10,
            color="white" if is_root else "#3a2f5c", weight="bold" if is_root else "normal")
    for child in node.children.values():
        cx, cy = positions[id(child)]
        # Horizontal edges: leave the right side of the parent box,
        # enter the left side of the child box.
        ax.plot([x + 0.55, cx - 0.55], [y, cy], color="#5b4a8a", linewidth=1.3, zorder=0)
        draw_node(child)


draw_node(root)

# ---- header table, drawn as a real embedded data table --------------------
# Build the (item, support) rows straight from the tree -- same numbers
# item_frequency_table() computed, read back off the actual nodes so
# the picture can never drift from the code that built it.
items_in_order = list(header_table.keys())
table_rows = [[item, str(sum(n.count for n in _nodes_for(item, header_table)))]
              for item in items_in_order]

table_x0 = max(x for x, _ in positions.values()) + 1.6
table_width = 2.6
row_height = 0.5
table_top = 0.9

# Header row.
ax.add_patch(plt.Rectangle((table_x0, table_top), table_width, row_height,
                            facecolor="#8172B2", edgecolor="#5b4a8a", linewidth=1))
ax.text(table_x0 + 0.15, table_top + row_height / 2, "item", va="center", fontsize=9, color="white", weight="bold")
ax.text(table_x0 + table_width - 0.15, table_top + row_height / 2, "support",
        va="center", ha="right", fontsize=9, color="white", weight="bold")

# Data rows, alternating shading -- the classic "pandas DataFrame
# printed as a table" look.
for i, (item, support) in enumerate(table_rows):
    ry = table_top - (i + 1) * row_height
    shade = "#F3F0FA" if i % 2 == 0 else "#FFFFFF"
    ax.add_patch(plt.Rectangle((table_x0, ry), table_width, row_height,
                                facecolor=shade, edgecolor="#c9c0e3", linewidth=0.8))
    ax.text(table_x0 + 0.15, ry + row_height / 2, item, va="center", fontsize=9.5)
    ax.text(table_x0 + table_width - 0.15, ry + row_height / 2, support, va="center", ha="right", fontsize=9.5)

# Dashed connector lines from each table row to every node carrying
# that item -- same information as the other answers' node-link
# chains, drawn from the table row instead of from a text label.
for i, item in enumerate(items_in_order):
    ry = table_top - (i + 0.5) * row_height
    for node in _nodes_for(item, header_table):
        nx, ny = positions[id(node)]
        ax.plot([table_x0, nx + 0.55], [ry, ny], color="#C44E52", linestyle="--", linewidth=1, zorder=0, alpha=0.7)

ax.set_xlim(-1.2, table_x0 + table_width + 0.6)
ax.set_ylim(min(y for _, y in positions.values()) - 0.7, table_top + row_height + 0.4)
ax.axis("off")
ax.set_title(
    "FP-tree for dataset.csv (min_support = 2) -- pandas-assisted implementation\n"
    "horizontal layout, header table rendered as a data table",
    fontsize=11,
)
fig.tight_layout()
fig.savefig(os.path.join(here, "fptree.png"), dpi=150)
print(f"wrote fptree.png in {here}")
