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

## Classes

13. Core classes?  
   Event, Endpoint, PayloadSigner, sender, classifier, RetryPolicy, Delivery, queue, service, pool.

14. Deliveries per event?  
   One per subscribed endpoint.

## Methods

15. publish?  
   One job per endpoint's own lane.

16. deliver_next?  
   Next non-empty lane round-robin; send front job.

17. Failure with attempts left?  
   Back of its lane.

18. Out of attempts?  
   Added to dead_letters.

19. Receiver.receive?  
   Processes each event id only once.

## Patterns and Principles

20. Which patterns?  
   Pub-Sub fan-out, queue + workers, Circuit Breaker.

## Concurrency

21. Per-endpoint limit?  
   Worker limit per endpoint lane.

## Extensibility

22. Extension: event-type subscriptions-how?  
   subscribe(endpoint, types); publish_event fans out.

23. Fan-out order?  
   Subscription order.

24. publish still works?  
   Yes, for direct sends.

## Trade-offs and Failures

25. Why round-robin lanes?  
   One bad customer can't starve others.

26. Exactly once?  
   No; at least once plus receiver dedupe.

27. Crash safety?  
   Outbox: write delivery in same DB transaction.

**Takeaway:** Per-endpoint lanes round-robin, classify and retry, dead letters, receiver dedupe.
