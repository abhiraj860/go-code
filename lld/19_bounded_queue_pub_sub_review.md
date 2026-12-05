# 19 · Bounded Queue + Pub-Sub - Review

## Requirements

1. Queue capacity?  
   Fixed.

2. Full or empty?  
   Producers wait when full; consumers when empty.

3. Order?  
   FIFO; no lost or duplicated items.

4. Timeout?  
   Optional on add and remove.

5. Pub-sub?  
   Named topics; subscribe and unsubscribe.

6. Delivery?  
   Every subscriber gets messages published after subscribing.

7. Pace?  
   Each subscriber independent; per-topic order kept.

8. Shutdown?  
   Clean.

9. Out of scope?  
   Persistence, network broker, partitions.

> **Key takeaway:** Requirements: fixed-capacity blocking queue (producers wait when full, consumers when empty) with FIFO, optional timeouts and clean shutdown; pub-sub with topics, independent subscriber pace and per-topic order.

## Classes

10. Core classes?  
   BoundedQueue, Message, Topic, Broker.

11. BoundedQueue internals?  
   Lock, not_full, not_empty.

12. Topic internals?  
   Log plus offsets.

13. Key fields?  
   BoundedQueue(capacity, items, lock, not_full, not_empty, closed); Topic(name, log, base_offset, offsets).

14. Relationships?  
   Broker has many Topics; Topic has a log and one offset per subscriber group.

## Public API

15. BoundedQueue and Broker API?  
   put/offer(item, timeout), take/poll(timeout), close(); publish(topic, msg), subscribe(topic, group), poll(topic, group, max_n).

> **Key takeaway:** BoundedQueue = lock + not_full + not_empty conditions; Topic = append-only log + one offset per subscriber group; Broker owns topics.

## Methods

16. offer when full?  
   Returns false.

17. poll when empty?  
   Returns None.

18. publish?  
   Returns offset 0, 1, ….

19. subscribe start?  
   Oldest kept offset; resubscribe no-op.

20. Topic poll?  
   Up to max_n messages; advances offset.

21. trim?  
   Drops messages below slowest group's offset.

> **Key takeaway:** offer returns false when full and poll None when empty; publish returns increasing offsets, subscribe starts at oldest kept offset, poll advances the offset, trim drops below the slowest group.

## Patterns and Principles

22. Which patterns?  
   Producer-Consumer and log-based Pub-Sub.

23. Queue vs pub-sub delivery?  
   Queue: one consumer per item; pub-sub: each subscriber.

24. SOLID shown?  
   SRP: queue only blocks/wakes; Topic only stores log and offsets.

## State and Flow

25. Shutdown semantics?  
   close(): producers fail at once; consumers drain remaining items, then get None.

## Concurrency

26. Both built on?  
   A monitor: lock plus condition variables.

27. while or if around wait?  
   while.

28. Why notify_all?  
   Safe with timeouts and shutdown; woken threads re-check.

29. Offsets handed out where?  
   Under the topic lock.

> **Key takeaway:** Producer-Consumer vs log-based Pub-Sub (one consumer per item vs every subscriber); both are monitors: always wait in a while loop, prefer notify_all, hand out offsets under the topic lock, close lets consumers drain.

## Extensibility

30. Extension: filtered groups-how?  
   subscribe(group, filter).

31. Offset with filter?  
   Moves past every scanned message.

32. Why?  
   So trim still works.

## Trade-offs and Failures

33. Delivery guarantee?  
   Offset moved on poll is at-most-once; move after ack for at-least-once.

34. Back-pressure?  
   Bounded queue blocks producers; slow subscriber holds back trim, so cap log size.

35. Why not a busy loop?  
   Wastes CPU; condition variables sleep until signalled.

## Testing

36. How to test?  
   Threads with timeouts; assert no lost or duplicate items; close wakes waiters.

> **Key takeaway:** Filtered groups still advance past scanned messages so trim works; moving offset on poll is at-most-once vs after ack for at-least-once; bound everything for back-pressure, never busy-wait, and test no loss or duplication.

**Takeaway:** Monitor with while-wait; log per topic, offset per subscriber, trim to slowest.
