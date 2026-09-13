"""
FP-Growth algorithm -- OBJECT-ORIENTED implementation.

This is one of four different ways this assignment's FP-Growth solution is
implemented (once per answer folder): this one uses classes and methods;
the others use plain dictionaries, pandas-assisted counting, and an
iterative/stack-based miner instead of recursion. All four run against the
exact same dataset.csv -- the transaction table given in the assignment --
and must (and do) produce identical results. Only the CODING STYLE differs,
not the algorithm or the data.

Style used here: everything is wrapped in two classes.
  FPNode -- one node of the tree, as an object (not a dict).
  FPTree -- owns the root node + header table, and exposes "build" and
            "mine" as methods, the way you'd structure this inside a
            larger object-oriented codebase.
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
            # Strip whitespace and drop empty cells (a trailing comma,
            # stray spaces after a comma, etc.)
            row = [item.strip() for item in row if item.strip()]
            if row:
                transactions.append(row)
    return transactions


class FPNode:
    """One node in the FP-tree.

    Knows its own item/count, its parent (so we can walk back up to
    build a conditional pattern base), its children (so we can walk
    down while inserting transactions), and a `link` to the next node
    in the WHOLE TREE that carries the same item -- that's what lets
    the header table find every occurrence of an item without
    searching the entire tree from the root each time.
    """

    # __slots__ tells Python this class will ONLY ever have exactly
    # these five attributes -- no others can be added later. This is a
    # small memory/speed optimisation (nodes don't need the flexible
    # per-instance dict a normal class gets) and it also acts as a
    # safety net: a typo like `node.parnet = x` raises an error
    # immediately instead of silently creating a new, wrong attribute.
    __slots__ = ("item", "count", "parent", "children", "link")

    def __init__(self, item, parent):
        self.item = item          # the item name this node represents (None only for the invisible root)
        self.count = 0            # how many transactions pass through this exact node; starts at 0 and gets incremented on insert
        self.parent = parent      # the node one level up (None for the root) -- used to walk back up for a conditional pattern base
        self.children = {}        # item -> FPNode, this node's direct children
        self.link = None          # next FPNode elsewhere in the tree carrying the SAME item (the header table's linked list)

    def increment(self, amount=1):
        """Bump this node's count -- called once every time a
        transaction's path passes through this exact node."""
        self.count += amount

    def get_or_add_child(self, item):
        """Return the existing child for `item` if this branch already
        exists (so it can be reused/incremented), creating a brand new
        child node first if this is the first transaction to branch
        this way. This reuse is exactly what compresses the tree:
        transactions sharing a prefix share the same nodes instead of
        each getting their own copy."""
        if item not in self.children:
            self.children[item] = FPNode(item, self)
        return self.children[item]

    def prefix_path(self):
        """Items from just above this node up to (but not including)
        the root, ordered closest-to-root first. This is exactly what
        a conditional pattern base is built out of.

        Example: if this node is the "Milk" node reached via
        Root -> Bread -> Butter -> Milk, this returns ["Bread", "Butter"].
        """
        path = []
        node = self.parent
        # Walk upward one parent at a time. `node.item is not None`
        # stops us before we'd add the invisible root itself (whose
        # item is always None) to the path.
        while node is not None and node.item is not None:
            path.append(node.item)
            node = node.parent
        # We built this list from the node's own parent UPWARD (closest
        # node first), so it's currently in root<-leaf order; reverse
        # it so it reads root->leaf, matching how transactions were
        # inserted in the first place.
        return list(reversed(path))


