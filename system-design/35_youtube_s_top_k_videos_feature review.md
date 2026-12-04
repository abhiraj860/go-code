# YouTube's Top K Videos Feature — Review

## Key Takeaways to Remember

- **Clarify precise vs approximate counts first**—it changes the whole design.
- **70B views/day ≈ 800k events/sec** → Kafka partitioned by videoId + Flink.
- **Aggregate keys include the window** (videoId, windowType, windowStart).
- **Precompute top-K into Redis** for tens-of-ms reads.
- **Approximate: Count-Min Sketch + oversized min-heap** with a safety margin.
- **Sliding windows need per-minute buckets**; late corrections cascade up all levels.

## Key Takeaways

### Requirements

1. **Q:** What is the critical design fork for view counting?
   A: Precise counts vs approximate counts.

2. **Q:** What do precise vs approximate counts require?
   A: Precise: distributed counter or DB; approximate: probabilistic structures like HyperLogLog.

3. **Q:** What does a 1-minute freshness requirement rule out?
   A: Hourly batch jobs; points to Flink or Kafka Streams.

4. **Q:** What peak throughput does 70B views/day imply?
   A: Roughly 800k events per second.

5. **Q:** Why put Kafka in front of storage at that scale?
   A: A single DB can't ingest raw writes; Kafka absorbs spikes and decouples.

### Core Entities

6. **Q:** Why ViewEvent instead of a generic Views entity?
   A: Per-view timestamps enable time-scoped counts and leaderboards.

### API

7. **Q:** Why use GET for top-K queries?
   A: Signals safe and idempotent; retryable and cacheable.

8. **Q:** Procedural or noun-based path?
   A: Noun-based like /videos/top or /views/top-k, not /query/top-k.

9. **Q:** What window values must be enumerated?
   A: 'hour', 'day', 'month', and 'all'.

10. **Q:** Why cross-check requirements against parameters?
    A: E.g., missing 'all' breaks the all-time requirement.

### High Level Design

11. **Q:** What should an aggregate record key include?
    A: The window: (videoId, windowType, windowStart, count).

12. **Q:** Sorted index at read vs precomputed top-K on write?
    A: Index: simpler but slower at scale; precompute: faster reads, more write complexity.

13. **Q:** Why name a store 'aggregate view counts'?
    A: Signals derived counters, not raw event logs.

### Deep Dives

14. **Q:** What actually fans out work across Kafka consumers?
    A: Topic partitioning (e.g., by videoId).

15. **Q:** Does Count Min Sketch track top-ranked items?
    A: No; pair it with a min-heap of top K candidates.

16. **Q:** How are CMS false positives near the cutoff reduced?
    A: Admit only if estimate beats K-th by a safety margin.

17. **Q:** How oversized should the heap be? (conflict)
    A: Takeaways: 2K or 5K; My Answers: 2K or 3K.

18. **Q:** What does an exact sliding window require?
    A: Per-minute buckets to subtract the expiring bucket.

19. **Q:** How is sliding window state held in Flink?
    A: MapState keyed by videoId mapping minute timestamp to count delta.

20. **Q:** Checkpoint vs Kafka replay for recovery?
    A: Checkpointed state is fast recovery; Kafka replay is a slow last resort.

21. **Q:** How must late-event corrections propagate?
    A: As cascading deltas through hour, day, month, all-time.

## My Answers

### High Level Design

22. **Q:** What is the initial HLD?
    A: Consumer reads Kafka firehose into Postgres; separate service queries and returns.

23. **Q:** At what grain are views stored? (conflict)
    A: Same answer says minute grains, then hourly grain.

### Deep Dives

24. **Q:** How is ingestion scaled to 800k events/sec?
    A: Kafka by videoId, Flink per partition, in-memory minute buckets, batched sharded flushes.

25. **Q:** What tables hold window aggregates?
    A: video_views_minute, video_views_hour, video_views_day.

26. **Q:** How are hours rolled up?
    A: UPSERT ... ON CONFLICT DO UPDATE SET count = count + EXCLUDED.count.

27. **Q:** When is a minute rolled into an hour?
    A: When the watermark passes the minute boundary.

28. **Q:** Trade-off of cascading materialization?
    A: Write amplification, acceptable because writes are batched.

29. **Q:** How is the in-progress hour answered?
    A: Combine complete hours with in-progress minutes.

30. **Q:** What allowed lateness is configured?
    A: Say, 5 minutes.

31. **Q:** Where do truly late events go?
    A: Side output to late_events table; correction job every ~10 minutes.

32. **Q:** How is double counting prevented?
    A: Unique event_id checked in Redis-with-TTL or Bloom filter dedup store.

33. **Q:** How long is the dedup TTL?
    A: Longer than max lateness, say 24 hours.

34. **Q:** Why keep a raw event log in S3?
    A: To recompute any window from scratch for audit.

35. **Q:** How are tens-of-ms top-K reads achieved?
    A: Precompute every minute into Redis top-k:{window}:{k}.

36. **Q:** How is the system simplified for approximate rankings?
    A: Count-Min Sketch per window plus bounded candidate heap.

37. **Q:** What CMS dimensions are suggested?
    A: 5 hash functions × 10,000 buckets.

38. **Q:** What hysteresis margin is used?
    A: ~10% to admit and to evict.

39. **Q:** Why hysteresis?
    A: Prevents videos flapping in and out due to CMS noise.

40. **Q:** How are heap updates kept cheap?
    A: Sample every Nth event or batch ~100ms; CMS updated every event.

41. **Q:** How is a sliding window maintained?
    A: Add newest minute bucket, subtract the aged-out one.

42. **Q:** What Flink state supports exact subtraction?
    A: MapState of minute counts plus ValueState running sum.

43. **Q:** How are buckets expired?
    A: ProcessFunction timers N minutes ahead subtract and remove the bucket.

44. **Q:** How are timers recovered after failure?
    A: Checkpointed; fire immediately once watermark passes scheduled time.

45. **Q:** How often are checkpoints taken?
    A: Say, every 30 seconds, to S3.

46. **Q:** How is unbounded state prevented?
    A: Flink state TTL, e.g., 24 hours untouched.
