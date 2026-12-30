# Arrays, Strings and Hashing

An array stores elements next to each other in memory. Reading or writing by index is O(1). Searching an unsorted array is O(n). Inserting or deleting in the middle is O(n) because later elements shift. A Python list is a dynamic array: append is amortized O(1), because the list occasionally copies itself into a larger block.

Python strings are immutable, so building a string with += in a loop can cost O(n^2). Collect the pieces in a list and use "".join(parts), which is O(n).

## Hash maps
A hash map (Python dict or set) gives average O(1) insert, lookup and delete, and O(n) in the worst case when many keys collide. Use one to count items, remember what has been seen, or find a matching value. Two Sum: for each number, check whether target - number was already seen. This takes O(n) time and O(n) space, compared with O(n^2) for checking every pair.

Hash map or sorting? Use a hash map when you only need to look up, count or match items: it is O(n) in total but uses O(n) extra memory and keeps no sorted order. Sort, in O(n log n), when you need order: ranges, nearest values, merging intervals, or two pointers. Sorting in place needs less extra memory.

## Two pointers
Two indexes move through the data, often from both ends. Typical uses: a pair with a given sum in a sorted array, reversing in place, palindrome checks and removing duplicates. Usually O(n) time and O(1) space.

## Sliding window
A window [left, right] covers a contiguous part of an array or string. Expand right, and move left forward when the window breaks a rule. Use it for "longest" or "shortest" substring or subarray problems. Each index enters and leaves at most once, so the total is O(n), even with a nested while loop.

## Prefix sums
prefix[i] is the sum of the first i elements. The sum of elements l to r is prefix[r + 1] - prefix[l]. Building the array is O(n) and each range query is then O(1).

## Kadane's algorithm
Maximum subarray sum in O(n): current = max(x, current + x), best = max(best, current).

## Common mistakes
Off-by-one window sizes (the size is right - left + 1), changing a list while looping over it, and forgetting empty or single-element input.
