# Linked Lists

A linked list is a chain of nodes. Each node stores a value and a reference to the next node. A doubly linked list also stores the previous node.

| Operation | Array | Linked list |
|---|---|---|
| Access by index | O(1) | O(n) |
| Insert or delete at the front | O(n) | O(1) |
| Insert or delete after a known node | O(n) | O(1) |
| Search | O(n) | O(n) |

Linked lists use extra memory for references and are slower to traverse than arrays in practice, because the nodes are scattered in memory and use the CPU cache poorly.

## Reversing a list
Keep prev and current. Save current.next, point current.next at prev, then move both forward. O(n) time and O(1) space.

    prev = None
    while head:
        next_node = head.next
        head.next = prev
        prev = head
        head = next_node
    return prev

## Fast and slow pointers
Slow moves one step while fast moves two. When fast reaches the end, slow is in the middle. If the list has a cycle, the pointers eventually meet (Floyd's cycle detection). To find where the cycle starts, move one pointer back to the head and advance both one step at a time until they meet again. O(n) time and O(1) space.

## Dummy node
Place a dummy node before the head when the head itself may be removed or replaced. It removes special cases. Return dummy.next.

## LRU cache
A hash map plus a doubly linked list gives O(1) get and put. The map finds the node, and the list keeps the order of use.

## Common mistakes
Losing the rest of the list by overwriting next too early, not handling an empty list or a single node, and creating a cycle by accident.
