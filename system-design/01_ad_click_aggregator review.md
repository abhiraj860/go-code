# Ad Click Aggregator — Review

## Key Takeaways to Remember

- **Kafka between capture and aggregation** decouples ingestion, absorbs spikes without loss, allows multiple consumers.
- **Dedup atomically with Redis `SET NX EX`**, backed by a Click DB unique constraint on (userId, adId).
- **Hot ads: salt keys (adId:suffix) + two-stage Flink aggregation**, re-keying by adId to merge shards.
- **Checkpointing ≠ watermarks**: checkpoints recover state; watermarks decide when windows close.
- **Lambda architecture**: Flink fast/approximate, Spark from S3 authoritative; reconcile overwrites Flink counts.
- **Pre-aggregate minute/hour/day tables** and stitch boundaries greedily for fast arbitrary-range queries (~500ms target).

## Key Takeaways

### Requirements

1. **Q:** What query latency should an ad click aggregator target?
   A: Around 500ms, not 2 seconds.

2. **Q:** Why is a 2-second query threshold wrong here?
   A: Advertisers pull reports often and expect near-instant results; 2s reflects a consumer-grade assumption.

### Core Entities

3. **Q:** What is an entity in system design?
   A: A data object the system stores and passes around; a noun mapping to a table or model.

4. **Q:** Why aren't "Redirection" or "Analytics Graph" entities?
   A: They describe what the system does or outputs, not what it stores.

5. **Q:** What quick test identifies an entity?
   A: Ask "would I store this in a database table?" If yes, likely an entity.

6. **Q:** Where do actions or produced results belong if not entities?
   A: In the API layer or the output section of the design.

### System Interface

7. **Q:** What is the only input to an ad click aggregator?
   A: Click events sent from clients or ad servers.

8. **Q:** What is the only output?
   A: Aggregated click metrics delivered to advertisers or dashboards.

9. **Q:** Are ad serving and URL redirection part of the aggregator boundary?
   A: No; they are separate systems that happen before the click event arrives.

10. **Q:** How should outputs be named in a design?
    A: By what the system produces ("aggregated click data"), not what users request ("analytics queries").

### Data Flow

11. **Q:** What should the validation step catch?
    A: Both duplicate clicks and fraudulent clicks, before they reach the data store.

12. **Q:** How can click deduplication be done?
    A: Use a Redis set to check whether a click ID was already seen.

13. **Q:** How can fraud detection flag anomalies?
    A: E.g., too many clicks from the same IP in a short window.

14. **Q:** What is the typical click tracking data flow?
    A: Serve ad → click capture → validate/dedupe → log to Kafka → aggregate stream → advertiser queries.

15. **Q:** Why put Kafka between click capture and aggregation?
    A: Decouples ingestion from processing, absorbs spikes without loss, allows multiple independent consumers.

### High Level Design

16. **Q:** Batch job runs every 5 minutes, reporting needs 1-minute granularity — what happens?
    A: You still get per-minute buckets, but data is always up to 5 minutes stale.

17. **Q:** How do you meet a 1-minute freshness requirement?
    A: Batch frequency ≤ granularity window, or switch to streaming (Kafka Streams or Flink).

18. **Q:** Why store placement/impression context with each click?
    A: Same ad appears in multiple placements/campaigns; context shows which placement drove the click.

19. **Q:** Which fields tie a click to where the ad was shown?
    A: placement_id or impression_id.

### Deep Dives

20. **Q:** After salting a hot key in Flink (ad_123_1, ad_123_2), what must you do?
    A: Strip suffix, re-key by original ad ID, tumbling-window sum shards per ad per minute.

21. **Q:** Does Flink checkpointing merge salted shard counts?
    A: No; checkpointing handles fault recovery, not the merging step.

22. **Q:** What does Flink checkpointing do?
    A: Saves Flink state to S3 so it recovers after a crash without double-counting.

23. **Q:** What do Flink watermarks do?
    A: Define how long Flink waits for out-of-order events before closing a window.

24. **Q:** What is "allowed lateness"?
    A: A configured duration (e.g., 30s) so late events still land in the correct time bucket.

25. **Q:** What happens to events arriving after allowed lateness?
    A: Dropped to a side output for Spark to handle.

26. **Q:** In the lambda architecture, what is the source of truth?
    A: Kafka events archived to S3.

27. **Q:** Flink vs Spark roles in the lambda architecture?
    A: Flink reads Kafka for fast, approximate real-time view; Spark reads S3 for accurate batch view.

