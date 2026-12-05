# 21 · KV Store with TTL + Transactions - Review

## Requirements

1. Operations?  
   Set, get, delete keys.

2. TTL?  
   Optional; expired keys not returned; cleaned automatically.

3. Transactions?  
   Begin, commit, rollback; may nest.

4. Isolation?  
   Hidden until commit; discarded on rollback.

5. Concurrency?  
   Correct under multiple threads.

6. Out of scope?  
   Replication by default, network protocol, data types beyond strings.

> **Key takeaway:** Requirements: set/get/delete, optional TTL with automatic cleanup, nestable begin/commit/rollback with changes hidden until commit, and thread safety.

## Classes

7. Core classes?  
   Clock, Entry, Change, TransactionLayer, KeyValueStore, Session, ExpiryCleaner.

8. What does the shared store hold?  
   Only committed data.

9. What does a session hold?  
   Stack of change layers, one per transaction.

10. Key fields?  
   Entry(value, expires_at, version); TransactionLayer(changes: key -> value | TOMBSTONE); Session(store, layers).

11. Relationships?  
   KeyValueStore holds committed Entries; each Session has a stack of TransactionLayers over that store.

## Public API

12. KV API?  
   set(key, value, ttl=None); get(key); delete(key); begin(); commit() -> bool; rollback() -> bool.

> **Key takeaway:** The shared store holds only committed entries; each session holds a stack of change layers, one per open transaction, over that store.

## Methods

13. set with no transaction?  
   Writes base directly.

14. delete inside a transaction?  
   Writes a tombstone.

15. get order?  
   Layers top-down, then base.

16. Tombstone read?  
   None.

17. rollback?  
   Pops top layer.

18. commit?  
   Merges top layer into one below or base.

19. No open transaction?  
   commit and rollback return false.

20. cleanup?  
   Removes expired keys from base.

> **Key takeaway:** Reads walk layers top-down then base, deletes inside a transaction write tombstones that read as None, rollback pops a layer, commit merges into the layer below or base, and both return false with no transaction.

## Patterns and Principles

21. Which pattern?  
   None named; layer stack.

22. SOLID shown?  
   SRP: store keeps committed data, session keeps pending; DIP: Clock injected.

## State and Flow

23. Outer commit?  
   Applied to store under one lock.

24. Expiry check?  
   Lazily on read, plus background cleaner.

## Concurrency

25. Conflicting sessions?  
   Version per key; refuse commit if read key changed.

26. Optimistic vs pessimistic?  
   Here optimistic: read versions checked at commit. Pessimistic locks keys on first touch.

> **Key takeaway:** Layer stack design (SRP, injected Clock); outer commit applies under one lock, expiry is lazy on read plus a background cleaner, and per-key versions give optimistic conflict detection vs pessimistic key locking.

## Extensibility

27. Extension: replicate to follower-how?  
   on_change(fn) called on real base changes.

28. Transaction writes fire when?  
   Only when committed into base.

29. Rollback or missing delete?  
   Fires nothing.

## Trade-offs and Failures

30. Persistence?  
   Write-ahead log before applying; periodic snapshot; replay log after snapshot on start.

31. Memory limit?  
   Evict with LRU/LFU or refuse writes when full.

32. Lazy expiry only?  
   Expired keys never read stay in memory; background cleaner samples keys.

## Testing

33. What to test?  
   Nested commit/rollback; tombstone hides base; fake clock for TTL.

> **Key takeaway:** Fire change hooks only on real base changes (commits), persist with WAL + snapshots, bound memory with eviction or refusal, sample keys so lazy expiry doesn't leak, and test nested transactions, tombstones and TTL with a fake clock.

**Takeaway:** Committed store plus per-session layer stack; tombstones; lazy expiry.
