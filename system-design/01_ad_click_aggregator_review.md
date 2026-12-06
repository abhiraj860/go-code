# Ad Click Aggregator - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Ad Click Aggregator</b></summary>

![Ad Click Aggregator design](../z_assets/designs/01_ad_click_aggregator/design.jpg)

</details>
<details>
<summary><b>Solution - Ad Click Aggregator</b></summary>

![Ad Click Aggregator solution](../z_assets/designs/01_ad_click_aggregator/solution.jpg)

**Diagram (full resolution):**

![Ad Click Aggregator solution diagram](../z_assets/designs/01_ad_click_aggregator/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What query latency should an ad click aggregator target?  
   Around 500ms, not 2 seconds.

2. Why is a 2-second query threshold wrong here?  
   Advertisers pull reports often and expect near-instant results; 2s reflects a consumer-grade assumption.

### Core Entities

3. What is an entity in system design?  
   A data object the system stores and passes around; a noun mapping to a table or model.

4. Why aren't "Redirection" or "Analytics Graph" entities?  
   They describe what the system does or outputs, not what it stores.

5. What quick test identifies an entity?  
   Ask "would I store this in a database table?" If yes, likely an entity.

6. Where do actions or produced results belong if not entities?  
   In the API layer or the output section of the design.

> **Key takeaway:** Target ~500ms query latency because advertisers expect near-instant reports; entities are nouns you would store in a table, while actions and outputs belong in the API or output sections.

### System Interface

7. What is the only input to an ad click aggregator?  
   Click events sent from clients or ad servers.

8. What is the only output?  
   Aggregated click metrics delivered to advertisers or dashboards.

9. Are ad serving and URL redirection part of the aggregator boundary?  
   No; they are separate systems that happen before the click event arrives.

10. How should outputs be named in a design?  
    By what the system produces ("aggregated click data"), not what users request ("analytics queries").

### Data Flow

11. What should the validation step catch?  
    Both duplicate clicks and fraudulent clicks, before they reach the data store.

12. How can click deduplication be done?  
    Use a Redis set to check whether a click ID was already seen.

13. How can fraud detection flag anomalies?  
    E.g., too many clicks from the same IP in a short window.

14. What is the typical click tracking data flow?  
    Serve ad → click capture → validate/dedupe → log to Kafka → aggregate stream → advertiser queries.

15. Why put Kafka between click capture and aggregation?  
    Decouples ingestion from processing, absorbs spikes without loss, allows multiple independent consumers.

> **Key takeaway:** Clicks in, aggregated metrics out (ad serving and redirects are outside the boundary); validate and dedupe (Redis set) plus fraud checks before storage, with Kafka decoupling capture from aggregation.

### High Level Design

16. Batch job runs every 5 minutes, reporting needs 1-minute granularity - what happens?  
    You still get per-minute buckets, but data is always up to 5 minutes stale.

17. How do you meet a 1-minute freshness requirement?  
    Batch frequency ≤ granularity window, or switch to streaming (Kafka Streams or Flink).

18. Why store placement/impression context with each click?  
    Same ad appears in multiple placements/campaigns; context shows which placement drove the click.

19. Which fields tie a click to where the ad was shown?  
    placement_id or impression_id.

### Deep Dives

> **Key takeaway:** Batch interval must be no longer than the freshness window or you must switch to streaming; store placement or impression ids so each click is tied to where the ad was shown.

20. After salting a hot key in Flink (ad_123_1, ad_123_2), what must you do?  
    Strip suffix, re-key by original ad ID, tumbling-window sum shards per ad per minute.

21. Does Flink checkpointing merge salted shard counts?  
    No; checkpointing handles fault recovery, not the merging step.

22. What does Flink checkpointing do?  
    Saves Flink state to S3 so it recovers after a crash without double-counting.

23. What do Flink watermarks do?  
    Define how long Flink waits for out-of-order events before closing a window.

24. What is "allowed lateness"?  
    A configured duration (e.g., 30s) so late events still land in the correct time bucket.

25. What happens to events arriving after allowed lateness?  
    Dropped to a side output for Spark to handle.

26. In the lambda architecture, what is the source of truth?  
    Kafka events archived to S3.

> **Key takeaway:** Salted hot keys need a second re-keyed aggregation step (checkpointing only gives crash recovery); watermarks and allowed lateness bound out-of-order events, later ones go to a side output, and Kafka archived to S3 is the source of truth.

27. Flink vs Spark roles in the lambda architecture?  
    Flink reads Kafka for fast, approximate real-time view; Spark reads S3 for accurate batch view.

28. What does the reconciliation job do?  
    Overwrites Flink's estimates in the OLAP DB with Spark's correct counts for completed windows.

29. What Redis dedup TTL is used? (conflict)  
    Takeaways say e.g. 24 hours; My Answers use a 10-day TTL.

30. Why set a TTL on Redis dedup keys?  
    To keep memory bounded.

31. How do you handle two concurrent requests both missing Redis?  
    Click DB unique constraint on (userId, adId) catches the race.

32. What do you do when the unique constraint fires?  
    Catch that specific error and silently drop the request as a confirmed duplicate.

33. What happens after a successful Click DB insert?  
    Backfill Redis so future clicks from that user never hit the database.

> **Key takeaway:** Lambda: Flink for fast approximate views, Spark for accurate batch that overwrites them; Redis dedup keys need a TTL, with a DB unique constraint on (userId, adId) catching races and Redis backfilled after insert.

## My Answers

### High Level Design

34. What does the Ad Placement Service do?  
    Talks to the Ad Database to select ads based on the user or content viewed.

35. Why does the Click Processor do a server-side redirect?  
    Ensures clients can't redirect while avoiding click processing.

36. What data points are stored per click in the simple design?  
    eventId, adId, userId, and timestamp.

37. What does the Analytics Service do?  
    Pulls data from the database, crunches numbers, prepares aggregated data for advertisers.

### Deep Dives

> **Key takeaway:** Simple design: Ad Placement Service picks ads, Click Processor redirects server-side so clicks can't be skipped, clicks store eventId/adId/userId/timestamp, and an Analytics Service aggregates for advertisers.

38. How do you handle 100k clicks/sec without dropping any?  
    Add Kafka plus a worker pool between click processor and analytics database.

39. How is Kafka partitioned for clicks?  
    By adId, to distribute load across parallel consumers.

40. Why do workers batch writes?  
    For better database performance and to avoid overwhelming the analytics database.

41. What guarantees does Kafka provide here?  
    Millions of events/sec, ordering within partitions, persistence so lagging workers don't lose data.

42. How does the system scale out with growing click volume?  
    Add more partitions and workers.

43. How do you handle a hot ad ID overloading one partition?  
    Key-salting with composite key adId:randomSuffix plus two-stage aggregation.

44. What salt range is used?  
    Suffix 0 to N; N=10 for typical ads, up to N=100 for known hot ads.

45. How are hot ads identified dynamically?  
    A monitoring job updates a "hot ads registry" when an ad exceeds a threshold.

46. What threshold flags an ad as hot?  
    Say, 10,000 clicks per second.

47. Why not salt every ad?  
    Ads below threshold use plain adId partitioning to avoid unnecessary complexity.

> **Key takeaway:** For 100k clicks/sec put Kafka (partitioned by adId) and batching workers in front of the DB and scale by adding partitions; handle hot ads by salting adId:suffix only for ads flagged hot by a monitoring registry.

48. What does stage one of the two-stage Flink aggregation do?  
    Aggregates clicks per salted shard over short windows (e.g., 1-second tumbling).

49. What does stage two do?  
    keyBy unsalted adId, combining partial aggregates from all shards into a per-ad count.

50. How is salt range adjusted dynamically?  
    Monitor Kafka partition lag and Flink task time; grow (e.g., 10→50) or shrink via config broadcast.

51. Why reduce the salt range when traffic normalizes?  
    To avoid unnecessary fan-out.

52. How do you handle a viral ad spiking faster than detection?  
    Adaptive backpressure; Kafka buffers the spike while auto-scaler adds Flink task slots.

53. How is idempotent click tracking done for logged-in users?  
    Redis stores userId:adId pairs; if present drop the click, else enqueue and record it.

54. What is the trade-off of the 10-day Redis TTL?  
    Same ad can be clicked again after 10 days; balances dedup accuracy with storage cost.

55. Why does GET-then-SET fail for concurrent clicks?  
    Both processors check Redis, both see no entry, both process the click.

56. What Redis primitive fixes the race?  
    Atomic SET NX with EX TTL (e.g., SET dedup:{userId}:{adId} 1 NX EX 864000).

57. What does NX mean?  
    Only set if the key does not exist.

> **Key takeaway:** Two-stage Flink aggregation (per salted shard, then per adId) with a salt range adjusted from lag metrics and backpressure absorbing viral spikes; dedupe logged-in clicks with atomic SET NX EX, never GET-then-SET.

58. Why does SET NX guarantee only one winner?  
    Redis serializes operations through its single-threaded event loop.

59. What if Redis is unavailable for dedup?  
    Publish to Kafka with "deduplication_pending" flag; downstream Flink dedupes against Click DB.

60. What keys does the fallback Flink dedup use?  
    Bid IDs or composite (userId, adId, time_bucket) keys.

61. What is the final safety net against duplicates?  
    Click DB unique constraint on (userId, adId).

62. How are Redis failover or partial failures handled?  
    Retry SET NX with exponential backoff before falling back to the at-least-once path.

63. What dedup metrics are monitored?  
    SET NX failures (legit duplicates) vs retry failures (system issues), alerting on anomalies.

64. How do you get low latency for large time-range queries?  
    Precompute aggregates into a separate metrics database at minute, hour, day windows.

65. What two databases result from precomputation?  
    A write-optimized raw click DB and a separate precomputed metrics DB.

66. What is the downside of cron-based precomputation?  
    New click data may take a while before it's queryable.

67. What pre-aggregated tables are maintained?  
    clicks_by_minute, clicks_by_hour, clicks_by_day, indexed by adId and window start.

> **Key takeaway:** SET NX wins because Redis is single-threaded; if Redis is down fall back to Kafka plus downstream Flink dedup with the DB unique constraint as the last net; precompute minute/hour/day tables in a separate metrics DB for fast large-range queries.

68. How is a "last 10 days from 14:37" query decomposed?  
    Minutes for 14:00–14:37, hours for 00:00–14:00, days for prior 9 days.

69. What algorithm picks granularities?  
    Greedy "best-fit granularity": consume max days, fill boundary gaps with hours then minutes.

70. How are segment queries executed?  
    In parallel against each table, then results are summed.

71. How is double counting avoided across granularity tables?  
    Each table covers strictly non-overlapping windows.

72. When are minutes rolled into hours, hours into days?  
    When the hour/day completes (watermark-driven).

73. How is the incomplete current minute handled?  
    Include from real-time stream (Flink state or Redis) or exclude, per freshness needs.

74. How is "last 73 hours" served?  
    3 daily rows plus 1 hourly row.

75. How are repeated dashboard queries sped up?  
    Query cache keyed by canonical time range.

76. What causes hot write partitions?  
    Queue and click DB partitioned by adId; popular ads overload some partitions.

77. How are hot write partitions mitigated?  
    Append random suffix to popular adIds ('adId:1'…'adId:10'), spreading across ten partitions.

> **Key takeaway:** Answer long ranges by greedily combining non-overlapping day, hour and minute rows in parallel, roll up on watermark completion, cache by canonical range, and spread hot write partitions with suffixes.

78. What structure do stage-one partial aggregates have?  
    {adId, suffix, minute_start, partial_count}.

79. When does stage two fire its window?  
    Only when watermarks from all upstream stage-one tasks pass the minute boundary.

80. How is stage-one state protected on failure?  
    Checkpointed to RocksDB and replayed if a task fails.

81. How do stage-two retries avoid double counting?  
    UPSERT into Analytics DB keyed by (adId, minute_start).

82. What provides end-to-end exactly-once?  
    Kafka offsets in checkpoints, atomic state checkpoints, transactional sink writes.

83. Do empty salted shards block window completion?  
    No; watermarks advance with time, so empty shards don't block.

84. How are aggregation discrepancies detected?  
    Periodically compare sum of stage-one partials against stage-two finals.

85. How do you get near real-time (<5s) advertiser queries?  
    Kinesis for ingestion, Flink for stream processing, writing to query-optimized storage.

86. Why is Flink suited for real-time click analytics?  
    Supports event-time processing and windowed computations, stream-native low latency.

87. What allowed-lateness setting is used for late events? (conflict)  
    Takeaways: e.g. 30 seconds; My Answers: 5–10s watermark buffer plus allowedLateness 2 minutes.

> **Key takeaway:** Stage two fires only when all upstream watermarks pass, state checkpoints to RocksDB, UPSERT by (adId, minute) prevents double counts, and exactly-once comes from offsets in checkpoints plus transactional sinks; Kinesis + Flink gives under-5s freshness.

88. What happens to late events within allowed lateness?  
    Windows re-emit updated counts, flowing downstream as corrections.

89. How do clients know an aggregate was revised?  
    API includes a "last_updated" timestamp on each aggregate.

90. Where do events beyond allowed lateness go?  
    Side output to a late_events table in S3, handled by Spark.

91. How often does the Spark batch path run?  
    Daily, or hourly for fresher correction cycles.

92. Why is Spark the source of truth for historical data?  
    Batch has no real-time constraints; it can wait for all events, including very late ones.

93. Speed layer vs batch layer?  
    Flink: fast, approximate for recent data; Spark: slower, authoritative for older data.

94. What is the "trust gradient"?  
    <1h trusted from Flink; 1–24h Flink flagged "may revise"; >24h from Spark.

95. What view serves billing-grade accuracy?  
    A "finalized" view showing only Spark-confirmed data, with at least 24-hour latency.

> **Key takeaway:** Late events within allowed lateness re-emit corrected counts with last_updated timestamps, later ones go to S3 for Spark; present a trust gradient (fresh Flink vs authoritative Spark) and a finalized view for billing.
