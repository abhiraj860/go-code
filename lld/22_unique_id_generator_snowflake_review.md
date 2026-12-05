# 22 · Unique ID Generator (Snowflake) - Review

## Requirements

1. Uniqueness?  
   Across machines, no coordination.

2. Ordering?  
   Roughly by creation time.

3. Id parts?  
   Timestamp, machine id, sequence.

4. Many per millisecond?  
   Yes; wait for next when sequence runs out.

5. Threads?  
   Safe.

6. Clock backwards?  
   Must be handled.

7. Out of scope?  
   Central counter service, UUID strings, guaranteed gap-free ids.

> **Key takeaway:** Requirements: unique ids across machines without coordination, roughly time-ordered, built from timestamp + machine id + sequence, many per millisecond, thread safe, and clock-skew aware.

## Classes

8. Core classes?  
   IdParts, Clock, SystemClock, SnowflakeGenerator.

9. Key fields?  
   SnowflakeGenerator(machine_id, last_ms, sequence, epoch, clock, lock).

## Public API

10. Generator API?  
   next_id() -> int; decode(id) -> IdParts.

## Methods

11. Layout?  
   41 time + 10 machine + 12 sequence bits.

12. Machine id range?  
   0 to 1023, else ValueError.

13. Same millisecond?  
   Sequence + 1.

14. Sequence overflow?  
   Wait for next millisecond; sequence 0.

15. New millisecond?  
   Sequence 0.

16. Behind by ≤ 5 ms?  
   Wait until last; continue that millisecond.

17. Behind by more?  
   Raise ClockMovedBackwardsError.

18. decode?  
   Returns time, machine id, sequence.

19. Custom epoch?  
   Timestamp = now - epoch (e.g. service launch day) so 41 bits last longer.

20. How long do 41 bits last?  
   2^41 ms is about 69 years from the epoch.

21. Why 41/10/12?  
   1024 machines, 4096 ids per ms per machine, sign bit 0 so id stays positive.

> **Key takeaway:** Know the layout cold: 41 time + 10 machine + 12 sequence bits (sign bit 0) with a custom epoch (~69 years); same ms increments sequence, overflow waits for the next ms, small clock drift waits and large drift raises.

## Patterns and Principles

22. Which pattern?  
   None named.

23. SOLID shown?  
   DIP: Clock injected so time is testable.

## State and Flow

24. next_id flow?  
   Lock -> read clock -> handle backwards -> same ms seq+1 or new ms seq 0 -> compose bits.

## Concurrency

25. How do threads coordinate?  
   A lock makes them take turns.

## Extensibility

26. Extension: fewer machines, more ids-how?  
   Configurable machine_bits replaces hard-coded 10.

## Trade-offs and Failures

27. Why no clash between machines?  
   Different machine ids.

28. Why roughly sortable?  
   Time in the high bits.

29. Strictly ordered across machines?  
   No; clocks differ.

30. How are machine ids assigned?  
   Config, or lease from ZooKeeper/etcd so no two share one.

31. Id leaks info?  
   Reveals creation time and volume; avoid for public ids if that matters.

## Testing

32. How to test?  
   Fake clock: same ms 4097 calls waits; clock back 3 ms waits; back 10 ms raises.

> **Key takeaway:** Lock around generation with an injected Clock; uniqueness comes from machine ids (assigned by config or ZooKeeper/etcd lease), ordering from time in high bits but never strict across machines; ids leak creation time, and test overflow and skew with a fake clock.

**Takeaway:** Time-machine-sequence bits, lock around generation, handle overflow and clock skew.
