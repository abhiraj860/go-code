# Metrics Monitoring Platform - Datadog - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Metrics Monitoring</b></summary>

![Metrics Monitoring design](../z_assets/designs/19_metrics_monitoring_platform_datadog/design.jpg)

</details>
<details>
<summary><b>Solution - Metrics Monitoring</b></summary>

![Metrics Monitoring solution](../z_assets/designs/19_metrics_monitoring_platform_datadog/solution.jpg)

**Diagram (full resolution):**

![Metrics Monitoring solution diagram](../z_assets/designs/19_metrics_monitoring_platform_datadog/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Why is eventual consistency fine for dashboards?  
   Users tolerate slight staleness for faster reads, enabling replicas and caches.

2. What latency targets are given?  
   2 seconds for dashboard queries; under 1 minute for alert evaluation.

### Core Entities

3. What is a Series?  
   Metric name plus its Labels tracked over time.

4. What are Labels?  
   Key-value pairs adding dimensions for filtering and grouping.

5. Why are Alert Rules first-class entities?  
   Users configure, update, and audit them independently of metrics.

### API

6. Why define response bodies for every endpoint?  
   Callers know what to expect on success and failure.

7. What should a query endpoint return?  
   A structured list of timestamp-value pairs.

8. How are large query results handled?  
   Pagination with page size limit and cursor.

9. How should alert rule creation be named?  
   POST /alerts/rules, nesting under the alerts domain.

> **Key takeaway:** Dashboards tolerate eventual consistency (2s queries, alerts under 1 min); a Series is metric name + labels, alert rules are first-class; define response bodies, paginate large results and nest routes like POST /alerts/rules.

### High Level Design

10. How does Kafka enable high-throughput ingestion?  
    Topic partitioning; each partition consumed independently to scale consumers.

11. Why a Time Series DB over Postgres?  
    Append-only writes, compression, time indexing; Postgres falls over at 5M writes/sec.

12. Name time-series databases.  
    InfluxDB, VictoriaMetrics, TimescaleDB.

13. Why separate read and write paths?  
    Ingestion and dashboard queries have different resource profiles; scale independently.

14. How often does the polling Alert Service query? (conflict)  
    Takeaways: every 30 seconds; My Answers: latency "up to 60 seconds".

15. Why store rules in a separate Alert DB?  
    Keeps the Alert Service stateless and independently scalable.

> **Key takeaway:** Partitioned Kafka scales ingestion, a time-series DB (InfluxDB, VictoriaMetrics, TimescaleDB) beats Postgres for append-heavy writes, read and write paths scale separately, and a stateless polling Alert Service reads rules from its own DB.

### Deep Dives

16. How does Flink evaluate "cpu > 90% for 5 minutes"?  
    In-memory rolling window per series updated per event; no DB round-trip.

17. How are cardinality cap races prevented? (conflict)  
    Takeaways: Redis INCR/HINCRBY; My Answers: Lua script with SISMEMBER, cap check, add.

18. What goes wrong with read-then-write cap checks?  
    Two instances both read 99/100 and both accept, exceeding the cap.

19. How are critical alerts protected after a Flink outage? (conflict)  
    Takeaways: two Flink jobs, separate consumer groups; My Answers: priority topic plus parallel backfill consumer.

20. How do updated rules reach Flink without restart? (conflict)  
    Takeaways: CDC from Alert DB to Kafka; My Answers: API writes Postgres then publishes event.

21. What is a broadcast stream?  
    Distributes the updated rule set to all parallel operator instances simultaneously.

22. How are rules restored after a Flink crash? (conflict)  
    Takeaways: checkpoint snapshots rules with window buffers; My Answers: load active rules from Postgres first.

> **Key takeaway:** Flink evaluates duration alerts in in-memory rolling windows; enforce cardinality caps atomically (Redis INCR or Lua) never read-then-write; isolate critical alerts, push rule updates via CDC as a broadcast stream, and restore rules from checkpoints.

## My Answers

### High Level Design

23. How do 500k servers send 5M metrics/sec?  
    Local collector agents buffer and batch-flush, cutting to ~50k requests/sec.

24. What does Kafka provide for ingestion?  
    Durability, backpressure handling, and parallelism.

25. What does the Query Service do?  
    Accepts PromQL-like DSL, translates to storage queries, formats for dashboards.

26. How do read and write characteristics differ?  
    Queries sporadic and expensive; writes constant and must never drop.

27. How are alert rules evaluated initially?  
    Alert Evaluator polls rules from Postgres, queries TSDB, emits events on breach.

### Deep Dives

> **Key takeaway:** Local agents batch metrics (5M/s down to ~50k req/s), Kafka adds durability and backpressure, the Query Service translates a PromQL-like DSL, writes must never drop while reads are sporadic, and the initial alerter polls TSDB.

28. What rollup retention tiers are used?  
    Raw 10s for 2 days, 1-min for 2 weeks, 1-hour for 90 days.

29. How many points for a 30-day query with hourly rollups?  
    720 per series instead of 259,200 raw points.

30. Why cache dashboard queries in Redis?  
    Queries 10 seconds apart overlap heavily.

31. What is query splitting?  
    Recent 2 hours from DB for freshness; historical from cache.

32. What is the stability boundary?  
    ~15 minutes behind now; older data treated immutable for caching.

33. How are stable vs volatile ranges cached?  
    Stable: long TTL (1 hour+); volatile tail fetched fresh, merged.

34. What is the cache key pattern?  
    query:{query_hash}:{start_time}:{end_time_rounded_down}.

35. Why round end_time down?  
    Queries in the same rounded window hit the same cache entry.

36. How are volatile-window entries refreshed?  
    Short TTL (say 30 seconds), no proactive invalidation.

> **Key takeaway:** Tiered rollups (raw 10s for 2 days, 1-min, 1-hour) shrink long queries; cache dashboards in Redis by splitting stable history (long TTL beyond ~15 min) from a volatile fresh tail, with end-time-rounded keys and short TTLs.

37. How is very late backfill data handled?  
    Invalidation event on Redis pub/sub expires matching keys.

38. Why can't polling achieve real-time alerts?  
    It's fundamentally bound by the evaluation interval.

39. How does Flink fit in?  
    Second Kafka consumer maintaining windowed state; rules compiled into operators.

40. Do all alerts go through Flink?  
    No; only critical ones; others stay on polling to save resources.

41. What is the rule change topic called?  
    alert_rule_changes, connected via BroadcastStream API.

42. What happens to window state on rule updates?  
    Preserve for threshold/duration changes; new state if query expression changes.

43. How are rule changes applied during backlog?  
    Event-time semantics with an effective_from timestamp per rule change.

44. How is ingestion made highly available?  
    Agents buffer and retry, Kafka replicated across AZs, idempotent writes.

45. How is alerting made highly available?  
    Checkpointed state, alert events to Kafka first, notification retries and failover.

> **Key takeaway:** Invalidate caches on late backfill; real-time alerting needs streaming (Flink as a second Kafka consumer) only for critical rules; apply rule changes via a broadcast topic with event-time effective_from; make ingestion and alerting HA with buffering, replication, idempotency and checkpoints.

46. What is the HA principle?  
    Degrade freshness, not correctness; never lose in-flight data.

47. Should the monitoring system monitor itself?  
    No; use a separate watchdog.

48. What share of traffic goes to critical_metrics?  
    Typically 1–5%.

49. When does freshness-first consumption kick in?  
    When lag exceeds, say, 5 minutes.

50. What is the alert circuit breaker?  
    If critical lag exceeds ~30s, agents fire critical alerts directly, bypassing Kafka.

51. Why use compaction on the critical topic?  
    For state-based alerts only latest state matters; skip ahead.

52. How overprovisioned are critical consumers?  
    Say, 5x steady-state load.

53. What causes cardinality explosion?  
    Every unique metric name + label combination creates a new series.

54. What enforces cardinality at ingestion?  
    Postgres policy store (allowed labels, max series) plus Redis tracker.

> **Key takeaway:** Degrade freshness not correctness and monitor with a separate watchdog; prioritize a small critical topic with compaction, overprovisioned consumers and a direct-alert circuit breaker; cardinality explodes with unique label combos, so enforce policies at ingestion via Postgres + Redis.

55. What happens over the cap?  
    Drop and increment dropped_metrics, which triggers an alert.

56. Trade-off of cardinality policies?  
    Too strict loses data; too loose fails to prevent explosion.

57. How are Redis calls avoided for known series?  
    Local cache of recent series IDs with ~60s TTL.

58. How are policies cached?  
    Longer TTLs, reloaded via pub/sub on admin updates.

59. What if new series flood Redis?  
    Local per-instance rate limiting drops them pre-emptively and alerts.

60. How is Redis cardinality state recoverable?  
    Periodic reconciliation with the Postgres Policy DB.

> **Key takeaway:** Drop over-cap series and alert on dropped_metrics, balance strict vs loose policies, cache known series and policies locally, rate-limit new-series floods per instance, and reconcile Redis with the policy DB.
