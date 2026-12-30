# AVL Trees: how an AVL tree rebalances itself

An AVL tree is a binary search tree in which the heights of the left and right subtrees of every node differ by at most 1. Balance factor = height(left) - height(right), so it must be -1, 0 or 1. After an insertion or deletion, walk back up to the root, update the heights, and rotate at any node whose balance factor becomes 2 or -2. The node is out of balance in one of four cases:

- Left-Left (LL): the left child is left-heavy. Fix: one right rotation at the node.
- Right-Right (RR): the right child is right-heavy. Fix: one left rotation at the node.
- Left-Right (LR): the left child is right-heavy. Fix: first a left rotation at the left child, then a right rotation at the node.
- Right-Left (RL): the right child is left-heavy. Fix: first a right rotation at the right child, then a left rotation at the node.

Rule: rotate towards the side that is too short. A left-heavy node needs a right rotation.

Example of LL: insert 30, 20, 10. Node 30 has balance factor 2. One right rotation at 30 makes 20 the root, with 10 on the left and 30 on the right. Example of LR: insert 30, 10, 20. Rotate left at 10, then right at 30. The root is again 20.

A rotation changes a few references, so it is O(1), and it keeps the BST order. Search, insertion and deletion are O(log n), because the height stays O(log n). An insertion needs at most one single or double rotation. A deletion can need rotations at several levels.

# Binary trees and binary search trees

A binary tree node has at most two children. In a binary search tree (BST), every value in the left subtree is smaller than the node and every value in the right subtree is larger. This applies to whole subtrees, not only to the direct children. Search, insertion and deletion are O(h) for height h: O(log n) when the tree is balanced and O(n) when it is a chain.

Traversals: preorder visits node, left, right. Inorder visits left, node, right, and gives the values of a BST in sorted order. Postorder visits left, right, node. Level order uses a queue. All are O(n).

# Heaps

A binary heap is a complete binary tree stored in an array. In a min-heap every parent is less than or equal to its children, so the smallest value is at the root. For index i, the children are at 2i + 1 and 2i + 2, and the parent is at (i - 1) // 2. Reading the minimum is O(1), push and pop are O(log n), and building a heap from an array is O(n). A heap is not sorted, and searching for any other value is O(n). Use a heap for priority queues, the top k values, merging sorted lists and Dijkstra's algorithm. Python's heapq module is a min-heap; push negative numbers to get a max-heap.
