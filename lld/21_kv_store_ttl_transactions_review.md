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

## Classes

6. Core classes?  
   Clock, Entry, Change, TransactionLayer, KeyValueStore, Session, ExpiryCleaner.

7. What does the shared store hold?  
   Only committed data.

8. What does a session hold?  
   Stack of change layers, one per transaction.

## Methods

9. set with no transaction?  
   Writes base directly.

10. delete inside a transaction?  
   Writes a tombstone.

11. get order?  
   Layers top-down, then base.

12. Tombstone read?  
   None.

13. rollback?  
   Pops top layer.

14. commit?  
   Merges top layer into one below or base.

15. No open transaction?  
   commit and rollback return false.

16. cleanup?  
   Removes expired keys from base.

## Patterns and Principles

17. Which pattern?  
   None named; layer stack.

## State and Flow

18. Outer commit?  
   Applied to store under one lock.

19. Expiry check?  
   Lazily on read, plus background cleaner.

## Concurrency

20. Conflicting sessions?  
   Version per key; refuse commit if read key changed.

## Extensibility

21. Extension: replicate to follower-how?  
   on_change(fn) called on real base changes.

22. Transaction writes fire when?  
   Only when committed into base.

23. Rollback or missing delete?  
   Fires nothing.

**Takeaway:** Committed store plus per-session layer stack; tombstones; lazy expiry.
