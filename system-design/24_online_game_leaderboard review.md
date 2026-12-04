# Online Game Leaderboard — Review

## Key Takeaways to Remember

- **AP leaderboard, p99 <200ms, ~5s freshness**.
- **Kafka-buffered ingestion with version checks + Lua atomic writes** for idempotency.
- **Score-range sharding: global rank = local ZREVRANK + higher shard counts**.
- **Backpressure driven by lag drain time**: scale → throttle → shed last.
- **Friends leaderboard: fan-out on read by default**; precompute only for huge lists.
- **Always scope queries by seasonId**.

## Key Takeaways

### Requirements

1. **Q:** What read latency target is given?
   A: p99 read latency under 200ms.

2. **Q:** AP or CP for a leaderboard?
   A: AP; slightly stale rankings are acceptable in high-read systems.

3. **Q:** What freshness bound is suggested?
   A: 5 seconds for leaderboard scores.

4. **Q:** Why a 5-second bound?
   A: Near-real-time without true streaming; allows async pipelines like Kafka or Redis.

### Core Entities

5. **Q:** Why make Leaderboard a first-class entity?
   A: Stores scope (global vs friends), season, and ranking context for cleaner queries.

6. **Q:** Why model Friendship explicitly?
   A: Direct way to query friends and filter leaderboard results.

### API

7. **Q:** How should top-K be paginated?
   A: Cursor or offset, e.g., GET /leaderboard/top?k=100&cursor=abc.

8. **Q:** Should userId in the URL identify the requester?
   A: No; derive identity from JWT Bearer token in the header.

### High Level Design

9. **Q:** Why scope reads by seasonId?
   A: Otherwise rankings mix seasons meaninglessly.

10. **Q:** What is the top-K query?
    A: SELECT * FROM scores WHERE seasonId = X ORDER BY score DESC LIMIT K.

11. **Q:** How is rank computed in SQL?
    A: COUNT(*) WHERE seasonId = X AND score > targetScore (zero-indexed).

12. **Q:** How are neighbors fetched?
    A: LIMIT K OFFSET rank−N.

13. **Q:** One row or two per friendship?
    A: Either; two rows simplify lookups, one canonical row needs OR logic. State the choice.

14. **Q:** What if the diagram shows unused components?
    A: Explicitly name the baseline path, e.g., direct DB write ignoring cache.

### Deep Dives

15. **Q:** How is global rank computed with score-range shards?
    A: ZREVRANK in the player's shard plus counts of all higher-score shards.

16. **Q:** Where are shard counts kept?
    A: A small metadata service or alongside cache shards.

17. **Q:** How is out-of-order Kafka delivery handled?
    A: Monotonic per-player version; reject updates older than stored version.

18. **Q:** Version check vs dedup marker?
    A: Version guards stale overwrites; dedup marker avoids redoing exact duplicates.

19. **Q:** Why use a Lua script for updates?
    A: Atomically bundles dedup check, version comparison, and score write.

20. **Q:** Default friends leaderboard approach?
    A: Fan-out on read with pipelined per-friend score lookups.

21. **Q:** When switch to fan-out on write?
    A: Only for users above a configurable follower threshold.

## My Answers

### High Level Design

22. **Q:** What does the Scores table store?
    A: User ID, season ID, score, version, and timestamp.

23. **Q:** When is a score upsert applied?
    A: Only if the incoming version is newer.

24. **Q:** How is user rank derived?
    A: Count of higher scores in season, plus one.

25. **Q:** How is the naive friends leaderboard built?
    A: Friends table JOIN or WHERE IN on Scores, sort in service.

### Deep Dives

26. **Q:** How is ingestion made durable for bursts?
    A: Append to Kafka before acking; consumers update asynchronously.

27. **Q:** How is the Kafka log partitioned?
    A: By userId, keeping a player's events together.

28. **Q:** What is the key freshness signal?
    A: Consumer lag.

29. **Q:** Trade-off of async ingestion?
    A: Players may briefly see stale rankings.

30. **Q:** How is lag made actionable?
    A: Convert per-partition lag to estimated drain time via recent throughput.

31. **Q:** What are the backpressure thresholds?
    A: <5s nothing; 5–30s scale consumers; >30s or at partition ceiling, rate-limit producers.

32. **Q:** What limits adding consumers?
    A: Partition count.

33. **Q:** How is producer throttling done?
    A: 429 with Retry-After; game backend buffers and retries.

34. **Q:** When is load shed?
    A: Last resort if the log is at risk; shed cosmetic updates before ranked.

35. **Q:** What other signals are alerted on?
    A: Consumer CPU/GC pauses and Redis write latency.

36. **Q:** How is the global leaderboard partitioned at 500M?
    A: Redis Sorted Sets by score range, each with a member count.

37. **Q:** How is top-K served across shards?
    A: Start at highest-score shard, walk down until K collected.

38. **Q:** Main trade-off of score-range sharding?
    A: Uneven distributions need periodic boundary rebalancing.

39. **Q:** What triggers rebalancing?
    A: Shard member count outside target band (say 5–15% of players).

40. **Q:** How is a split executed?
    A: New shard, dual-write via Lua, batched ZRANGEBYSCORE backfill, atomic map flip.

41. **Q:** Where is the routing map stored?
    A: etcd or ZooKeeper, watched by the leaderboard service.

42. **Q:** How is the flip made atomic?
    A: Pause affected-range writes under a second, drain, flip, resume.

43. **Q:** Hardest split location?
    A: The very top; top-K cache must be invalidated on flip.

44. **Q:** What is the idempotent consumer flow?
    A: Check eventId, reject older version, compute, Lua write score+version+processed.

45. **Q:** When is the offset committed?
    A: Only after the atomic write succeeds.

46. **Q:** How is the processed-event set bounded?
    A: A TTL.

47. **Q:** What DAU figure is used in the fan-out math? (conflict)
    A: Text states 50M DAU, then computes 200 × 500M = 100 billion writes/day.

48. **Q:** What write rate would fan-out on write cause?
    A: Roughly 1.15 million writes per second.

49. **Q:** How fast is a 200-command Redis pipeline?
    A: A few milliseconds on a co-located instance.

50. **Q:** Who gets precomputed friends leaderboards?
    A: Users with 5,000+ friends; threshold tuned on observed p99 latency.

51. **Q:** How does debouncing reduce fan-out?
    A: Buffer a player's score 2–5 seconds; emit only the latest.

52. **Q:** How many passes does debouncing collapse 10 updates into?
    A: Unclear in text.

53. **Q:** How is fan-out scope capped?
    A: Only followers with active precomputed sets (queried in last 7 days).

54. **Q:** How is freshness tiered?
    A: Own score updated synchronously; friends' updates seconds stale.

55. **Q:** What about hyper-active streamers?
    A: Auto-switch their followers to on-demand reads above an update-rate threshold.
