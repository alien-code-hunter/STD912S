"""
Renders the FP-tree this folder's fpgrowth.py actually builds as an
image (fptree.png) -- the "drawn FP-Tree" deliverable. Generated from
the real tree dict rather than drawn free-hand, so it can't drift out
of sync with what the code (or the manual calculation in ANSWER.md)
says. Self-contained: only imports fpgrowth.py from this same folder.
Requires matplotlib.

Visual style for THIS folder: a hand-drawn/sketch look (matplotlib's
built-in `xkcd()` mode -- wobbly lines, a marker-pen font) rather than
a clean textbook diagram. Matches this folder's "no classes, plain
dicts" informal style -- this is meant to look like something you'd
actually sketch on a whiteboard while working the algorithm out by
hand, not a polished rendering. The other three answer folders use
their own distinct visual styles (clean boxes, a horizontal layout with
an embedded table, a dark stack-themed diagram) -- see each folder's
own draw_tree.py.

Solid wobbly lines = parent-child edges. Dashed red lines = the header
table's node-links (every occurrence of the same item, chained in the
order they were added to the tree) -- what conditional_pattern_base()
walks along when mining.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

from fpgrowth import load_transactions, build_tree

here = os.path.dirname(os.path.abspath(__file__))
transactions = load_transactions(os.path.join(here, "dataset.csv"))
min_support = 2

root, header_table = build_tree(transactions, min_support)

# ---- layout: give every node dict an (x, y) position --------------------
# Same simple tidy-tree layout as the other answers: leaves get
# consecutive x positions, an internal node sits above the midpoint of
# its children, depth becomes y (root at the top).
positions = {}
_next_leaf_x = [0]


def layout(node, depth):
    children = list(node["children"].values())
    if not children:
        x = _next_leaf_x[0]
        _next_leaf_x[0] += 1
    else:
        for child in children:
            layout(child, depth + 1)
        x = sum(positions[id(c)][0] for c in children) / len(children)
    positions[id(node)] = (x, -depth)


layout(root, 0)

# ---- draw the tree, xkcd/hand-drawn style ---------------------------------
# plt.xkcd() is a context manager that temporarily switches matplotlib
# into a "hand-sketched" rendering mode: it perturbs line paths with a
# small random wobble and switches to a comic-style font. Everything
# drawn inside this `with` block picks up that look; nothing outside it
# does.
with plt.xkcd(scale=0.6, length=200, randomness=1):
    fig, ax = plt.subplots(figsize=(9, 5.5))

    def draw_node(node):
        x, y = positions[id(node)]
        is_root = node["item"] is None
        label = "Root" if is_root else f"{node['item']}:{node['count']}"
        # Note: white text on a dark fill renders as an illegible blob
        # under xkcd's path-wobble filter (a known quirk of sketch-mode
        # text rendering), so the root gets a heavier OUTLINE instead
        # of a dark fill to stand out -- same light fill and black text
        # as every other node, just a thicker border.
        box = FancyBboxPatch(
            (x - 0.45, y - 0.22), 0.9, 0.44,
            boxstyle="round,pad=0.05", linewidth=3.2 if is_root else 2,
            edgecolor="#2d6a2d" if is_root else "#2d2d2d", facecolor="#EAF6EA",
        )
        ax.add_patch(box)
        ax.text(x, y, label, ha="center", va="center", fontsize=11, color="black")
        for child in node["children"].values():
            cx, cy = positions[id(child)]
            ax.plot([x, cx], [y - 0.22, cy + 0.22], color="#2d2d2d", linewidth=1.6, zorder=0)
            draw_node(child)

    draw_node(root)

    # ---- header table + dashed node-link chains ----------------------------
    items_in_order = list(header_table.keys())
    table_x = max(x for x, _ in positions.values()) + 1.9
    ax.text(table_x - 0.2, 0.9, "header\ntable", ha="left", va="center", fontsize=10)
    for row, item in enumerate(items_in_order):
        ty = -row * 0.65
        ax.text(table_x, ty, item, ha="left", va="center", fontsize=11)
        prev_x, prev_y = table_x - 0.15, ty
        for node in header_table[item]:            # a plain list, not a .link chain
            nx, ny = positions[id(node)]
            ax.plot([prev_x, nx], [prev_y, ny], color="#C44E52", linestyle="--", linewidth=1.4, zorder=0)
            prev_x, prev_y = nx, ny

    ax.set_xlim(-1, table_x + 1.4)
    ax.set_ylim(min(y for _, y in positions.values()) - 0.7, 1.3)
    ax.axis("off")
    ax.set_title(
        "FP-tree for dataset.csv (min_support = 2)\ndictionary-based implementation -- sketched by hand",
        fontsize=12,
    )
    fig.tight_layout()
    fig.savefig(os.path.join(here, "fptree.png"), dpi=220)
    plt.close(fig)

print(f"wrote fptree.png in {here}")
