# 7 · LRU / LFU Cache - Review

## Requirements

1. Capacity?  
   Fixed.

2. Missing key?  
   Indicated; LRU get returns −1.

3. LRU eviction?  
   Entry used longest ago.

4. LFU eviction?  
   Fewest uses; ties by oldest use.

5. Complexity?  
   Reads and writes constant time.

6. Eviction rule?  
   Replaceable.

7. Concurrency?  
   Correct under multiple threads.

8. Out of scope?  
   Persistence, distributed cache, write-back to DB.

> **Key takeaway:** Fixed capacity, O(1) get and put, LRU evicts least recently used, LFU evicts fewest uses with oldest-use tie-break, eviction rule replaceable, and thread safe.

## Classes

9. Core classes?  
   UsageList, EvictionPolicy, LruPolicy, LfuPolicy, Cache.

10. What does the cache own?  
   Values and capacity.

11. What does the policy own?  
   Only key order or counts.

12. Key fields?  
   Node(key, value, prev, next); UsageList(head, tail); Cache(capacity, map, policy, lock).

13. Interfaces vs concrete?  
   EvictionPolicy interface: LruPolicy, LfuPolicy, FIFOPolicy.

## Public API

14. Cache API?  
   get(key) -> value | -1; put(key, value); keys() -> list.

> **Key takeaway:** Cache owns values and capacity, the EvictionPolicy owns only order or counts; nodes form a doubly linked list behind a hashmap.

## Methods

15. LRU structure?  
   Hashmap plus own doubly linked list.

16. Can LRU use OrderedDict?  
   No, in base problem.

17. LRU on use?  
   Move entry to front.

18. LRU when full?  
   Evict the tail.

19. keys() order?  
   Most to least recently used.

20. LFU structure?  
   key→count, count→keys in order, min_count.

21. New LFU key?  
   Resets min_count to 1.

22. LFU tie-break?  
   Within same count, least recently used (each count bucket is ordered).

23. LFU get?  
   Move key from count c bucket to c+1; if c was min_count and bucket empty, min_count+1.

> **Key takeaway:** LRU = hashmap + own doubly linked list (move to front on use, evict tail); LFU = key->count, count->ordered keys, and min_count which resets to 1 on insert and bumps when its bucket empties.

## Patterns and Principles

24. Which pattern?  
   Strategy for eviction.

25. SOLID shown?  
   SRP: cache holds values, policy holds order; OCP: new policy class.

## State and Flow

26. put flow?  
   Exists: update and touch. New: if full evict policy victim; insert; add to policy.

## Concurrency

27. Why does get need the lock?  
   It changes the order.

28. Better than one big lock?  
   Shard into N segments by key hash, each with its own lock.

## Extensibility

29. Extension: swappable eviction-interface?  
   add(key), touch(key), evict() returns key.

30. Extension policies?  
   LRUPolicy (OrderedDict allowed) and FIFOPolicy.

31. FIFOPolicy touch?  
   Does nothing.

32. Cache vs policy in extension?  
   Cache stores values; asks policy which to evict.

33. TTL follow-up?  
   Store expiry with value; expired reads as missing.

> **Key takeaway:** Strategy for eviction (SRP, OCP); put updates-and-touches or evicts the policy's victim then inserts; get needs the lock because it reorders, and sharding by key hash beats one big lock; TTL reads expired as missing.

## Trade-offs and Failures

34. LRU vs LFU?  
   LRU adapts fast to change; LFU keeps hot keys but old popular keys stick.

35. Capacity 0?  
   put does nothing; get misses.

## Testing

36. What to test?  
   Eviction order after mixed gets/puts; capacity 1; update existing key does not evict.

> **Key takeaway:** LRU adapts fast while LFU keeps hot keys but old popular ones stick; handle capacity 0, and test eviction order, capacity 1, and that updating an existing key does not evict.

**Takeaway:** Hashmap plus linked list; LFU min_count; reads lock too; policy picks victim.
