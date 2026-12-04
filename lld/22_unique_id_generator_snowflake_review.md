# 22 · Unique ID Generator (Snowflake) — Review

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

## Classes

7. Core classes?  
   IdParts, Clock, SystemClock, SnowflakeGenerator.

## Methods

8. Layout?  
   41 time + 10 machine + 12 sequence bits.

9. Machine id range?  
   0 to 1023, else ValueError.

10. Same millisecond?  
   Sequence + 1.

11. Sequence overflow?  
   Wait for next millisecond; sequence 0.

12. New millisecond?  
   Sequence 0.

13. Behind by ≤ 5 ms?  
   Wait until last; continue that millisecond.

14. Behind by more?  
   Raise ClockMovedBackwardsError.

15. decode?  
   Returns time, machine id, sequence.

## Patterns and Principles

16. Which pattern?  
   None named.

## Concurrency

17. How do threads coordinate?  
   A lock makes them take turns.

## Trade-offs and Failures

18. Why no clash between machines?  
   Different machine ids.

19. Why roughly sortable?  
   Time in the high bits.

20. Strictly ordered across machines?  
   No; clocks differ.

## Extensibility

21. Extension: fewer machines, more ids—how?  
   Configurable machine_bits replaces hard-coded 10.

**Takeaway:** Time-machine-sequence bits, lock around generation, handle overflow and clock skew.
