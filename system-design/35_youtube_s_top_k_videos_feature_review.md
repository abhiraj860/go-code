# YouTube's Top K Videos Feature - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - YouTube Top K</b></summary>

![YouTube Top K design](../z_assets/designs/35_youtube_s_top_k_videos_feature/design.jpg)

</details>
<details>
<summary><b>Solution - YouTube Top K</b></summary>

![YouTube Top K solution](../z_assets/designs/35_youtube_s_top_k_videos_feature/solution.jpg)

**Diagram (full resolution):**

![YouTube Top K solution diagram](../z_assets/designs/35_youtube_s_top_k_videos_feature/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What is the critical design fork for view counting?  
   Precise counts vs approximate counts.

2. What do precise vs approximate counts require?  
   Precise: distributed counter or DB; approximate: probabilistic structures like HyperLogLog.

3. What does a 1-minute freshness requirement rule out?  
   Hourly batch jobs; points to Flink or Kafka Streams.

4. What peak throughput does 70B views/day imply?  
   Roughly 800k events per second.

5. Why put Kafka in front of storage at that scale?  
   A single DB can't ingest raw writes; Kafka absorbs spikes and decouples.

### Core Entities

6. Why ViewEvent instead of a generic Views entity?  
   Per-view timestamps enable time-scoped counts and leaderboards.

> **Key takeaway:** The key fork is precise vs approximate counts (counters vs probabilistic structures); 1-minute freshness rules out batch and points to Flink/Kafka Streams; 70B views/day ≈ 800k events/s needs Kafka in front; model per-view ViewEvents for time-scoped counts.

### API

7. Why use GET for top-K queries?  
   Signals safe and idempotent; retryable and cacheable.

8. Procedural or noun-based path?  
   Noun-based like /videos/top or /views/top-k, not /query/top-k.

9. What window values must be enumerated?  
   'hour', 'day', 'month', and 'all'.

10. Why cross-check requirements against parameters?  
    E.g., missing 'all' breaks the all-time requirement.

### High Level Design

11. What should an aggregate record key include?  
    The window: (videoId, windowType, windowStart, count).

12. Sorted index at read vs precomputed top-K on write?  
    Index: simpler but slower at scale; precompute: faster reads, more write complexity.

13. Why name a store 'aggregate view counts'?  
    Signals derived counters, not raw event logs.

> **Key takeaway:** Use GET with noun paths, enumerate windows (hour, day, month, all) and cross-check params against requirements, key aggregates by (videoId, window, start), and weigh a sorted index at read vs precomputed top-K on write.

### Deep Dives

14. What actually fans out work across Kafka consumers?  
    Topic partitioning (e.g., by videoId).

15. Does Count Min Sketch track top-ranked items?  
    No; pair it with a min-heap of top K candidates.

16. How are CMS false positives near the cutoff reduced?  
    Admit only if estimate beats K-th by a safety margin.

17. How oversized should the heap be? (conflict)  
    Takeaways: 2K or 5K; My Answers: 2K or 3K.

18. What does an exact sliding window require?  
    Per-minute buckets to subtract the expiring bucket.

19. How is sliding window state held in Flink?  
    MapState keyed by videoId mapping minute timestamp to count delta.

20. Checkpoint vs Kafka replay for recovery?  
    Checkpointed state is fast recovery; Kafka replay is a slow last resort.

21. How must late-event corrections propagate?  
    As cascading deltas through hour, day, month, all-time.

> **Key takeaway:** Kafka partitioning fans out work; Count-Min Sketch only estimates so pair it with an oversized min-heap and admission margin; exact sliding windows need per-minute buckets in Flink MapState; recover from checkpoints before Kafka replay; cascade late corrections through every window.

## My Answers

### High Level Design

22. What is the initial HLD?  
    Consumer reads Kafka firehose into Postgres; separate service queries and returns.

23. At what grain are views stored? (conflict)  
    Same answer says minute grains, then hourly grain.

### Deep Dives

24. How is ingestion scaled to 800k events/sec?  
    Kafka by videoId, Flink per partition, in-memory minute buckets, batched sharded flushes.

25. What tables hold window aggregates?  
    video_views_minute, video_views_hour, video_views_day.

26. How are hours rolled up?  
    UPSERT ... ON CONFLICT DO UPDATE SET count = count + EXCLUDED.count.

27. When is a minute rolled into an hour?  
    When the watermark passes the minute boundary.

28. Trade-off of cascading materialization?  
    Write amplification, acceptable because writes are batched.

29. How is the in-progress hour answered?  
    Combine complete hours with in-progress minutes.

30. What allowed lateness is configured?  
    Say, 5 minutes.

31. Where do truly late events go?  
    Side output to late_events table; correction job every ~10 minutes.

> **Key takeaway:** Scale ingestion with Kafka by videoId and Flink in-memory minute buckets flushed in batches into minute/hour/day tables via additive UPSERTs rolled up on watermarks; answer in-progress hours from minutes, allow ~5 min lateness and correct later events from a side output.

32. How is double counting prevented?  
    Unique event_id checked in Redis-with-TTL or Bloom filter dedup store.

33. How long is the dedup TTL?  
    Longer than max lateness, say 24 hours.

34. Why keep a raw event log in S3?  
    To recompute any window from scratch for audit.

35. How are tens-of-ms top-K reads achieved?  
    Precompute every minute into Redis top-k:{window}:{k}.

36. How is the system simplified for approximate rankings?  
    Count-Min Sketch per window plus bounded candidate heap.

37. What CMS dimensions are suggested?  
    5 hash functions × 10,000 buckets.

38. What hysteresis margin is used?  
    ~10% to admit and to evict.

39. Why hysteresis?  
    Prevents videos flapping in and out due to CMS noise.

> **Key takeaway:** Dedupe by event_id in Redis or a Bloom filter with TTL beyond max lateness, keep raw events in S3 for audits, precompute top-K into Redis every minute, or approximate with a CMS (5×10,000) plus bounded heap and ~10% hysteresis to stop flapping.

40. How are heap updates kept cheap?  
    Sample every Nth event or batch ~100ms; CMS updated every event.

41. How is a sliding window maintained?  
    Add newest minute bucket, subtract the aged-out one.

42. What Flink state supports exact subtraction?  
    MapState of minute counts plus ValueState running sum.

43. How are buckets expired?  
    ProcessFunction timers N minutes ahead subtract and remove the bucket.

44. How are timers recovered after failure?  
    Checkpointed; fire immediately once watermark passes scheduled time.

45. How often are checkpoints taken?  
    Say, every 30 seconds, to S3.

46. How is unbounded state prevented?  
    Flink state TTL, e.g., 24 hours untouched.

> **Key takeaway:** Keep heap updates cheap by sampling or batching while updating the CMS every event; slide windows by adding the newest minute and subtracting the expired one using timers, checkpoint every ~30s to S3, and bound state with Flink TTL.
