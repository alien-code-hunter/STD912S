"""
Renders the FP-tree this folder's fpgrowth.py actually builds as an
image (fptree.png) -- the "drawn FP-Tree" deliverable. Generated from
the real tree rather than drawn free-hand, so it can't drift out of
sync with what the code (or the manual calculation in ANSWER.md) says.
Self-contained: only imports fpgrowth.py from this same folder.
Requires matplotlib.

Visual style for THIS folder: a dark, "engineering schematic" theme
(dark background, monospace labels, neon accent colours) with the
header table drawn as a literal vertical STACK of boxes on the side --
each item's occurrences shown as a little stack of frames connected
top-to-bottom, deliberately echoing this folder's `work_stack` in
fpgrowth.py (mine_iterative() pushes/pops conditional sub-problems onto
an explicit stack instead of recursing). The other three answer
folders use their own distinct visual styles (clean vertical boxes, a
hand-drawn sketch, a horizontal layout with an embedded table) -- see
each folder's own draw_tree.py.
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

root, header_table = build_tree(transactions, min_support)

# ---- layout: same tidy vertical tree layout as the OOP answer -------------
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


layout(root, 0)

# ---- dark theme figure -----------------------------------------------------
BG = "#0f1117"
NODE_FILL = "#1c2130"
NODE_EDGE = "#7fd4ff"
ROOT_FILL = "#ff8c42"
TEXT_COLOR = "#e8f4ff"
LINK_COLOR = "#ff5d73"

fig, ax = plt.subplots(figsize=(9.5, 6))
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)


def draw_node(node):
    x, y = positions[id(node)]
    is_root = node.item is None
    label = "ROOT" if is_root else f"{node.item}:{node.count}"
    box = FancyBboxPatch(
        (x - 0.45, y - 0.22), 0.9, 0.44,
        boxstyle="round,pad=0.05", linewidth=1.8,
        edgecolor=ROOT_FILL if is_root else NODE_EDGE,
        facecolor=ROOT_FILL if is_root else NODE_FILL,
    )
    ax.add_patch(box)
    ax.text(x, y, label, ha="center", va="center", fontsize=10,
            family="monospace", weight="bold",
            color="#0f1117" if is_root else TEXT_COLOR)
    for child in node.children.values():
        cx, cy = positions[id(child)]
        ax.plot([x, cx], [y - 0.22, cy + 0.22], color="#4a5570", linewidth=1.4, zorder=0)
        draw_node(child)


draw_node(root)

# ---- header table drawn as a literal vertical STACK per item --------------
# Each item gets its own little column of stacked frames (like a call
# stack / work-stack diagram) instead of a flat text list -- occurrence
# count = stack height, tying the picture directly to mine_iterative()'s
# explicit work_stack in this folder's fpgrowth.py.
items_in_order = list(header_table.keys())
stack_x0 = max(x for x, _ in positions.values()) + 1.9
stack_gap = 1.5
frame_h = 0.34
frame_w = 1.05

for col, item in enumerate(items_in_order):
    cx = stack_x0 + col * stack_gap
    nodes = list(_nodes_for(item, header_table))
    ax.text(cx, 1.0, item, ha="center", va="bottom", fontsize=10,
            family="monospace", color=TEXT_COLOR, weight="bold")
    # Draw the stack bottom-up: index 0 (the FIRST node linked into the
    # header table) sits at the bottom of the stack, matching the order
    # mine_iterative()/the header table's linked list actually visits.
    for i, node in enumerate(nodes):
        fy = 0.5 - i * (frame_h + 0.08)
        frame = FancyBboxPatch(
            (cx - frame_w / 2, fy - frame_h / 2), frame_w, frame_h,
            boxstyle="round,pad=0.02", linewidth=1.2,
            edgecolor=LINK_COLOR, facecolor="#241726",
        )
        ax.add_patch(frame)
        ax.text(cx, fy, f"{node.count}", ha="center", va="center", fontsize=8.5,
                family="monospace", color="#ffd6dd")
        # Dashed connector from this stack frame to the actual tree
        # node it represents.
        nx, ny = positions[id(node)]
        ax.plot([cx - frame_w / 2, nx + 0.45], [fy, ny], color=LINK_COLOR,
                linestyle="--", linewidth=0.9, alpha=0.6, zorder=0)

ax.set_xlim(-1, stack_x0 + len(items_in_order) * stack_gap)
ax.set_ylim(min(y for _, y in positions.values()) - 0.6, 1.4)
ax.axis("off")
ax.set_title(
    "FP-tree for dataset.csv (min_support = 2) -- iterative/stack-based implementation\n"
    "header table drawn as a stack of frames, echoing mine_iterative()'s work_stack",
    fontsize=10.5, color=TEXT_COLOR,
)
fig.tight_layout()
fig.savefig(os.path.join(here, "fptree.png"), dpi=150, facecolor=BG)
print(f"wrote fptree.png in {here}")
