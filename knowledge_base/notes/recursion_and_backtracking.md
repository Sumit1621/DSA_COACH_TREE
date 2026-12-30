# Recursion and Backtracking

A recursive function solves a problem by calling itself on a smaller input. It needs a base case that stops, and a recursive case that moves towards it. Every call uses stack space, so a recursion of depth d uses O(d) memory. Python stops at a depth of about 1000 by default and raises RecursionError.

## Finding the complexity
Multiply the number of calls by the work per call. Naive Fibonacci makes O(2^n) calls. Fast power halves n each time, so it is O(log n). Merge sort does O(n) work on each of log n levels, so it is O(n log n).

## Divide and conquer
Split the problem, solve the parts and combine the results. Examples: merge sort, quicksort and binary search.

## Backtracking
Backtracking builds a solution one choice at a time and undoes a choice when it cannot work:

    def backtrack(path, choices):
        if is_complete(path):
            results.append(path[:])
            return
        for choice in choices:
            if is_valid(choice, path):
                path.append(choice)
                backtrack(path, choices)
                path.pop()

Copy the path when saving it. Otherwise every saved result refers to the same list.

Typical sizes: subsets O(n * 2^n), permutations O(n * n!). Pruning, which means rejecting invalid choices early, does not usually change the worst case but saves a lot of work. In N-Queens, place one queen per row and keep sets of used columns and diagonals. Row - column is constant on one diagonal and row + column on the other, so each check is O(1).

## Common mistakes
A missing base case, forgetting to undo a choice, and recomputing the same subproblem. If subproblems repeat, use dynamic programming.