28. **Q:** What does the reconciliation job do?
    A: Overwrites Flink's estimates in the OLAP DB with Spark's correct counts for completed windows.

29. **Q:** What Redis dedup TTL is used? (conflict)
    A: Takeaways say e.g. 24 hours; My Answers use a 10-day TTL.

30. **Q:** Why set a TTL on Redis dedup keys?
    A: To keep memory bounded.

31. **Q:** How do you handle two concurrent requests both missing Redis?
    A: Click DB unique constraint on (userId, adId) catches the race.

32. **Q:** What do you do when the unique constraint fires?
    A: Catch that specific error and silently drop the request as a confirmed duplicate.

33. **Q:** What happens after a successful Click DB insert?
    A: Backfill Redis so future clicks from that user never hit the database.

## My Answers

### High Level Design

34. **Q:** What does the Ad Placement Service do?
    A: Talks to the Ad Database to select ads based on the user or content viewed.

35. **Q:** Why does the Click Processor do a server-side redirect?
    A: Ensures clients can't redirect while avoiding click processing.

36. **Q:** What data points are stored per click in the simple design?
    A: eventId, adId, userId, and timestamp.

37. **Q:** What does the Analytics Service do?
    A: Pulls data from the database, crunches numbers, prepares aggregated data for advertisers.

### Deep Dives

38. **Q:** How do you handle 100k clicks/sec without dropping any?
    A: Add Kafka plus a worker pool between click processor and analytics database.

39. **Q:** How is Kafka partitioned for clicks?
    A: By adId, to distribute load across parallel consumers.

40. **Q:** Why do workers batch writes?
    A: For better database performance and to avoid overwhelming the analytics database.

41. **Q:** What guarantees does Kafka provide here?
    A: Millions of events/sec, ordering within partitions, persistence so lagging workers don't lose data.

42. **Q:** How does the system scale out with growing click volume?
    A: Add more partitions and workers.

43. **Q:** How do you handle a hot ad ID overloading one partition?
    A: Key-salting with composite key adId:randomSuffix plus two-stage aggregation.

44. **Q:** What salt range is used?
    A: Suffix 0 to N; N=10 for typical ads, up to N=100 for known hot ads.

45. **Q:** How are hot ads identified dynamically?
    A: A monitoring job updates a "hot ads registry" when an ad exceeds a threshold.

46. **Q:** What threshold flags an ad as hot?
    A: Say, 10,000 clicks per second.

47. **Q:** Why not salt every ad?
    A: Ads below threshold use plain adId partitioning to avoid unnecessary complexity.

48. **Q:** What does stage one of the two-stage Flink aggregation do?
    A: Aggregates clicks per salted shard over short windows (e.g., 1-second tumbling).

49. **Q:** What does stage two do?
    A: keyBy unsalted adId, combining partial aggregates from all shards into a per-ad count.

50. **Q:** How is salt range adjusted dynamically?
    A: Monitor Kafka partition lag and Flink task time; grow (e.g., 10→50) or shrink via config broadcast.

51. **Q:** Why reduce the salt range when traffic normalizes?
    A: To avoid unnecessary fan-out.

52. **Q:** How do you handle a viral ad spiking faster than detection?
    A: Adaptive backpressure; Kafka buffers the spike while auto-scaler adds Flink task slots.

53. **Q:** How is idempotent click tracking done for logged-in users?
    A: Redis stores userId:adId pairs; if present drop the click, else enqueue and record it.

54. **Q:** What is the trade-off of the 10-day Redis TTL?
    A: Same ad can be clicked again after 10 days; balances dedup accuracy with storage cost.

55. **Q:** Why does GET-then-SET fail for concurrent clicks?
    A: Both processors check Redis, both see no entry, both process the click.

56. **Q:** What Redis primitive fixes the race?
    A: Atomic SET NX with EX TTL (e.g., SET dedup:{userId}:{adId} 1 NX EX 864000).

57. **Q:** What does NX mean?
    A: Only set if the key does not exist.

58. **Q:** Why does SET NX guarantee only one winner?
    A: Redis serializes operations through its single-threaded event loop.

59. **Q:** What if Redis is unavailable for dedup?
    A: Publish to Kafka with "deduplication_pending" flag; downstream Flink dedupes against Click DB.

60. **Q:** What keys does the fallback Flink dedup use?
    A: Bid IDs or composite (userId, adId, time_bucket) keys.

61. **Q:** What is the final safety net against duplicates?
    A: Click DB unique constraint on (userId, adId).

