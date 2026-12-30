# Binary Search and Sorting

## Binary search
Binary search finds a value in a sorted array by halving the range each step: O(log n) time and O(1) space.

    lo, hi = 0, len(nums) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if nums[mid] == target:
            return mid
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1

It also works on any yes/no condition that changes once from false to true. This is called binary search on the answer, for example "the smallest speed that finishes in time". In a rotated sorted array, at least one half around mid is always sorted; check whether the target lies in that half.

Common mistakes: using data that is not sorted, and an infinite loop because lo or hi does not move past mid.

## Comparing sorting algorithms

| Algorithm | Best | Average | Worst | Space | Stable |
|---|---|---|---|---|---|
| Bubble sort (with early exit) | O(n) | O(n^2) | O(n^2) | O(1) | Yes |
| Insertion sort | O(n) | O(n^2) | O(n^2) | O(1) | Yes |
| Selection sort | O(n^2) | O(n^2) | O(n^2) | O(1) | No |
| Merge sort | O(n log n) | O(n log n) | O(n log n) | O(n) | Yes |
| Quicksort | O(n log n) | O(n log n) | O(n^2) | O(log n) | No |
| Heapsort | O(n log n) | O(n log n) | O(n log n) | O(1) | No |

A stable sort keeps equal elements in their original order. Merge sort splits the array, sorts both halves and merges them. Quicksort picks a pivot, partitions around it and sorts both sides. Its worst case appears with bad pivots, such as the first element of sorted data; a random pivot makes that unlikely. Insertion sort is fast for small or nearly sorted input. Python's built-in sort is stable and O(n log n) in the worst case.

No comparison sort can beat O(n log n) in the worst case. Counting sort is O(n + k) for integers in a small range k.
