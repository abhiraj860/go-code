# 7 · LRU / LFU Cache — Review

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

## Classes

8. Core classes?  
   UsageList, EvictionPolicy, LruPolicy, LfuPolicy, Cache.

9. What does the cache own?  
   Values and capacity.

10. What does the policy own?  
   Only key order or counts.

## Methods

11. LRU structure?  
   Hashmap plus own doubly linked list.

12. Can LRU use OrderedDict?  
   No, in base problem.

13. LRU on use?  
   Move entry to front.

14. LRU when full?  
   Evict the tail.

15. keys() order?  
   Most to least recently used.

16. LFU structure?  
   key→count, count→keys in order, min_count.

17. New LFU key?  
   Resets min_count to 1.

## Patterns and Principles

18. Which pattern?  
   Strategy for eviction.

## Concurrency

19. Why does get need the lock?  
   It changes the order.

## Extensibility

20. Extension: swappable eviction—interface?  
   add(key), touch(key), evict() returns key.

21. Extension policies?  
   LRUPolicy (OrderedDict allowed) and FIFOPolicy.

22. FIFOPolicy touch?  
   Does nothing.

23. Cache vs policy in extension?  
   Cache stores values; asks policy which to evict.

24. TTL follow-up?  
   Store expiry with value; expired reads as missing.

**Takeaway:** Hashmap plus linked list; LFU min_count; reads lock too; policy picks victim.
