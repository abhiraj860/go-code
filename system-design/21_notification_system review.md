# Notification System — Review

## Key Takeaways to Remember

- **At-least-once + consumer dedup** is the standard reliability trade-off.
- **Transactional outbox**: exactly-once write + at-least-once publish + idempotent consume.
- **Priority isolation needs separate queues AND worker pools** (and provider sub-accounts).
- **Atomic claim with SET NX lease** before calling the provider; provider idempotency key as safety net.
- **Per-provider circuit breakers and concurrency limits**.
- **Suppress with reason, never silently drop**; ack only after storage write.

## Key Takeaways

### Requirements

1. **Q:** What throughput is 1M messages in 5 minutes?
   A: 1,000,000 / 300 seconds ≈ 3,300 requests per second.

2. **Q:** What does at-least-once delivery mean?
   A: Guaranteed to be sent but may arrive more than once.

3. **Q:** What pairs with at-least-once delivery?
   A: Consumer-side deduplication.

### Core Entities

4. **Q:** What is a NotificationIntent?
   A: The raw trigger before fan-out to users or devices.

5. **Q:** Why separate intent from delivery?
   A: Track what was requested vs actually sent, for debugging and analytics.

6. **Q:** What is a Template entity for?
   A: Reusable content with placeholders; supports languages and A/B testing copy.

7. **Q:** What does a Device entity store?
   A: Push tokens/endpoint identifiers; one user can have many devices.

### API

8. **Q:** Why is PUT /users/:id/preferences risky?
   A: Callers can swap the ID; derive identity from the auth token instead.

### High Level Design

9. **Q:** What does channel selection read from storage?
   A: User preferences and device tokens.

10. **Q:** Should the campaign scheduler send synchronously?
    A: No; it creates queued jobs processed asynchronously by workers.

11. **Q:** How should opted-out or quiet-hours notifications be handled?
    A: Mark suppressed with a reason, not silently dropped, for auditability.

12. **Q:** What must a campaign record store?
    A: Audience/targeting criteria, not just message content.

### Deep Dives

13. **Q:** When should a worker ack a queue message?
    A: Only after the result is safely written to storage.

14. **Q:** What happens if a worker acks too early?
    A: A crash loses the work permanently.

15. **Q:** Do separate queues alone give priority isolation?
    A: No; each queue also needs its own worker pool.

16. **Q:** What are the two dedup layers?
    A: Redis check before dispatch, and provider idempotency keys as the safety net.

17. **Q:** What does the provider idempotency key cover?
    A: The crash window after successful send but before recording the result.

18. **Q:** How should circuit breakers be applied?
    A: Per downstream provider independently, with per-provider concurrency limits.

19. **Q:** What goes wrong with shared worker capacity across providers?
    A: One slow provider consumes all workers, blocking healthy providers.

## My Answers

### High Level Design

20. **Q:** Which providers are named per channel?
    A: Twilio for SMS, SendGrid for email, FCM for push.

21. **Q:** What is recorded per notification?
    A: User ID, channel, message content, and delivery status.

22. **Q:** What does a scheduled campaign contain?
    A: Target audience, message template, channel, and delivery time.

23. **Q:** How are due campaigns triggered at HLD?
    A: Cron-driven job runner polls the Notifications DB.

24. **Q:** What campaign statuses are exposed?
    A: Pending, in progress, or complete.

25. **Q:** What preference data is stored?
    A: Channel opt-outs and quiet-hours window in user's local timezone.

26. **Q:** What two checks run before calling the provider?
    A: Channel opt-out and whether now is inside quiet hours.

27. **Q:** What can critical notifications bypass?
    A: Quiet hours, but not channel opt-outs.

### Deep Dives

28. **Q:** How is accepted work made durable?
    A: Persist PENDING, hand off to durable queue via transactional outbox.

29. **Q:** What happens on repeated failure?
    A: Exponential backoff, then dead-letter queue or quarantine.

30. **Q:** What two properties does queueing give?
    A: Bursts absorbed by queue depth; outages become backlog, not drops.

31. **Q:** What does the outbox transaction write?
    A: Notification row (PENDING) and outbox row with payload, queue, stable message ID.

32. **Q:** How does the relay avoid collisions?
    A: SELECT ... FOR UPDATE SKIP LOCKED LIMIT N.

33. **Q:** Polling relay vs CDC relay?
    A: CDC (e.g., Debezium tailing WAL) avoids polling, lower latency, more ops complexity.

34. **Q:** Is exactly-once publish achievable?
    A: No; it's at-least-once publish with stable ID plus idempotent consume.

35. **Q:** What queue features dedup republished messages?
    A: SQS FIFO deduplication ID, Kafka idempotent producer keys.

36. **Q:** How are OTPs kept within 5 seconds during promo surges?
    A: Separate critical and promotional queues with separate worker pools.

37. **Q:** What remains shared after splitting pools?
    A: Downstream provider rate limits.

38. **Q:** How is provider-level isolation achieved?
    A: Separate credentials: Twilio subaccounts, SendGrid subusers with independent limits.

39. **Q:** Why separate transactional and marketing email?
    A: Deliverability; they should never share IPs.

40. **Q:** What if a single provider account is unavoidable?
    A: Redis token bucket with ~30% headroom reserved for critical.

41. **Q:** What does adaptive concurrency do?
    A: Promo workers cut in-flight requests on 429s or rising latency.

42. **Q:** What dedup happens at ingestion?
    A: SET NX on caller-assigned stable ID; duplicates dropped before workers.

43. **Q:** What sent-state TTLs apply by type?
    A: ~10 min OTP, 1 hour transactional, 48 hours promotional.

44. **Q:** Why encode type in dedup keys?
    A: Prevent cross-type collisions sharing the same ID.

45. **Q:** What is the main dedup cache failure mode?
    A: Memory pressure evicting keys before TTL.

46. **Q:** Why do two workers race on dedup?
    A: Check, call provider, write cache are three separate steps.

47. **Q:** How is the claim made atomic?
    A: SET dedup:{id} {workerId}:{leaseExpiry} NX EX 30.

48. **Q:** What does the losing worker do?
    A: Treats it as duplicate, ACKs, exits without calling provider.

49. **Q:** When use a Lua script for dedup?
    A: Complex conditions like claim only if not already sent.

50. **Q:** How should the lease be sized?
    A: Roughly 2–3x p99 provider latency.

51. **Q:** How is a failing provider isolated?
    A: Per-provider client layer with circuit breaker, backoff, and failover.

52. **Q:** Limitation of provider failover?
    A: Backup must have capacity and support the same use case.