class FPTree:
    """Owns one FP-tree: knows how to build itself from transactions,
    then mine itself for every frequent itemset."""

    def __init__(self, min_support):
        # The threshold an itemset's support count must meet to count
        # as "frequent" -- stored on the instance because both build()
        # and mine() (and every conditional sub-tree built during
        # mining) need to reuse the exact same threshold.
        self.min_support = min_support
        # The invisible root of the tree. Its own item/count are never
        # used for anything -- it exists purely as a common starting
        # point every transaction's path is inserted from.
        self.root = FPNode(None, None)
        # item -> the FIRST FPNode anywhere in the tree carrying that
        # item. From that first node, you can reach every other
        # occurrence of the same item by following `.link` repeatedly
        # (see nodes_for() below) -- a manually-built linked list.
        self.header_table = {}

    # ---- building ---------------------------------------------------

    def build(self, transactions):
        """PASS 1 (one scan): count every item, keep only the frequent
        ones, and fix a global item order (most frequent first, ties
        broken by which item appeared FIRST in the transaction data --
        see `first_seen` below). PASS 2 (one scan): insert each
        transaction using that order. Returns self, so this reads as
        `FPTree(2).build(transactions)` -- build the tree and
        immediately have a reference to it, all in one expression.
        """
        # --- PASS 1: count every item across every transaction ---
        item_counts = {}
        # Also record, for every item, the position (0, 1, 2, ...) at
        # which it was FIRST seen while scanning -- this is what breaks
        # ties in the ordering step below. Using a plain dict here (not
        # a set) works because Python dicts preserve insertion order,
        # so `len(first_seen)` at the moment an item is first added is
        # exactly "how many distinct items had already appeared before
        # this one".
        first_seen = {}
        for t in transactions:
            for item in t:
                item_counts[item] = item_counts.get(item, 0) + 1
                if item not in first_seen:
                    first_seen[item] = len(first_seen)

        # Keep only items that meet min_support -- anything rarer than
        # this can never be part of a frequent itemset (any itemset
        # containing a rare item is at least as rare as that item
        # itself), so we drop it before it ever reaches the tree.
        frequent_items = {i: c for i, c in item_counts.items() if c >= self.min_support}

        # Decide the GLOBAL item order every transaction will be
        # sorted into before insertion: most frequent first. Ties
        # (equal counts) are broken by first_seen -- whichever item
        # showed up earliest in the transaction data wins -- rather
        # than alphabetically, so the tree this code builds matches
        # the order the assignment's own dataset already lists items
        # in (T1: "Bread, Milk, Butter") instead of an arbitrary A-Z
        # rule. This order is the whole reason FP-Growth only needs 2
        # scans: transactions that share their most-frequent items end
        # up sharing the same branch of the tree.
        order = sorted(frequent_items, key=lambda i: (-frequent_items[i], first_seen[i]))
        # A quick lookup from item -> its position in that order, so
        # sorting each transaction's items is fast (no re-scanning
        # `order` for every item).
        rank = {item: position for position, item in enumerate(order)}
        # Every frequent item starts with no nodes yet -- entries get
        # filled in as _insert()/_link_into_header_table() create the
        # first node for each item.
        self.header_table = {item: None for item in order}

        # --- PASS 2: insert every transaction into the tree ---
        for t in transactions:
            # Keep only the items that are actually frequent (rare
            # items are dropped -- they can never be part of a
            # frequent itemset anyway), then sort what's left into the
            # global order decided above.
            items = [i for i in t if i in frequent_items]
            items.sort(key=lambda i: rank[i])
            self._insert(items, self.root)

        return self

    def _insert(self, items, node):
        """Recursively walk/extend one root-to-leaf path for one
        (already filtered + sorted) transaction, reusing a branch if
        one already matches instead of creating a duplicate.

        `items` is whatever's left of this transaction still to be
        inserted; `node` is where we currently are in the tree (starts
        as the root, moves one level down per recursive call).
        """
        if not items:
            # Nothing left to insert -- we've placed every item in
            # this transaction, so this recursive chain is done.
            return

        # Take the next item to insert, and keep the rest for the
        # recursive call further down.
        first, rest = items[0], items[1:]

        # Was this branch already there before we touched it? We need
        # to know this BEFORE calling get_or_add_child(), because that
        # method creates the node if it's missing -- and we only want
        # to register a brand new node in the header table once, the
        # moment it's created.
        existed_already = first in node.children
        child = node.get_or_add_child(first)
        if not existed_already:
            self._link_into_header_table(first, child)

        # Either way (new branch or reused branch), one more
        # transaction just passed through this node.
        child.increment()

        # Recurse one level deeper with whatever's left of this
        # transaction.
        self._insert(rest, child)

    def _link_into_header_table(self, item, node):
        """Splice a freshly-created node onto the END of that item's
        linked list in the header table, so nodes_for() later visits
        every occurrence of `item` in the order they were created."""
        if self.header_table[item] is None:
            # This is the very first node anywhere in the tree for
            # this item -- it becomes the head of the linked list.
            self.header_table[item] = node
            return
        # Otherwise walk the existing chain to its end (the last node
        # whose `.link` is still None) and attach the new node there.
        last = self.header_table[item]
        while last.link is not None:
            last = last.link
        last.link = node

    # ---- reading the tree back out -----------------------------------

    def nodes_for(self, item):
        """Every FPNode carrying this item, via the header table's
        linked list -- a generator, so callers can loop over it
        (`for node in tree.nodes_for("Milk")`) without us building a
        full list up front."""
        node = self.header_table.get(item)
        while node is not None:
            yield node
            node = node.link

    def support_of(self, item):
        """Total occurrences of `item` across the WHOLE tree -- just
        add up the count on every node carrying it, found via
        nodes_for()."""
        return sum(node.count for node in self.nodes_for(item))

    def conditional_pattern_base(self, item):
        """Every prefix path that leads to an occurrence of `item`,
        each weighted by how many transactions took that exact path.

        Returns a list of (path, count) pairs, e.g.
            [(["Bread", "Butter"], 1), (["Bread"], 1), (["Butter"], 1)]
        This is the data structure the whole "mining" step is built on:
        for every item, look at everything that came before it on every
        path that reaches it.
        """
        base = []
        for node in self.nodes_for(item):
            path = node.prefix_path()
            # A node with an empty prefix path sits directly under the
            # root (nothing came before it on that path) -- it
            # contributes nothing to combine `item` with, so we skip it
            # rather than recording an empty, useless entry.
            if path:
                base.append((path, node.count))
        return base

    def ascii(self, node=None, prefix=""):
        """Recursively build a list of text lines showing the tree
        structure, indented by depth -- purely for printing/comparing
        against a hand-drawn tree, not used by the algorithm itself."""
        if node is None:
            node = self.root
        lines = []
        if node.item is not None:  # skip the invisible root itself, only print real items
            lines.append(f"{prefix}{node.item}:{node.count}")
            prefix += "    "  # each level of depth indents 4 more spaces
        for child in node.children.values():
            lines.extend(self.ascii(child, prefix))
        return lines

    # ---- mining -------------------------------------------------------

    def mine(self, suffix=frozenset(), results=None):
        """Recursively find every frequent itemset ending in `suffix`.
        Processes the LEAST frequent item in this (sub-)tree first,
        builds a small conditional FP-tree out of that item's
        conditional pattern base, and recurses into it -- exactly the
        FP-Growth algorithm, just expressed as tree/node method calls
        instead of free functions.

        `suffix` is the set of items already "fixed" by the recursion
        so far (empty on the very first call, at the top level of the
        whole tree). `results` accumulates {frozenset(itemset): support}
        across every recursive call -- it's created fresh only on the
        outermost call (when None is passed in) and then threaded
        through every recursive call after that, so everything ends up
        in the same dict rather than each call returning its own
        partial dict that then has to be merged.
        """
        if results is None:
            results = {}

        # Process items least-frequent-first. This ordering is a
        # standard part of FP-Growth: it means every conditional
        # pattern base built below is as small as possible, since the
        # rarer an item, the fewer paths lead to it.
        items_by_support_ascending = sorted(self.header_table, key=self.support_of)

        for item in items_by_support_ascending:
            support = self.support_of(item)

            # `suffix` combined with this single item is ALWAYS a
            # frequent itemset in its own right (we already know
            # `item` meets min_support, because it's in this tree's
            # header table at all) -- record it immediately, before
            # even looking at what it might combine with further.
            itemset = frozenset(suffix | {item})
            results[itemset] = support

            # Gather every prefix path leading to this item, each
            # weighted by how many transactions took it.
            base = self.conditional_pattern_base(item)

            # Turn that weighted list of paths back into a plain list
            # of "pretend transactions" -- e.g. a path ["Bread"] with
            # weight 2 becomes two separate ["Bread"] entries -- so we
            # can feed it straight into another FPTree.build() call
            # exactly like it was raw input data.
            conditional_transactions = []
            for path, count in base:
                conditional_transactions.extend([path] * count)

            if conditional_transactions:
                # Build a brand new, smaller tree from JUST the paths
                # that led to `item` -- this "conditional FP-tree"
                # represents "everything that tends to co-occur with
                # item". Its own header table might have zero, one, or
                # several items in it, depending on what's still
                # frequent once we're restricted to these paths.
                conditional_tree = FPTree(self.min_support).build(conditional_transactions)
                if conditional_tree.header_table:
                    # Recurse: every frequent itemset found INSIDE this
                    # conditional tree, combined with `item` (and
                    # whatever suffix got us here), is itself a
                    # frequent itemset of the original data. This is
                    # where results{} keeps growing with 2-itemsets,
                    # 3-itemsets, and so on, without ever generating a
                    # candidate the way Apriori does.
                    conditional_tree.mine(suffix | {item}, results)

        return results


# This block only runs when you execute `python fpgrowth.py` directly,
# not when this file is imported elsewhere (e.g. by draw_tree.py, which
# imports FPTree/load_transactions but doesn't want this demo output).
if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    transactions = load_transactions(os.path.join(here, "dataset.csv"))
    min_support = 2  # the assignment specifies a support COUNT of 2, not a percentage

    print(f"Transactions: {len(transactions)}, min_support count = {min_support}\n")

    # Build the tree (both database scans happen inside .build()).
    tree = FPTree(min_support).build(transactions)
    print("FP-tree (item:count, indented by depth):")
    for line in tree.ascii():
        print(" ", line)

    # Mine it (no more database scans from here on -- everything below
    # comes from walking the tree already built above).
    print("\nAll frequent itemsets found by FP-Growth (OOP implementation):")
    results = tree.mine()
    # Sort by itemset size first, then alphabetically within a size, so
    # the output lines up with the table printed in ANSWER.md.
    for iset, cnt in sorted(results.items(), key=lambda x: (len(x[0]), sorted(x[0]))):
        print(f"  {set(iset)} : {cnt}")
