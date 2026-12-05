# 13 · Notification Service - Review

## Requirements

1. Channels?  
   Email, SMS, push; easy to add.

2. User choice?  
   Which channels and types they want.

3. Content?  
   Templates with placeholders.

4. Notification attributes?  
   Types and priorities.

5. Event fan-out?  
   Several parties notified automatically.

6. Failures?  
   Retried; delivery status tracked.

7. Caller blocking?  
   Must not block caller.

## Classes

8. Core classes?  
   Template, User, Channel, Registry, Delivery, Notification, RetryPolicy, queue, worker, events.

9. Deliveries per notification?  
   One per channel.

10. Delivery status?  
   Each delivery has its own.

## Methods

11. notify?  
   Creates deliveries, pushes to min-heap by ready time.

12. Heap tie-break?  
   Sequence number, insertion order.

13. process(now)?  
   Handles deliveries ready by now, including retries.

14. Retry delay?  
   now + backoff × 2^(attempts−1).

15. When FAILED?  
   attempts == max_attempts.

16. status(nid)?  
   PENDING if any pending; SENT if all; else FAILED.

## Patterns and Principles

17. Which patterns?  
   Strategy for channels, Observer for events, queue + worker.

18. Fast half?  
   Checks prefs, renders template, enqueues, returns.

19. Slow half?  
   Worker sends, records, retries.

20. Why compute notification status?  
   Derived from deliveries; two copies would disagree.

## State and Flow

21. Delivery outcomes?  
   SENT on success; retry or FAILED on failure.

## Extensibility

22. Extension: fixed retry delay-how?  
   retry.delay(attempts) passed in.

23. Retry options?  
   ExponentialBackoff default, FixedDelay.

## Trade-offs and Failures

24. Hard part?  
   Priority queue also holding retries until ready.

25. Duplicate sends?  
   Idempotency key per delivery.

26. Crash?  
   Durable queue; worker unchanged.

**Takeaway:** One delivery per channel, retry heap by ready time, status computed.
