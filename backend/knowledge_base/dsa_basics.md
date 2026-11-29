# Codazc DSA & Logic Notes

## Arrays & Two-Pointer Technique
An array stores elements in contiguous memory, giving O(1) index lookup. The two-pointer technique uses two indices (e.g., `left = 0` and `right = len(arr) - 1`) moving toward each other or in the same direction to solve pair-sum, palindrome, and deduplication problems in O(n) time and O(1) extra space.
Real-world example: Merging two sorted leaderboard lists or scanning a sorted price range from both ends.

## Hash Maps (Dictionaries & Objects)
A hash map stores key-value pairs using a hash function so average lookup, insertion, and deletion run in O(1) time. Use hash maps whenever you need fast frequency counting, caching (memoization), or checking if a complement exists (like the Two Sum problem).
Real-world example: A phone contact book or URL shortener mapping short codes (`codazc.io/x9k`) directly to the full destination URL.

## Recursion & Base Cases
Recursion is a function calling itself on a smaller subproblem until it hits a base case. Every valid recursive function needs: (1) a clear base case that stops recursion, and (2) a recursive step that moves closer to that base case—otherwise a Stack Overflow occurs.
Real-world example: Navigating nested folders on your computer—to compute total folder size, add file sizes inside and recursively check each subfolder.

## Stacks & Queues
A Stack follows LIFO (Last-In, First-Out): `push` and `pop` happen at the top, ideal for undo/redo history, browser back buttons, and balanced bracket validation. A Queue follows FIFO (First-In, First-Out): items enter at the back and leave from the front, ideal for breadth-first search (BFS) and job scheduling.
Real-world example: A stack is like Ctrl+Z undo in a code editor; a queue is like a printer spooler printing documents in the exact order submitted.

## Big-O Time Complexity
Big-O describes how runtime grows as input size `n` increases: O(1) constant (hash lookup), O(log n) logarithmic (binary search), O(n) linear (single loop), O(n log n) linearithmic (merge sort), and O(n^2) quadratic (nested loops). Always identify the bottleneck loop when optimizing interviews.
