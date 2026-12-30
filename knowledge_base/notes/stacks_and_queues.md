# Stacks and Queues

A stack is last in, first out (LIFO): push and pop happen at the same end. A queue is first in, first out (FIFO): enqueue at the back and dequeue at the front. All of these operations are O(1).

In Python use a list for a stack (append and pop). For a queue use collections.deque (append and popleft). list.pop(0) is O(n) because every remaining element shifts.

## Uses of a stack
Matching brackets, undo, function calls, iterative depth-first search, and evaluating expressions. For brackets: push each opening bracket, and on a closing bracket pop and check that the types match. At the end the stack must be empty.

## Uses of a queue
Breadth-first search, level order traversal of a tree, scheduling and buffering.

## Monotonic stack
A stack whose values stay in increasing or decreasing order. It answers "next greater element" questions in O(n). While the new element is larger than the top, pop the top: the new element is its next greater element. Each element is pushed and popped at most once, so the total is O(n). Examples: Daily Temperatures and Largest Rectangle in a Histogram.

## Monotonic deque
For the maximum of every window of size k, keep indexes in a deque with decreasing values. Remove smaller values from the back, and remove the front when it leaves the window. The front is always the maximum. O(n) time and O(k) space.

## Queue from two stacks
Push onto the first stack. To dequeue, if the second stack is empty, move everything across, then pop. Each element moves once, so the amortized cost is O(1).

## Common mistakes
Popping from an empty stack, and forgetting to check that the stack is empty at the end.