62. **Q:** How are Redis failover or partial failures handled?
    A: Retry SET NX with exponential backoff before falling back to the at-least-once path.

63. **Q:** What dedup metrics are monitored?
    A: SET NX failures (legit duplicates) vs retry failures (system issues), alerting on anomalies.

64. **Q:** How do you get low latency for large time-range queries?
    A: Precompute aggregates into a separate metrics database at minute, hour, day windows.

65. **Q:** What two databases result from precomputation?
    A: A write-optimized raw click DB and a separate precomputed metrics DB.

66. **Q:** What is the downside of cron-based precomputation?
    A: New click data may take a while before it's queryable.

67. **Q:** What pre-aggregated tables are maintained?
    A: clicks_by_minute, clicks_by_hour, clicks_by_day, indexed by adId and window start.

68. **Q:** How is a "last 10 days from 14:37" query decomposed?
    A: Minutes for 14:00–14:37, hours for 00:00–14:00, days for prior 9 days.

69. **Q:** What algorithm picks granularities?
    A: Greedy "best-fit granularity": consume max days, fill boundary gaps with hours then minutes.

70. **Q:** How are segment queries executed?
    A: In parallel against each table, then results are summed.

71. **Q:** How is double counting avoided across granularity tables?
    A: Each table covers strictly non-overlapping windows.

72. **Q:** When are minutes rolled into hours, hours into days?
    A: When the hour/day completes (watermark-driven).

73. **Q:** How is the incomplete current minute handled?
    A: Include from real-time stream (Flink state or Redis) or exclude, per freshness needs.

74. **Q:** How is "last 73 hours" served?
    A: 3 daily rows plus 1 hourly row.

75. **Q:** How are repeated dashboard queries sped up?
    A: Query cache keyed by canonical time range.

76. **Q:** What causes hot write partitions?
    A: Queue and click DB partitioned by adId; popular ads overload some partitions.

77. **Q:** How are hot write partitions mitigated?
    A: Append random suffix to popular adIds ('adId:1'…'adId:10'), spreading across ten partitions.

78. **Q:** What structure do stage-one partial aggregates have?
    A: {adId, suffix, minute_start, partial_count}.

79. **Q:** When does stage two fire its window?
    A: Only when watermarks from all upstream stage-one tasks pass the minute boundary.

80. **Q:** How is stage-one state protected on failure?
    A: Checkpointed to RocksDB and replayed if a task fails.

81. **Q:** How do stage-two retries avoid double counting?
    A: UPSERT into Analytics DB keyed by (adId, minute_start).

82. **Q:** What provides end-to-end exactly-once?
    A: Kafka offsets in checkpoints, atomic state checkpoints, transactional sink writes.

83. **Q:** Do empty salted shards block window completion?
    A: No; watermarks advance with time, so empty shards don't block.

84. **Q:** How are aggregation discrepancies detected?
    A: Periodically compare sum of stage-one partials against stage-two finals.

85. **Q:** How do you get near real-time (<5s) advertiser queries?
    A: Kinesis for ingestion, Flink for stream processing, writing to query-optimized storage.

86. **Q:** Why is Flink suited for real-time click analytics?
    A: Supports event-time processing and windowed computations, stream-native low latency.

87. **Q:** What allowed-lateness setting is used for late events? (conflict)
    A: Takeaways: e.g. 30 seconds; My Answers: 5–10s watermark buffer plus allowedLateness 2 minutes.

88. **Q:** What happens to late events within allowed lateness?
    A: Windows re-emit updated counts, flowing downstream as corrections.

89. **Q:** How do clients know an aggregate was revised?
    A: API includes a "last_updated" timestamp on each aggregate.

90. **Q:** Where do events beyond allowed lateness go?
    A: Side output to a late_events table in S3, handled by Spark.

91. **Q:** How often does the Spark batch path run?
    A: Daily, or hourly for fresher correction cycles.

92. **Q:** Why is Spark the source of truth for historical data?
    A: Batch has no real-time constraints; it can wait for all events, including very late ones.

93. **Q:** Speed layer vs batch layer?
    A: Flink: fast, approximate for recent data; Spark: slower, authoritative for older data.

94. **Q:** What is the "trust gradient"?
    A: <1h trusted from Flink; 1–24h Flink flagged "may revise"; >24h from Spark.

95. **Q:** What view serves billing-grade accuracy?
    A: A "finalized" view showing only Spark-confirmed data, with at least 24-hour latency.
