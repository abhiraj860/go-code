# Distributed Cache - Redis - Review

## Key Takeaways to Remember

- **Cache NFRs: eventual consistency, <10ms get/set**; size by data (1TB) and throughput (100K rps).
- **O(1) LRU = hashmap + doubly linked list**.
- **Lazy deletion on GET is primary TTL expiry**; janitor is just a memory safety net.
- **Consistent hashing moves ~1/N keys**; modulo hashing remaps almost everything; vnodes balance load.
- **Prevent split-brain with quorum (N/2+1) or leases + fencing tokens**.
- **Hot keys: suffix copies**; read one random copy, write all copies.

## Key Takeaways

### Requirements

1. Which consistency model suits a distributed cache?  
   Eventual consistency; reads prioritize speed over strict accuracy.

2. Why accept stale cache reads?  
   Low impact compared to the cost of synchronizing all nodes on every write.

3. What latency target suits a distributed cache?  
   Under 10ms for both get and set.

4. What two numbers anchor cache sizing?  
   Total data size (e.g., 1 TB) and throughput (e.g., 100K requests/sec).

5. What do those numbers drive?  
   How many nodes you need and how to partition data.

### Core Entities

6. How does a distributed cache store data?  
   As key-value pairs; lookup by key is O(1).

### API

7. What is TTL?  
   Duration in seconds after which an entry is automatically removed.

8. How is TTL exposed in the API?  
   Optional field on writes, e.g., 'ttl: 3600' in the POST body.

### High Level Design

9. What is the primary TTL expiration mechanism?  
   Lazy deletion on GET: if expired, delete and return a miss.

10. What does lazy deletion guarantee?  
    Users never see stale data, regardless of when the janitor last ran.

11. What is the janitor's role?  
    Supplementary cleanup reclaiming memory for expired, unaccessed keys; a safety net.

12. Store raw TTL or computed expiration?  
    Computed expiration (now + TTL), so reads compare one stored number.

13. What structures make an O(1) LRU cache?  
    A hashmap plus a doubly linked list.

14. What happens on LRU access and eviction?  
    Access moves node to head; eviction removes tail and its hashmap key together.

### Deep Dives

15. How does quorum election prevent split-brain?  
    Requires N/2 + 1 votes; a recovered old primary can't reach a majority.

16. Problem with modulo hashing?  
    Adding/removing a node causes near-total data redistribution.

17. How much data moves with consistent hashing?  
    Roughly 1/N keys when the cluster changes.

18. What do virtual nodes do?  
    Give each physical server multiple ring positions to balance load evenly.

19. How are hot keys spread?  
    Writes go to N suffixed copies (popular_item_0, _1, _2).

20. How is suffix count N determined? (conflict)  
    Takeaways: fixed constant known to writers and readers; My Answers: adaptive via hot-key metadata.

21. How do readers read identical-value hot keys?  
    Pick one suffixed shard at random, avoiding full fan-out.

22. How does a promoted replica catch up on missed writes?  
    Replay a write-ahead or change log from its last sync point.

## My Answers

### High Level Design

23. What is a cache at its core?  
    A hash table giving O(1) lookups and inserts.

24. What do built-in hash tables handle for you?  
    Collision resolution and dynamic resizing.

25. How is TTL stored?  
    Tuples of value and expiration timestamp.

26. What is the janitor trade-off?  
    CPU usage from checking entries vs memory efficiency from prompt removal.

27. Why not just a hash table or just a list for LRU?  
    Hash table lacks access order; list is slow to find items.

28. How do LRU operations stay O(1)?  
    References between hash table entries and list nodes.

### Deep Dives

29. What is key to availability and fault tolerance?  
    Replication.

30. Why asynchronous replication?  
    Better write performance and writes proceed even when replicas are down.

31. Trade-off of async replication?  
    Replicas may temporarily have stale data.

32. How is primary failure detected?  
    Ephemeral lease in Zookeeper/etcd; expires if not renewed (say 10 seconds).

33. Which replica wins election?  
    The one with smallest replication lag.

34. Why can only one replica become primary?  
    Zookeeper's consensus guarantees only one acquires the primary lease.

35. How are stale-primary writes blocked?  
    Fencing tokens: monotonically increasing epoch; stale-epoch writes are rejected.

36. What does the old primary do after recovering?  
    Detects lost lease on renewal, demotes itself, syncs from new primary.

37. How much usable cache per 32GB instance?  
    About 24GB.

38. How many nodes for 1TB?  
    Roughly 50 nodes.

39. How many nodes for 100k rps at 20k rps/node?  
    5 nodes; storage needs dominate, so 50 nodes.

40. How does consistent hashing find a key's node?  
    Move clockwise around the ring from the key's position to the first node.

41. Where is hot-key metadata stored?  
    A config service like Zookeeper or a dedicated metadata cache.

42. How are writes to hot keys handled?  
    Write to ALL suffixed versions to keep them consistent.

43. Why is all-suffix write acceptable?  
    Hot keys are typically read-heavy with infrequent writes.

44. How are partial-value hot keys (e.g., counters) read?  
    Query all suffixes in parallel and sum or merge.

45. How are keys promoted to hot?  
    Auto-register when exceeding a threshold (say 1000 req/s); demote when normal.

46. Why adaptive hot-key promotion?  
    Only pay write amplification cost for keys that truly need it.
