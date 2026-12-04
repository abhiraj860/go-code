# Metrics Monitoring Platform - Datadog — Review

## Key Takeaways to Remember

- **Agents batch at the edge into partitioned Kafka**; TSDB, not Postgres, for 5M writes/sec.
- **Separate read and write paths**.
- **Rollups + stability-boundary caching** keep long-range dashboards fast.
- **Flink with in-memory windows for critical real-time alerts**; polling for the rest.
- **Broadcast state** pushes rule updates to all operators without restart.
- **Cardinality caps enforced atomically** (INCR/Lua), never read-then-write.

## Key Takeaways

### Requirements

1. **Q:** Why is eventual consistency fine for dashboards?
   A: Users tolerate slight staleness for faster reads, enabling replicas and caches.

2. **Q:** What latency targets are given?
   A: 2 seconds for dashboard queries; under 1 minute for alert evaluation.

### Core Entities

3. **Q:** What is a Series?
   A: Metric name plus its Labels tracked over time.

4. **Q:** What are Labels?
   A: Key-value pairs adding dimensions for filtering and grouping.

5. **Q:** Why are Alert Rules first-class entities?
   A: Users configure, update, and audit them independently of metrics.

### API

6. **Q:** Why define response bodies for every endpoint?
   A: Callers know what to expect on success and failure.

7. **Q:** What should a query endpoint return?
   A: A structured list of timestamp-value pairs.

8. **Q:** How are large query results handled?
   A: Pagination with page size limit and cursor.

9. **Q:** How should alert rule creation be named?
   A: POST /alerts/rules, nesting under the alerts domain.

### High Level Design

10. **Q:** How does Kafka enable high-throughput ingestion?
    A: Topic partitioning; each partition consumed independently to scale consumers.

11. **Q:** Why a Time Series DB over Postgres?
    A: Append-only writes, compression, time indexing; Postgres falls over at 5M writes/sec.

12. **Q:** Name time-series databases.
    A: InfluxDB, VictoriaMetrics, TimescaleDB.

13. **Q:** Why separate read and write paths?
    A: Ingestion and dashboard queries have different resource profiles; scale independently.

14. **Q:** How often does the polling Alert Service query? (conflict)
    A: Takeaways: every 30 seconds; My Answers: latency "up to 60 seconds".

15. **Q:** Why store rules in a separate Alert DB?
    A: Keeps the Alert Service stateless and independently scalable.

### Deep Dives

16. **Q:** How does Flink evaluate "cpu > 90% for 5 minutes"?
    A: In-memory rolling window per series updated per event; no DB round-trip.

17. **Q:** How are cardinality cap races prevented? (conflict)
    A: Takeaways: Redis INCR/HINCRBY; My Answers: Lua script with SISMEMBER, cap check, add.

18. **Q:** What goes wrong with read-then-write cap checks?
    A: Two instances both read 99/100 and both accept, exceeding the cap.

19. **Q:** How are critical alerts protected after a Flink outage? (conflict)
    A: Takeaways: two Flink jobs, separate consumer groups; My Answers: priority topic plus parallel backfill consumer.

20. **Q:** How do updated rules reach Flink without restart? (conflict)
    A: Takeaways: CDC from Alert DB to Kafka; My Answers: API writes Postgres then publishes event.

21. **Q:** What is a broadcast stream?
    A: Distributes the updated rule set to all parallel operator instances simultaneously.

22. **Q:** How are rules restored after a Flink crash? (conflict)
    A: Takeaways: checkpoint snapshots rules with window buffers; My Answers: load active rules from Postgres first.

## My Answers

### High Level Design

23. **Q:** How do 500k servers send 5M metrics/sec?
    A: Local collector agents buffer and batch-flush, cutting to ~50k requests/sec.

24. **Q:** What does Kafka provide for ingestion?
    A: Durability, backpressure handling, and parallelism.

25. **Q:** What does the Query Service do?
    A: Accepts PromQL-like DSL, translates to storage queries, formats for dashboards.

