# 29 · Webhook Delivery - Review

## Requirements

1. Registration?  
   Endpoints with chosen event types.

2. Delivery?  
   Every subscribed endpoint, HTTP POST, non-blocking.

3. Security?  
   Signed; replay detectable.

4. Success?  
   2xx within time limit.

5. Retried?  
   Timeouts, 429, 5xx, growing delays.

6. Not retried?  
   Other failures.

7. After last retry?  
   Dead-letter list, replayable.

8. Guarantee?  
   At least once; unique event id for dedupe.

9. Isolation?  
   Slow endpoint must not delay others.

10. Failing endpoint?  
   Auto-disabled; customer can re-enable.

11. Records?  
   Every attempt with status, code, timing.

12. Secret rotation?  
   Without missing deliveries.

13. Out of scope?  
   Customer dashboard UI, event schema registry.

> **Key takeaway:** Requirements: endpoint registration by event type, non-blocking POST delivery, signed payloads with replay detection, retry on timeout/429/5xx only, dead letters, at-least-once with event ids, isolation, auto-disable, attempt records and secret rotation.

## Classes

14. Core classes?  
   Event, Endpoint, PayloadSigner, sender, classifier, RetryPolicy, Delivery, queue, service, pool.

15. Deliveries per event?  
   One per subscribed endpoint.

16. Enums?  
   DeliveryStatus (PENDING, SUCCEEDED, RETRYING, DEAD), FailureKind (RETRYABLE, PERMANENT).

17. Key fields?  
   Endpoint(id, url, secrets, types, enabled); Event(id, type, payload, time); Delivery(id, event, endpoint, attempts, next_at, status).

18. Relationships?  
   Event has one Delivery per subscribed Endpoint; Delivery has many attempt records.

## Public API

19. WebhookService API?  
   register(url, types) -> endpoint; publish_event(event); deliver_next(); replay(delivery_id); enable/disable(endpoint).

> **Key takeaway:** One Delivery per subscribed endpoint per event with status and attempt records; failures are classified RETRYABLE vs PERMANENT.

## Methods

20. publish?  
   One job per endpoint's own lane.

21. deliver_next?  
   Next non-empty lane round-robin; send front job.

22. Failure with attempts left?  
   Back of its lane.

23. Out of attempts?  
   Added to dead_letters.

24. Receiver.receive?  
   Processes each event id only once.

25. Signing?  
   HMAC-SHA256 over timestamp + body with endpoint secret; header carries both.

26. Replay detection?  
   Receiver rejects timestamp older than ~5 min and seen event ids.

27. Secret rotation?  
   Sign with both old and new secret during overlap; receiver accepts either.

> **Key takeaway:** Each endpoint has its own lane served round-robin, failed jobs go to the back until out of attempts then dead-letter; HMAC over timestamp + body, receivers reject stale timestamps and seen ids, rotate by signing with both secrets.

## Patterns and Principles

28. Which patterns?  
   Pub-Sub fan-out, queue + workers, Circuit Breaker.

29. SOLID shown?  
   SRP: signer, sender, classifier split; OCP: new retry policy.

## State and Flow

30. Delivery states?  
   PENDING -> SUCCEEDED; or -> RETRYING -> ... -> DEAD; DEAD -> PENDING on replay.

## Concurrency

31. Per-endpoint limit?  
   Worker limit per endpoint lane.

## Extensibility

32. Extension: event-type subscriptions-how?  
   subscribe(endpoint, types); publish_event fans out.

33. Fan-out order?  
   Subscription order.

34. publish still works?  
   Yes, for direct sends.

> **Key takeaway:** Pub-Sub fan-out, queue + workers and Circuit Breaker; split signer, sender and classifier; know the delivery state machine including replay from DEAD, and limit workers per endpoint lane.

## Trade-offs and Failures

35. Why round-robin lanes?  
   One bad customer can't starve others.

36. Exactly once?  
   No; at least once plus receiver dedupe.

37. Crash safety?  
   Outbox: write delivery in same DB transaction.

38. Ordering per endpoint?  
   Not guaranteed with retries; send sequence number so receiver orders.

## Testing

39. How to test?  
   Fake sender returns 500/429/400; assert retry vs dead; fake clock for backoff.

> **Key takeaway:** Round-robin lanes stop one bad customer starving others; exactly-once is impossible so rely on receiver dedupe; use an outbox for crash safety, sequence numbers for ordering, and test retry vs dead with a fake sender and clock.

**Takeaway:** Per-endpoint lanes round-robin, classify and retry, dead letters, receiver dedupe.
