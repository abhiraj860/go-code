# Notification System - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Solution - Notification System</b></summary>

![Notification System solution](../z_assets/designs/21_notification_system/solution.jpg)

**Diagram (full resolution):**

![Notification System solution diagram](../z_assets/designs/21_notification_system/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What throughput is 1M messages in 5 minutes?  
   1,000,000 / 300 seconds ≈ 3,300 requests per second.

2. What does at-least-once delivery mean?  
   Guaranteed to be sent but may arrive more than once.

3. What pairs with at-least-once delivery?  
   Consumer-side deduplication.

### Core Entities

4. What is a NotificationIntent?  
   The raw trigger before fan-out to users or devices.

5. Why separate intent from delivery?  
   Track what was requested vs actually sent, for debugging and analytics.

6. What is a Template entity for?  
   Reusable content with placeholders; supports languages and A/B testing copy.

7. What does a Device entity store?  
   Push tokens/endpoint identifiers; one user can have many devices.

> **Key takeaway:** Do the throughput math (1M in 5 min ≈ 3,300 rps); at-least-once delivery needs consumer dedup; separate NotificationIntent from deliveries, and model Templates and per-user Devices.

### API

8. Why is PUT /users/:id/preferences risky?  
   Callers can swap the ID; derive identity from the auth token instead.

### High Level Design

9. What does channel selection read from storage?  
   User preferences and device tokens.

10. Should the campaign scheduler send synchronously?  
    No; it creates queued jobs processed asynchronously by workers.

11. How should opted-out or quiet-hours notifications be handled?  
    Mark suppressed with a reason, not silently dropped, for auditability.

12. What must a campaign record store?  
    Audience/targeting criteria, not just message content.

### Deep Dives

13. When should a worker ack a queue message?  
    Only after the result is safely written to storage.

14. What happens if a worker acks too early?  
    A crash loses the work permanently.

15. Do separate queues alone give priority isolation?  
    No; each queue also needs its own worker pool.

16. What are the two dedup layers?  
    Redis check before dispatch, and provider idempotency keys as the safety net.

17. What does the provider idempotency key cover?  
    The crash window after successful send but before recording the result.

18. How should circuit breakers be applied?  
    Per downstream provider independently, with per-provider concurrency limits.

19. What goes wrong with shared worker capacity across providers?  
    One slow provider consumes all workers, blocking healthy providers.

> **Key takeaway:** Derive identity from the token, schedule campaigns as async jobs, record suppressions with a reason, ack only after results are stored, give each priority queue its own worker pool, dedup in Redis plus provider idempotency keys, and apply circuit breakers and concurrency limits per provider.

## My Answers

### High Level Design

20. Which providers are named per channel?  
    Twilio for SMS, SendGrid for email, FCM for push.

21. What is recorded per notification?  
    User ID, channel, message content, and delivery status.

22. What does a scheduled campaign contain?  
    Target audience, message template, channel, and delivery time.

23. How are due campaigns triggered at HLD?  
    Cron-driven job runner polls the Notifications DB.

24. What campaign statuses are exposed?  
    Pending, in progress, or complete.

25. What preference data is stored?  
    Channel opt-outs and quiet-hours window in user's local timezone.

26. What two checks run before calling the provider?  
    Channel opt-out and whether now is inside quiet hours.

27. What can critical notifications bypass?  
    Quiet hours, but not channel opt-outs.

> **Key takeaway:** Use per-channel providers (Twilio, SendGrid, FCM), record per-notification status, trigger scheduled campaigns from a cron poller, store opt-outs and local quiet hours, and let critical messages bypass quiet hours but never opt-outs.

### Deep Dives

28. How is accepted work made durable?  
    Persist PENDING, hand off to durable queue via transactional outbox.

29. What happens on repeated failure?  
    Exponential backoff, then dead-letter queue or quarantine.

30. What two properties does queueing give?  
    Bursts absorbed by queue depth; outages become backlog, not drops.

31. What does the outbox transaction write?  
    Notification row (PENDING) and outbox row with payload, queue, stable message ID.

32. How does the relay avoid collisions?  
    SELECT ... FOR UPDATE SKIP LOCKED LIMIT N.

33. Polling relay vs CDC relay?  
    CDC (e.g., Debezium tailing WAL) avoids polling, lower latency, more ops complexity.

34. Is exactly-once publish achievable?  
    No; it's at-least-once publish with stable ID plus idempotent consume.

35. What queue features dedup republished messages?  
    SQS FIFO deduplication ID, Kafka idempotent producer keys.

36. How are OTPs kept within 5 seconds during promo surges?  
    Separate critical and promotional queues with separate worker pools.

> **Key takeaway:** Persist PENDING and publish via a transactional outbox (relay with SKIP LOCKED or CDC), retry with backoff then DLQ; queues turn bursts and outages into backlog; publish is at-least-once with stable ids and idempotent consumers; separate critical and promo queues and pools for OTP SLAs.

37. What remains shared after splitting pools?  
    Downstream provider rate limits.

38. How is provider-level isolation achieved?  
    Separate credentials: Twilio subaccounts, SendGrid subusers with independent limits.

39. Why separate transactional and marketing email?  
    Deliverability; they should never share IPs.

40. What if a single provider account is unavoidable?  
    Redis token bucket with ~30% headroom reserved for critical.

41. What does adaptive concurrency do?  
    Promo workers cut in-flight requests on 429s or rising latency.

42. What dedup happens at ingestion?  
    SET NX on caller-assigned stable ID; duplicates dropped before workers.

43. What sent-state TTLs apply by type?  
    ~10 min OTP, 1 hour transactional, 48 hours promotional.

44. Why encode type in dedup keys?  
    Prevent cross-type collisions sharing the same ID.

45. What is the main dedup cache failure mode?  
    Memory pressure evicting keys before TTL.

> **Key takeaway:** Isolate providers with separate credentials or subaccounts, never share IPs between transactional and marketing email, reserve token-bucket headroom for critical traffic, adapt promo concurrency on 429s, and dedup at ingestion with type-scoped SET NX keys and type-based TTLs (watch eviction).

46. Why do two workers race on dedup?  
    Check, call provider, write cache are three separate steps.

47. How is the claim made atomic?  
    SET dedup:{id} {workerId}:{leaseExpiry} NX EX 30.

48. What does the losing worker do?  
    Treats it as duplicate, ACKs, exits without calling provider.

49. When use a Lua script for dedup?  
    Complex conditions like claim only if not already sent.

50. How should the lease be sized?  
    Roughly 2–3x p99 provider latency.

51. How is a failing provider isolated?  
    Per-provider client layer with circuit breaker, backoff, and failover.

52. Limitation of provider failover?  
    Backup must have capacity and support the same use case.

> **Key takeaway:** Make the dedup claim atomic with SET NX EX lease (or Lua for complex conditions) sized at 2-3x p99 latency so losers ack and exit; isolate failing providers with breakers and failover, which only works if the backup has capacity.
