# Dynamic Programming

Dynamic programming (DP) solves a problem by storing the answers to smaller subproblems. It applies when the problem has overlapping subproblems (the same ones are solved repeatedly) and optimal substructure (the best answer is built from the best answers to subproblems).

## Two styles
Memoization is top-down: write the recursion and cache each result, for example with functools.lru_cache. Tabulation is bottom-up: fill a table from the smallest subproblem upwards. Both usually have the same time complexity. Tabulation avoids recursion limits and often allows less memory.

## How to solve a DP problem
1. Define the state in words, such as "dp[a] is the fewest coins that make amount a".
2. Write the recurrence: how a state follows from smaller states.
3. Set the base cases.
4. Choose an order in which smaller states come first.
5. Check whether only the last row or the last few values are needed, to save space.

The time is the number of states multiplied by the work per state.

## Classic problems

| Problem | Recurrence | Time |
|---|---|---|
| Climbing stairs | ways[n] = ways[n-1] + ways[n-2] | O(n) |
| House robber | dp[i] = max(dp[i-1], dp[i-2] + value[i]) | O(n) |
| Coin change | dp[a] = 1 + min(dp[a - coin]) | O(amount * coins) |
| 0/1 knapsack | dp[i][w] = max(skip, take) | O(n * capacity) |
| Longest common subsequence | match: 1 + diagonal, else max(up, left) | O(m * n) |
| Edit distance | match: diagonal, else 1 + min(insert, delete, replace) | O(m * n) |

## Greedy or DP?
A greedy algorithm takes the best choice now and never reconsiders it. It is faster, but correct only when local choices lead to a global optimum. With coins 1, 3 and 4 and amount 6, greedy takes 4 + 1 + 1 (three coins), while DP finds 3 + 3 (two coins).

## Common mistakes
Wrong base cases, filling the table in an order that uses values not computed yet, and looping capacity upwards in one-dimensional 0/1 knapsack, which lets an item be used twice.
