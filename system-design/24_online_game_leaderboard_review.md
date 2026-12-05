# Online Game Leaderboard - Review

## Key Takeaways to Remember

- **AP leaderboard, p99 <200ms, ~5s freshness**.
- **Kafka-buffered ingestion with version checks + Lua atomic writes** for idempotency.
- **Score-range sharding: global rank = local ZREVRANK + higher shard counts**.
- **Backpressure driven by lag drain time**: scale → throttle → shed last.
- **Friends leaderboard: fan-out on read by default**; precompute only for huge lists.
- **Always scope queries by seasonId**.

## Key Takeaways

### Requirements

1. What read latency target is given?  
   p99 read latency under 200ms.

2. AP or CP for a leaderboard?  
   AP; slightly stale rankings are acceptable in high-read systems.

3. What freshness bound is suggested?  
   5 seconds for leaderboard scores.

4. Why a 5-second bound?  
   Near-real-time without true streaming; allows async pipelines like Kafka or Redis.

### Core Entities

5. Why make Leaderboard a first-class entity?  
   Stores scope (global vs friends), season, and ranking context for cleaner queries.

6. Why model Friendship explicitly?  
   Direct way to query friends and filter leaderboard results.

### API

7. How should top-K be paginated?  
   Cursor or offset, e.g., GET /leaderboard/top?k=100&cursor=abc.

8. Should userId in the URL identify the requester?  
   No; derive identity from JWT Bearer token in the header.

### High Level Design

9. Why scope reads by seasonId?  
   Otherwise rankings mix seasons meaninglessly.

10. What is the top-K query?  
    SELECT * FROM scores WHERE seasonId = X ORDER BY score DESC LIMIT K.

11. How is rank computed in SQL?  
    COUNT(*) WHERE seasonId = X AND score > targetScore (zero-indexed).

12. How are neighbors fetched?  
    LIMIT K OFFSET rank−N.

13. One row or two per friendship?  
    Either; two rows simplify lookups, one canonical row needs OR logic. State the choice.

14. What if the diagram shows unused components?  
    Explicitly name the baseline path, e.g., direct DB write ignoring cache.

### Deep Dives

15. How is global rank computed with score-range shards?  
    ZREVRANK in the player's shard plus counts of all higher-score shards.

16. Where are shard counts kept?  
    A small metadata service or alongside cache shards.

17. How is out-of-order Kafka delivery handled?  
    Monotonic per-player version; reject updates older than stored version.

18. Version check vs dedup marker?  
    Version guards stale overwrites; dedup marker avoids redoing exact duplicates.

19. Why use a Lua script for updates?  
    Atomically bundles dedup check, version comparison, and score write.

20. Default friends leaderboard approach?  
    Fan-out on read with pipelined per-friend score lookups.

21. When switch to fan-out on write?  
    Only for users above a configurable follower threshold.

## My Answers

### High Level Design

22. What does the Scores table store?  
    User ID, season ID, score, version, and timestamp.

23. When is a score upsert applied?  
    Only if the incoming version is newer.

24. How is user rank derived?  
    Count of higher scores in season, plus one.

25. How is the naive friends leaderboard built?  
    Friends table JOIN or WHERE IN on Scores, sort in service.

### Deep Dives

26. How is ingestion made durable for bursts?  
    Append to Kafka before acking; consumers update asynchronously.

27. How is the Kafka log partitioned?  
    By userId, keeping a player's events together.

28. What is the key freshness signal?  
    Consumer lag.

29. Trade-off of async ingestion?  
    Players may briefly see stale rankings.

30. How is lag made actionable?  
    Convert per-partition lag to estimated drain time via recent throughput.

31. What are the backpressure thresholds?  
    <5s nothing; 5–30s scale consumers; >30s or at partition ceiling, rate-limit producers.

32. What limits adding consumers?  
    Partition count.

33. How is producer throttling done?  
    429 with Retry-After; game backend buffers and retries.

34. When is load shed?  
    Last resort if the log is at risk; shed cosmetic updates before ranked.

35. What other signals are alerted on?  
    Consumer CPU/GC pauses and Redis write latency.

36. How is the global leaderboard partitioned at 500M?  
    Redis Sorted Sets by score range, each with a member count.

37. How is top-K served across shards?  
    Start at highest-score shard, walk down until K collected.

38. Main trade-off of score-range sharding?  
    Uneven distributions need periodic boundary rebalancing.

39. What triggers rebalancing?  
    Shard member count outside target band (say 5–15% of players).

40. How is a split executed?  
    New shard, dual-write via Lua, batched ZRANGEBYSCORE backfill, atomic map flip.

41. Where is the routing map stored?  
    etcd or ZooKeeper, watched by the leaderboard service.

42. How is the flip made atomic?  
    Pause affected-range writes under a second, drain, flip, resume.

43. Hardest split location?  
    The very top; top-K cache must be invalidated on flip.

44. What is the idempotent consumer flow?  
    Check eventId, reject older version, compute, Lua write score+version+processed.

45. When is the offset committed?  
    Only after the atomic write succeeds.

46. How is the processed-event set bounded?  
    A TTL.

47. What DAU figure is used in the fan-out math? (conflict)  
    Text states 50M DAU, then computes 200 × 500M = 100 billion writes/day.

48. What write rate would fan-out on write cause?  
    Roughly 1.15 million writes per second.

49. How fast is a 200-command Redis pipeline?  
    A few milliseconds on a co-located instance.

50. Who gets precomputed friends leaderboards?  
    Users with 5,000+ friends; threshold tuned on observed p99 latency.

51. How does debouncing reduce fan-out?  
    Buffer a player's score 2–5 seconds; emit only the latest.

52. How many passes does debouncing collapse 10 updates into?  
    Unclear in text.

53. How is fan-out scope capped?  
    Only followers with active precomputed sets (queried in last 7 days).

54. How is freshness tiered?  
    Own score updated synchronously; friends' updates seconds stale.

55. What about hyper-active streamers?  
    Auto-switch their followers to on-demand reads above an update-rate threshold.
