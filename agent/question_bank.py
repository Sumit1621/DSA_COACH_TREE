"""
Built-in questions, used when the LLM cannot produce one that checks out.

Every reference solution is run against its test cases in
tests/test_question_bank.py.
"""
import random


def _q(topics, difficulty, title, function_name, params, statement, rubric, cases,
       solution, return_type="value"):
    return {
        "topics": topics, "difficulty": difficulty, "title": title,
        "function_name": function_name,
        "param_names": [name for name, _ in params],
        "param_types": [kind for _, kind in params],
        "return_type": return_type, "statement": statement, "rubric": rubric,
        "test_cases": [{"input": i, "expected": e} for i, e in cases],
        "reference_solution": solution,
    }


BT, BST, TRAVERSAL = "Binary Tree", "Binary Search Tree", "Tree Traversal"
RECURSION, AVL, HEAP = "Tree Recursion", "AVL Tree", "Heap"
ROOT = ("root", "tree")

QUESTIONS = [
    _q([BT, RECURSION], "easy", "Maximum Depth", "max_depth", [ROOT],
       "Return the maximum depth of a binary tree: the number of nodes on the longest path from the root to a leaf. An empty tree has depth 0.",
       ["Handles an empty tree", "Combines the depths of both subtrees", "Runs in O(n) time"],
       [([[]], 0), ([[1]], 1), ([[3, 9, 20, None, None, 15, 7]], 3), ([[1, 2, None, 3]], 3)],
       "def max_depth(root):\n    return 0 if not root else 1 + max(max_depth(root.left), max_depth(root.right))"),
    _q([BT, RECURSION], "easy", "Invert a Binary Tree", "invert_tree", [ROOT],
       "Mirror a binary tree by swapping the left and right child of every node. Return the root.",
       ["Handles an empty tree", "Swaps children at every node", "Returns the root"],
       [([[]], []), ([[1]], [1]), ([[4, 2, 7, 1, 3, 6, 9]], [4, 7, 2, 9, 6, 3, 1]), ([[1, 2]], [1, None, 2])],
       "def invert_tree(root):\n    if root:\n        root.left, root.right = invert_tree(root.right), invert_tree(root.left)\n    return root",
       "tree"),
    _q([BT, RECURSION], "medium", "Diameter of a Binary Tree", "diameter", [ROOT],
       "Return the number of edges on the longest path between any two nodes. The path does not have to pass through the root. Return 0 for an empty tree.",
       ["Tracks the best path through every node", "Counts edges, not nodes", "Runs in O(n) time"],
       [([[]], 0), ([[1]], 0), ([[1, 2, 3, 4, 5]], 3), ([[1, 2, None, 3, 4, 5, None, None, 6]], 4)],
       "def diameter(root):\n    best = 0\n    def depth(n):\n        nonlocal best\n        if not n: return 0\n        l, r = depth(n.left), depth(n.right)\n        best = max(best, l + r)\n        return 1 + max(l, r)\n    depth(root)\n    return best"),
    _q([BT, RECURSION], "hard", "Maximum Path Sum", "max_path_sum", [ROOT],
       "Return the largest sum of node values along any path. A path connects nodes parent-to-child, uses each node at most once, contains at least one node, and does not have to pass through the root. The tree is not empty.",
       ["Handles all-negative trees", "Ignores branches with a negative sum", "Separates the best path from the value returned to the parent"],
       [([[1]], 1), ([[-3]], -3), ([[1, 2, 3]], 6), ([[-10, 9, 20, None, None, 15, 7]], 42), ([[-2, -1]], -1)],
       "def max_path_sum(root):\n    best = float('-inf')\n    def gain(n):\n        nonlocal best\n        if not n: return 0\n        l, r = max(gain(n.left), 0), max(gain(n.right), 0)\n        best = max(best, n.val + l + r)\n        return n.val + max(l, r)\n    gain(root)\n    return best"),
    _q([TRAVERSAL], "easy", "Inorder Traversal", "inorder", [ROOT],
       "Return a list of the node values of a binary tree in inorder (left, node, right).",
       ["Handles an empty tree", "Visits left, node, right in that order", "Runs in O(n) time"],
       [([[]], []), ([[1]], [1]), ([[4, 2, 6, 1, 3, 5, 7]], [1, 2, 3, 4, 5, 6, 7]), ([[1, None, 2, 3]], [1, 3, 2])],
       "def inorder(root):\n    return inorder(root.left) + [root.val] + inorder(root.right) if root else []"),
    _q([TRAVERSAL], "medium", "Level Order Traversal", "level_order", [ROOT],
       "Return the node values level by level, from left to right, as a list of lists with one list per level.",
       ["Handles an empty tree", "Separates the levels correctly", "Uses a queue or tracks depth"],
       [([[]], []), ([[1]], [[1]]), ([[3, 9, 20, None, None, 15, 7]], [[3], [9, 20], [15, 7]]), ([[1, 2, None, 3]], [[1], [2], [3]])],
       "def level_order(root):\n    out, level = [], [root] if root else []\n    while level:\n        out.append([n.val for n in level])\n        level = [c for n in level for c in (n.left, n.right) if c]\n    return out"),
    _q([TRAVERSAL, RECURSION], "hard", "Build a Tree from Traversals", "build", [("preorder", "value"), ("inorder", "value")],
       "Given the preorder and inorder traversals of a binary tree with unique values, rebuild the tree and return its root.",
       ["Uses the first preorder value as the root", "Splits inorder into left and right subtrees", "Handles empty input"],
       [([[], []], []), ([[1], [1]], [1]), ([[3, 9, 20, 15, 7], [9, 3, 15, 20, 7]], [3, 9, 20, None, None, 15, 7]), ([[1, 2], [2, 1]], [1, 2])],
       "def build(preorder, inorder):\n    if not preorder: return None\n    i = inorder.index(preorder[0])\n    return TreeNode(preorder[0], build(preorder[1:i+1], inorder[:i]), build(preorder[i+1:], inorder[i+1:]))",
       "tree"),
    _q([BST], "easy", "Search in a BST", "contains", [ROOT, ("target", "value")],
       "Return True if target is in the binary search tree, otherwise False.",
       ["Uses the BST ordering", "Handles an empty tree", "Runs in O(h) time"],
       [([[], 5], False), ([[4, 2, 7, 1, 3], 3], True), ([[4, 2, 7, 1, 3], 5], False), ([[1], 1], True)],
       "def contains(root, target):\n    while root and root.val != target:\n        root = root.left if target < root.val else root.right\n    return root is not None"),
    _q([BST], "medium", "Validate a BST", "is_valid_bst", [ROOT],
       "Return True if the binary tree is a valid binary search tree: every value in a node's left subtree is smaller than the node, and every value in its right subtree is larger. An empty tree is valid.",
       ["Checks whole subtrees, not only direct children", "Rejects duplicates", "Handles an empty tree"],
       [([[]], True), ([[2, 1, 3]], True), ([[5, 1, 4, None, None, 3, 6]], False), ([[5, 4, 6, None, None, 3, 7]], False), ([[2, 2]], False)],
       "def is_valid_bst(root, lo=float('-inf'), hi=float('inf')):\n    return not root or (lo < root.val < hi and is_valid_bst(root.left, lo, root.val) and is_valid_bst(root.right, root.val, hi))"),
    _q([BST], "hard", "Largest BST Subtree", "largest_bst", [ROOT],
       "Return the number of nodes in the largest subtree that is a valid binary search tree. A subtree includes a node and all of its descendants. Return 0 for an empty tree.",
       ["Works bottom-up", "Returns size, minimum and maximum together", "Runs in O(n) time"],
       [([[]], 0), ([[1]], 1), ([[10, 5, 15, 1, 8, None, 7]], 3), ([[2, 1, 3]], 3)],
       "def largest_bst(root):\n    best = 0\n    def go(n):\n        nonlocal best\n        if not n: return 0, float('inf'), float('-inf')\n        a, b = go(n.left), go(n.right)\n        if a is None or b is None or not a[2] < n.val < b[1]: return None\n        size = a[0] + b[0] + 1\n        best = max(best, size)\n        return size, min(a[1], n.val), max(b[2], n.val)\n    go(root)\n    return best"),
    _q([AVL], "easy", "Balance Factor", "balance_factor", [ROOT],
       "Return the balance factor of the root: height of the left subtree minus height of the right subtree. The height of an empty tree is 0 and of a single node is 1. Return 0 for an empty tree.",
       ["Computes subtree heights", "Uses left minus right", "Handles an empty tree"],
       [([[]], 0), ([[1]], 0), ([[3, 2, None, 1]], 2), ([[1, None, 2]], -1)],
       "def balance_factor(root):\n    h = lambda n: 1 + max(h(n.left), h(n.right)) if n else 0\n    return h(root.left) - h(root.right) if root else 0"),
    _q([AVL, BT], "medium", "Check Height Balance", "is_balanced", [ROOT],
       "Return True if, for every node, the heights of its two subtrees differ by at most 1. An empty tree is balanced.",
       ["Checks every node, not only the root", "Avoids recomputing heights", "Handles an empty tree"],
       [([[]], True), ([[3, 9, 20, None, None, 15, 7]], True), ([[1, 2, 2, 3, None, None, 3, 4, None, None, 4]], False), ([[1, 2, None, 3]], False)],
       "def is_balanced(root):\n    def h(n):\n        if not n: return 0\n        a, b = h(n.left), h(n.right)\n        return -1 if a < 0 or b < 0 or abs(a - b) > 1 else 1 + max(a, b)\n    return h(root) >= 0"),
    _q([AVL], "hard", "AVL Insertion", "avl_insert", [ROOT, ("key", "value")],
       "Insert key into an AVL tree and rebalance it with rotations. The key is not already in the tree. Return the root of the resulting tree.",
       ["Inserts in BST order", "Handles all four rotation cases", "Returns the new root"],
       [([[], 1], [1]), ([[3, 2], 1], [2, 1, 3]), ([[1, None, 2], 3], [2, 1, 3]), ([[3, 1], 2], [2, 1, 3]), ([[1, None, 3], 2], [2, 1, 3])],
       "def avl_insert(root, key):\n    h = lambda n: 1 + max(h(n.left), h(n.right)) if n else 0\n    def right(y):\n        x = y.left; y.left = x.right; x.right = y; return x\n    def left(x):\n        y = x.right; x.right = y.left; y.left = x; return y\n    if not root: return TreeNode(key)\n    if key < root.val: root.left = avl_insert(root.left, key)\n    else: root.right = avl_insert(root.right, key)\n    b = h(root.left) - h(root.right)\n    if b > 1:\n        if key > root.left.val: root.left = left(root.left)\n        return right(root)\n    if b < -1:\n        if key < root.right.val: root.right = right(root.right)\n        return left(root)\n    return root",
       "tree"),
    _q([HEAP], "easy", "Check a Min-Heap", "is_min_heap", [("values", "value")],
       "A list stores a complete binary tree: the children of index i are at 2i + 1 and 2i + 2. Return True if every parent is less than or equal to its children.",
       ["Uses the correct child indexes", "Handles empty and single-item lists", "Runs in O(n) time"],
       [([[]], True), ([[1]], True), ([[1, 3, 2, 7, 5]], True), ([[1, 3, 2, 0]], False)],
       "def is_min_heap(values):\n    return all(values[(i - 1) // 2] <= values[i] for i in range(1, len(values)))"),
    _q([HEAP], "medium", "Kth Largest Element", "kth_largest", [("nums", "value"), ("k", "value")],
       "Return the kth largest element of a list. Duplicates count separately, and 1 <= k <= len(nums).",
       ["Keeps a heap of at most k items", "Counts duplicates", "Runs in O(n log k) time"],
       [([[1], 1], 1), ([[3, 2, 1, 5, 6, 4], 2], 5), ([[3, 2, 3, 1, 2, 4, 5, 5, 6], 4], 4), ([[2, 2], 2], 2)],
       "def kth_largest(nums, k):\n    return heapq.nlargest(k, nums)[-1]"),
    _q([HEAP], "hard", "Merge K Sorted Lists", "merge_sorted", [("lists", "value")],
       "Given a list of sorted lists, return one sorted list containing all of their values.",
       ["Uses a heap of the current smallest items", "Handles empty lists", "Runs in O(n log k) time"],
       [([[]], []), ([[[], []]], []), ([[[1, 4, 5], [1, 3, 4], [2, 6]]], [1, 1, 2, 3, 4, 4, 5, 6]), ([[[1]]], [1])],
       "def merge_sorted(lists):\n    return list(heapq.merge(*lists))"),
]


def pick_question(topic, difficulty, avoid_titles=()):
    """Closest match for the topic and difficulty, preferring unseen ones."""
    pool = [q for q in QUESTIONS if q["difficulty"] == difficulty] or QUESTIONS
    pool = [q for q in pool if topic in q["topics"]] or pool
    pool = [q for q in pool if q["title"] not in avoid_titles] or pool
    return random.choice(pool)
