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

8. Out of scope?  
   Email rendering engine, marketing campaigns, analytics.

9. Non-functional asks?  
   High throughput, non-blocking caller, at-least-once delivery.

> **Key takeaway:** Requirements: pluggable channels, user preferences, templates, types and priorities, event fan-out, retries with tracked status, non-blocking callers, and at-least-once delivery.

## Classes

10. Core classes?  
   Template, User, Channel, Registry, Delivery, Notification, RetryPolicy, queue, worker, events.

11. Deliveries per notification?  
   One per channel.

12. Delivery status?  
   Each delivery has its own.

13. Enums?  
   ChannelType (EMAIL, SMS, PUSH), Priority (HIGH, NORMAL, LOW), DeliveryStatus (PENDING, SENT, FAILED).

14. Key fields?  
   Notification(id, user, type, template, params, priority); Delivery(id, nid, channel, status, attempts, ready_at).

15. Preferences?  
   UserPreferences(user, channels per type, quiet_hours).

16. Relationships?  
   Notification has one Delivery per chosen channel; Registry maps ChannelType -> Channel.

> **Key takeaway:** One Delivery per channel per notification, each with its own status and attempts; preferences include quiet hours; Registry maps channel type to implementation.

## Public API

17. NotificationService API?  
   notify(user, type, params) -> nid; process(now) -> count; status(nid).

## Methods

18. notify?  
   Creates deliveries, pushes to min-heap by ready time.

19. Heap tie-break?  
   Sequence number, insertion order.

20. process(now)?  
   Handles deliveries ready by now, including retries.

21. Retry delay?  
   now + backoff × 2^(attempts−1).

22. When FAILED?  
   attempts == max_attempts.

23. status(nid)?  
   PENDING if any pending; SENT if all; else FAILED.

> **Key takeaway:** notify creates deliveries in a min-heap keyed by ready time (sequence tie-break); process handles ready ones with exponential backoff retries; notification status is computed from deliveries.

## Patterns and Principles

24. Which patterns?  
   Strategy for channels, Observer for events, queue + worker.

25. Fast half?  
   Checks prefs, renders template, enqueues, returns.

26. Slow half?  
   Worker sends, records, retries.

27. Why compute notification status?  
   Derived from deliveries; two copies would disagree.

28. SOLID shown?  
   OCP: new channel class; SRP: worker sends, service enqueues.

## State and Flow

29. Delivery outcomes?  
   SENT on success; retry or FAILED on failure.

30. Quiet hours?  
   Non-urgent delivery's ready_at pushed to end of quiet window.

> **Key takeaway:** Strategy for channels, Observer for events, queue + worker split: fast half enqueues, slow half sends and retries; quiet hours just push ready_at forward.

## Concurrency

31. Several workers?  
   Heap pop under a lock; each delivery owned by one worker at a time.

## Extensibility

32. Extension: fixed retry delay-how?  
   retry.delay(attempts) passed in.

33. Retry options?  
   ExponentialBackoff default, FixedDelay.

## Trade-offs and Failures

34. Hard part?  
   Priority queue also holding retries until ready.

35. Duplicate sends?  
   Idempotency key per delivery.

36. Crash?  
   Durable queue; worker unchanged.

37. Per-user rate limit?  
   Rate limiter per (user, channel) before enqueue; drop or delay low priority.

## Testing

38. What to test?  
   Fake channel that fails n times; assert retry times and final status.

> **Key takeaway:** Multiple workers pop under a lock, retry policy is injectable, use idempotency keys against duplicates, a durable queue for crashes, per-user rate limits, and test with a fake channel that fails n times.

**Takeaway:** One delivery per channel, retry heap by ready time, status computed.
