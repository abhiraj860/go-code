# Distributed Rate Limiter — Review

## Key Takeaways to Remember

- **Rate limiter overhead must be <5ms**—it's on every request's critical path.
- **Token bucket = capacity (burst) + refill rate (sustained)**, done atomically in a Redis Lua script.
- **Shared state (Redis) is mandatory** when the limiter scales horizontally.
- **Return 429 with Retry-After and X-RateLimit-Reset**.
- **Fail-open vs fail-closed is a stated choice**; short client timeouts + Sentinel/Cluster failover.
- **Cache rules locally, never token counts**; push rule updates via ZooKeeper/etcd watches.

## Key Takeaways

### Requirements

1. **Q:** What latency overhead is acceptable for a rate limiter?
   A: Under 5ms; it sits in the critical path of every request.

2. **Q:** Why is 10ms overhead too much?
   A: It noticeably degrades every service it protects at scale.

3. **Q:** Availability or consistency for a rate limiter?
   A: Availability; a few extra requests beat the limiter blocking all traffic.

4. **Q:** Fail-open or fail-closed on limiter failure? (conflict)
   A: Takeaways: blocking all traffic is far worse; My Answers: prefer fail-closed for most cases.

### Core Entities

5. **Q:** What are the three core entities?
   A: Rules, clients, and requests.

6. **Q:** When to identify clients by user ID, API key, or IP?
   A: User ID for authenticated, API key for developer APIs, IP for unauthenticated fallback.

### System Interface

7. **Q:** What inputs should the rate limiter API take?
   A: userId and ruleId.

8. **Q:** Why include ruleId?
   A: Endpoints differ, e.g., login 5 req/min vs search 100 req/min.

9. **Q:** What three response fields should be returned?
   A: Allow boolean, remaining count, and reset timestamp.

10. **Q:** Why return a reset timestamp?
    A: Clients schedule retries intelligently instead of hammering the server.

### High Level Design

11. **Q:** What are token bucket's two parameters?
    A: Bucket capacity (max burst) and refill rate (sustained throughput).

12. **Q:** Trade-off of placing the limiter at the API gateway?
    A: Gateway has less business context, e.g., premium plan or request priority.

13. **Q:** Why do horizontally scaled limiters need shared state?
    A: Otherwise users hit instances separately and exceed quota; Redis is standard.

14. **Q:** What status code signals rate limiting?
    A: HTTP 429.

15. **Q:** Which 429 headers matter most?
    A: Retry-After and X-RateLimit-Reset, since remaining is already zero.

### Deep Dives

16. **Q:** What does Redis Sentinel do?
    A: Pings primary; on quorum agreement, promotes a replica and broadcasts new master address.

17. **Q:** How long does Sentinel failover take? (conflict)
    A: Takeaways: 5–30 seconds; My Answers: typically 5–10 seconds total.

18. **Q:** What Redis client connection timeout should gateways use? (conflict)
    A: Takeaways: ~100–200ms; My Answers: 100ms connect, 50ms command.

19. **Q:** Why a short client timeout?
    A: Fail fast instead of hanging for full TCP timeout and piling up queues.

20. **Q:** What is safe to cache at the gateway?
    A: Rule configuration (limits, windows), since it changes rarely.

21. **Q:** Why not cache token counts locally?
    A: Local copies drift from global state across gateway instances.

22. **Q:** How does push-based config distribution work?
    A: Gateways watch ZooKeeper/etcd keys; refresh local cache only on pushed updates.

23. **Q:** Why does push-based config keep the hot path fast?
    A: Normal requests use local cached rules, never touching the coordination service.

## My Answers

### High Level Design

24. **Q:** Why place the limiter at the API gateway?
    A: Choke point protecting downstream services before they consume resources.

25. **Q:** How does the gateway get client identity?
    A: API keys, JWT tokens, or IP fallback from request headers.

26. **Q:** What does token bucket track per client in Redis?
    A: Current token count and timestamp of last refill.

27. **Q:** How does a token bucket check proceed?
    A: Refill since last time, cap at capacity, allow and decrement if ≥1 token.

28. **Q:** How is atomicity ensured?
    A: A Redis Lua script does refill, check, and decrement in one go.

29. **Q:** How are inactive buckets cleaned up?
    A: TTL on inactive buckets.

30. **Q:** Should rate-limited requests be queued?
    A: No; return 429 immediately to fail fast.

31. **Q:** What headers accompany a 429?
    A: X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset, optionally Retry-After.

32. **Q:** Why are these headers crucial?
    A: Let well-behaved clients implement backoff instead of flying blind.

### Deep Dives

33. **Q:** Where does a single Redis bottleneck?
    A: Around 50–100k operations per second.

34. **Q:** How do you shard for 1M req/s?
    A: Consistent hashing on client identifier so a client always hits one shard.

35. **Q:** Why Redis Cluster?
    A: Handles routing, hash slots, and replica promotion automatically.

36. **Q:** How many shards for 1M req/s?
    A: Maybe 10–15, well under throughput limits.

37. **Q:** Why must client key hashing be deterministic?
    A: So the same client doesn't hit different shards.

38. **Q:** Why prefer fail-closed for viral scenarios?
    A: Fail-open during spikes risks overwhelming backends and cascading failure.

39. **Q:** What is the hybrid circuit breaker mode?
    A: Degraded mode allowing roughly normal per-client rates using local counters.

40. **Q:** How many Sentinel instances?
    A: Typically 3–5 for quorum.

41. **Q:** How often do Sentinels ping?
    A: Every 1 second.

42. **Q:** What down-after-milliseconds is used?
    A: Aggressively 2–3 seconds.

43. **Q:** Subjectively down vs objectively down?
    A: One sentinel's detection vs majority agreement that the primary is down.

44. **Q:** How do clients find the new primary?
    A: Sentinel-aware libraries query sentinels instead of hardcoding addresses.

45. **Q:** What happens during the failover window?
    A: Circuit breaker opens; fallback is fail-closed, fail-open, or hybrid degraded.

46. **Q:** Redis Cluster failover time?
    A: Typically 5–15 seconds.

47. **Q:** How does Redis Cluster detect failure?
    A: Nodes gossip; a majority of primaries detecting failure promotes a replica.

48. **Q:** What does repl-backlog-size help with?
    A: Handles network blips without full resyncs.

49. **Q:** What retry logic does the gateway use?
    A: 1–2 retries with 50ms backoff before degraded mode.

50. **Q:** What prevents split-brain?
    A: Quorum-based promotion plus fencing tokens (epoch numbers).

51. **Q:** Why persistent connection pools?
    A: New connections per request add handshake overhead.

52. **Q:** Why colocate gateways and Redis?
    A: Keeps network latency under a millisecond; cross-region adds 50–100ms.

53. **Q:** Why a single Lua script for latency?
    A: Avoids multiple round trips for GET, calculate, SET.

54. **Q:** Trade-off of regional clusters?
    A: Limits not consistent across regions (100 in Asia + 100 in Europe), but low latency.

55. **Q:** How are rules first distributed?
    A: Gateways poll a config service every few minutes and cache locally.

56. **Q:** Downside of polling?
    A: Rule changes take a few minutes to propagate.

57. **Q:** When add push-based updates?
    A: For faster response, e.g., throttling during incidents, via ZooKeeper watches.
