# Distributed Cache - Redis — Review

## Key Takeaways to Remember

- **Cache NFRs: eventual consistency, <10ms get/set**; size by data (1TB) and throughput (100K rps).
- **O(1) LRU = hashmap + doubly linked list**.
- **Lazy deletion on GET is primary TTL expiry**; janitor is just a memory safety net.
- **Consistent hashing moves ~1/N keys**; modulo hashing remaps almost everything; vnodes balance load.
- **Prevent split-brain with quorum (N/2+1) or leases + fencing tokens**.
- **Hot keys: suffix copies**; read one random copy, write all copies.

## Key Takeaways

### Requirements

1. **Q:** Which consistency model suits a distributed cache?
   A: Eventual consistency; reads prioritize speed over strict accuracy.

2. **Q:** Why accept stale cache reads?
   A: Low impact compared to the cost of synchronizing all nodes on every write.

3. **Q:** What latency target suits a distributed cache?
   A: Under 10ms for both get and set.

4. **Q:** What two numbers anchor cache sizing?
   A: Total data size (e.g., 1 TB) and throughput (e.g., 100K requests/sec).

5. **Q:** What do those numbers drive?
   A: How many nodes you need and how to partition data.

### Core Entities

6. **Q:** How does a distributed cache store data?
   A: As key-value pairs; lookup by key is O(1).

### API

7. **Q:** What is TTL?
   A: Duration in seconds after which an entry is automatically removed.

8. **Q:** How is TTL exposed in the API?
   A: Optional field on writes, e.g., 'ttl: 3600' in the POST body.

### High Level Design

9. **Q:** What is the primary TTL expiration mechanism?
   A: Lazy deletion on GET: if expired, delete and return a miss.

10. **Q:** What does lazy deletion guarantee?
    A: Users never see stale data, regardless of when the janitor last ran.

11. **Q:** What is the janitor's role?
    A: Supplementary cleanup reclaiming memory for expired, unaccessed keys; a safety net.

12. **Q:** Store raw TTL or computed expiration?
    A: Computed expiration (now + TTL), so reads compare one stored number.

13. **Q:** What structures make an O(1) LRU cache?
    A: A hashmap plus a doubly linked list.

14. **Q:** What happens on LRU access and eviction?
    A: Access moves node to head; eviction removes tail and its hashmap key together.

### Deep Dives

15. **Q:** How does quorum election prevent split-brain?
    A: Requires N/2 + 1 votes; a recovered old primary can't reach a majority.

16. **Q:** Problem with modulo hashing?
    A: Adding/removing a node causes near-total data redistribution.

17. **Q:** How much data moves with consistent hashing?
    A: Roughly 1/N keys when the cluster changes.

18. **Q:** What do virtual nodes do?
    A: Give each physical server multiple ring positions to balance load evenly.

19. **Q:** How are hot keys spread?
    A: Writes go to N suffixed copies (popular_item_0, _1, _2).

20. **Q:** How is suffix count N determined? (conflict)
    A: Takeaways: fixed constant known to writers and readers; My Answers: adaptive via hot-key metadata.

21. **Q:** How do readers read identical-value hot keys?
    A: Pick one suffixed shard at random, avoiding full fan-out.

22. **Q:** How does a promoted replica catch up on missed writes?
    A: Replay a write-ahead or change log from its last sync point.

## My Answers

### High Level Design

23. **Q:** What is a cache at its core?
    A: A hash table giving O(1) lookups and inserts.

24. **Q:** What do built-in hash tables handle for you?
    A: Collision resolution and dynamic resizing.

25. **Q:** How is TTL stored?
    A: Tuples of value and expiration timestamp.

26. **Q:** What is the janitor trade-off?
    A: CPU usage from checking entries vs memory efficiency from prompt removal.

27. **Q:** Why not just a hash table or just a list for LRU?
    A: Hash table lacks access order; list is slow to find items.

28. **Q:** How do LRU operations stay O(1)?
    A: References between hash table entries and list nodes.

### Deep Dives

29. **Q:** What is key to availability and fault tolerance?
    A: Replication.

30. **Q:** Why asynchronous replication?
    A: Better write performance and writes proceed even when replicas are down.

31. **Q:** Trade-off of async replication?
    A: Replicas may temporarily have stale data.

32. **Q:** How is primary failure detected?
    A: Ephemeral lease in Zookeeper/etcd; expires if not renewed (say 10 seconds).

33. **Q:** Which replica wins election?
    A: The one with smallest replication lag.

34. **Q:** Why can only one replica become primary?
    A: Zookeeper's consensus guarantees only one acquires the primary lease.

35. **Q:** How are stale-primary writes blocked?
    A: Fencing tokens: monotonically increasing epoch; stale-epoch writes are rejected.

36. **Q:** What does the old primary do after recovering?
    A: Detects lost lease on renewal, demotes itself, syncs from new primary.

37. **Q:** How much usable cache per 32GB instance?
    A: About 24GB.

38. **Q:** How many nodes for 1TB?
    A: Roughly 50 nodes.

39. **Q:** How many nodes for 100k rps at 20k rps/node?
    A: 5 nodes; storage needs dominate, so 50 nodes.

40. **Q:** How does consistent hashing find a key's node?
    A: Move clockwise around the ring from the key's position to the first node.

41. **Q:** Where is hot-key metadata stored?
    A: A config service like Zookeeper or a dedicated metadata cache.

42. **Q:** How are writes to hot keys handled?
    A: Write to ALL suffixed versions to keep them consistent.

43. **Q:** Why is all-suffix write acceptable?
    A: Hot keys are typically read-heavy with infrequent writes.

44. **Q:** How are partial-value hot keys (e.g., counters) read?
    A: Query all suffixes in parallel and sum or merge.

45. **Q:** How are keys promoted to hot?
    A: Auto-register when exceeding a threshold (say 1000 req/s); demote when normal.

46. **Q:** Why adaptive hot-key promotion?
    A: Only pay write amplification cost for keys that truly need it.
