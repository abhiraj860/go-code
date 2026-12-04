# 19 · Bounded Queue + Pub-Sub — Review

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

## Classes

9. Core classes?  
   BoundedQueue, Message, Topic, Broker.

10. BoundedQueue internals?  
   Lock, not_full, not_empty.

11. Topic internals?  
   Log plus offsets.

## Methods

12. offer when full?  
   Returns false.

13. poll when empty?  
   Returns None.

14. publish?  
   Returns offset 0, 1, ….

15. subscribe start?  
   Oldest kept offset; resubscribe no-op.

16. Topic poll?  
   Up to max_n messages; advances offset.

17. trim?  
   Drops messages below slowest group's offset.

## Patterns and Principles

18. Which patterns?  
   Producer–Consumer and log-based Pub-Sub.

19. Queue vs pub-sub delivery?  
   Queue: one consumer per item; pub-sub: each subscriber.

## Concurrency

20. Both built on?  
   A monitor: lock plus condition variables.

21. while or if around wait?  
   while.

22. Why notify_all?  
   Safe with timeouts and shutdown; woken threads re-check.

23. Offsets handed out where?  
   Under the topic lock.

## Extensibility

24. Extension: filtered groups—how?  
   subscribe(group, filter).

25. Offset with filter?  
   Moves past every scanned message.

26. Why?  
   So trim still works.

**Takeaway:** Monitor with while-wait; log per topic, offset per subscriber, trim to slowest.