26. **Q:** How do read and write characteristics differ?
    A: Queries sporadic and expensive; writes constant and must never drop.

27. **Q:** How are alert rules evaluated initially?
    A: Alert Evaluator polls rules from Postgres, queries TSDB, emits events on breach.

### Deep Dives

28. **Q:** What rollup retention tiers are used?
    A: Raw 10s for 2 days, 1-min for 2 weeks, 1-hour for 90 days.

29. **Q:** How many points for a 30-day query with hourly rollups?
    A: 720 per series instead of 259,200 raw points.

30. **Q:** Why cache dashboard queries in Redis?
    A: Queries 10 seconds apart overlap heavily.

31. **Q:** What is query splitting?
    A: Recent 2 hours from DB for freshness; historical from cache.

32. **Q:** What is the stability boundary?
    A: ~15 minutes behind now; older data treated immutable for caching.

33. **Q:** How are stable vs volatile ranges cached?
    A: Stable: long TTL (1 hour+); volatile tail fetched fresh, merged.

34. **Q:** What is the cache key pattern?
    A: query:{query_hash}:{start_time}:{end_time_rounded_down}.

35. **Q:** Why round end_time down?
    A: Queries in the same rounded window hit the same cache entry.

36. **Q:** How are volatile-window entries refreshed?
    A: Short TTL (say 30 seconds), no proactive invalidation.

37. **Q:** How is very late backfill data handled?
    A: Invalidation event on Redis pub/sub expires matching keys.

38. **Q:** Why can't polling achieve real-time alerts?
    A: It's fundamentally bound by the evaluation interval.

39. **Q:** How does Flink fit in?
    A: Second Kafka consumer maintaining windowed state; rules compiled into operators.

40. **Q:** Do all alerts go through Flink?
    A: No; only critical ones; others stay on polling to save resources.

41. **Q:** What is the rule change topic called?
    A: alert_rule_changes, connected via BroadcastStream API.

42. **Q:** What happens to window state on rule updates?
    A: Preserve for threshold/duration changes; new state if query expression changes.

43. **Q:** How are rule changes applied during backlog?
    A: Event-time semantics with an effective_from timestamp per rule change.

44. **Q:** How is ingestion made highly available?
    A: Agents buffer and retry, Kafka replicated across AZs, idempotent writes.

45. **Q:** How is alerting made highly available?
    A: Checkpointed state, alert events to Kafka first, notification retries and failover.

46. **Q:** What is the HA principle?
    A: Degrade freshness, not correctness; never lose in-flight data.

47. **Q:** Should the monitoring system monitor itself?
    A: No; use a separate watchdog.

48. **Q:** What share of traffic goes to critical_metrics?
    A: Typically 1–5%.

49. **Q:** When does freshness-first consumption kick in?
    A: When lag exceeds, say, 5 minutes.

50. **Q:** What is the alert circuit breaker?
    A: If critical lag exceeds ~30s, agents fire critical alerts directly, bypassing Kafka.

51. **Q:** Why use compaction on the critical topic?
    A: For state-based alerts only latest state matters; skip ahead.

52. **Q:** How overprovisioned are critical consumers?
    A: Say, 5x steady-state load.

53. **Q:** What causes cardinality explosion?
    A: Every unique metric name + label combination creates a new series.

54. **Q:** What enforces cardinality at ingestion?
    A: Postgres policy store (allowed labels, max series) plus Redis tracker.

55. **Q:** What happens over the cap?
    A: Drop and increment dropped_metrics, which triggers an alert.

56. **Q:** Trade-off of cardinality policies?
    A: Too strict loses data; too loose fails to prevent explosion.

57. **Q:** How are Redis calls avoided for known series?
    A: Local cache of recent series IDs with ~60s TTL.

58. **Q:** How are policies cached?
    A: Longer TTLs, reloaded via pub/sub on admin updates.

59. **Q:** What if new series flood Redis?
    A: Local per-instance rate limiting drops them pre-emptively and alerts.

60. **Q:** How is Redis cardinality state recoverable?
    A: Periodic reconciliation with the Postgres Policy DB.
