# Graphs

A graph is a set of vertices (nodes) joined by edges. Edges can be directed or undirected, and weighted or unweighted. A tree is a connected graph without cycles.

An adjacency list uses O(V + E) space and suits most problems. An adjacency matrix uses O(V^2) space but checks a single edge in O(1), so it suits dense graphs.

## Breadth-first search (BFS)
Uses a queue and visits nodes in order of distance from the start. It finds the shortest path in an unweighted graph. O(V + E) time. Mark a node as visited when it is added to the queue, not when it is removed, or it can be added several times.

## Depth-first search (DFS)
Uses recursion or a stack and goes as deep as possible first. Use it for connected components, cycle detection, topological sorting and exploring all paths. O(V + E) time.

A grid is a graph too: each cell is a node connected to its neighbours. Number of Islands counts the connected components of land.

## Topological sort
Orders the nodes of a directed acyclic graph so that every edge points forward. Kahn's algorithm repeatedly removes nodes with no incoming edges. If some nodes are never removed, the graph has a cycle. O(V + E). Used for course prerequisites and build systems.

## Shortest paths

| Algorithm | Use when | Time |
|---|---|---|
| BFS | Edges have no weights | O(V + E) |
| Dijkstra with a binary heap | Weights are not negative | O((V + E) log V) |
| Bellman-Ford | Weights can be negative; detects negative cycles | O(V * E) |
| Floyd-Warshall | All pairs, small graphs | O(V^3) |

Dijkstra always finalises the closest unfinished node. A negative edge breaks this, because a node could be improved after it was finalised.

## Minimum spanning tree and union-find
Kruskal's algorithm sorts the edges and adds each one that does not form a cycle. Union-find tracks which nodes are connected, in almost O(1) per operation with path compression and union by rank. Prim's algorithm grows one tree using a heap.
