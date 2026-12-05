# Distributed Rate Limiter - Review

## Key Takeaways to Remember

- **Rate limiter overhead must be <5ms**-it's on every request's critical path.
- **Token bucket = capacity (burst) + refill rate (sustained)**, done atomically in a Redis Lua script.
- **Shared state (Redis) is mandatory** when the limiter scales horizontally.
- **Return 429 with Retry-After and X-RateLimit-Reset**.
- **Fail-open vs fail-closed is a stated choice**; short client timeouts + Sentinel/Cluster failover.
- **Cache rules locally, never token counts**; push rule updates via ZooKeeper/etcd watches.

## Key Takeaways

### Requirements

1. What latency overhead is acceptable for a rate limiter?  
   Under 5ms; it sits in the critical path of every request.

2. Why is 10ms overhead too much?  
   It noticeably degrades every service it protects at scale.

3. Availability or consistency for a rate limiter?  
   Availability; a few extra requests beat the limiter blocking all traffic.

4. Fail-open or fail-closed on limiter failure? (conflict)  
   Takeaways: blocking all traffic is far worse; My Answers: prefer fail-closed for most cases.

### Core Entities

5. What are the three core entities?  
   Rules, clients, and requests.

6. When to identify clients by user ID, API key, or IP?  
   User ID for authenticated, API key for developer APIs, IP for unauthenticated fallback.

### System Interface

7. What inputs should the rate limiter API take?  
   userId and ruleId.

8. Why include ruleId?  
   Endpoints differ, e.g., login 5 req/min vs search 100 req/min.

9. What three response fields should be returned?  
   Allow boolean, remaining count, and reset timestamp.

10. Why return a reset timestamp?  
    Clients schedule retries intelligently instead of hammering the server.

### High Level Design

11. What are token bucket's two parameters?  
    Bucket capacity (max burst) and refill rate (sustained throughput).

12. Trade-off of placing the limiter at the API gateway?  
    Gateway has less business context, e.g., premium plan or request priority.

13. Why do horizontally scaled limiters need shared state?  
    Otherwise users hit instances separately and exceed quota; Redis is standard.

14. What status code signals rate limiting?  
    HTTP 429.

15. Which 429 headers matter most?  
    Retry-After and X-RateLimit-Reset, since remaining is already zero.

### Deep Dives

16. What does Redis Sentinel do?  
    Pings primary; on quorum agreement, promotes a replica and broadcasts new master address.

17. How long does Sentinel failover take? (conflict)  
    Takeaways: 5–30 seconds; My Answers: typically 5–10 seconds total.

18. What Redis client connection timeout should gateways use? (conflict)  
    Takeaways: ~100–200ms; My Answers: 100ms connect, 50ms command.

19. Why a short client timeout?  
    Fail fast instead of hanging for full TCP timeout and piling up queues.

20. What is safe to cache at the gateway?  
    Rule configuration (limits, windows), since it changes rarely.

21. Why not cache token counts locally?  
    Local copies drift from global state across gateway instances.

22. How does push-based config distribution work?  
    Gateways watch ZooKeeper/etcd keys; refresh local cache only on pushed updates.

23. Why does push-based config keep the hot path fast?  
    Normal requests use local cached rules, never touching the coordination service.

## My Answers

### High Level Design

24. Why place the limiter at the API gateway?  
    Choke point protecting downstream services before they consume resources.

25. How does the gateway get client identity?  
    API keys, JWT tokens, or IP fallback from request headers.

26. What does token bucket track per client in Redis?  
    Current token count and timestamp of last refill.

27. How does a token bucket check proceed?  
    Refill since last time, cap at capacity, allow and decrement if ≥1 token.

28. How is atomicity ensured?  
    A Redis Lua script does refill, check, and decrement in one go.

29. How are inactive buckets cleaned up?  
    TTL on inactive buckets.

30. Should rate-limited requests be queued?  
    No; return 429 immediately to fail fast.

31. What headers accompany a 429?  
    X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset, optionally Retry-After.

32. Why are these headers crucial?  
    Let well-behaved clients implement backoff instead of flying blind.

### Deep Dives

33. Where does a single Redis bottleneck?  
    Around 50–100k operations per second.

34. How do you shard for 1M req/s?  
    Consistent hashing on client identifier so a client always hits one shard.

35. Why Redis Cluster?  
    Handles routing, hash slots, and replica promotion automatically.

36. How many shards for 1M req/s?  
    Maybe 10–15, well under throughput limits.

37. Why must client key hashing be deterministic?  
    So the same client doesn't hit different shards.

38. Why prefer fail-closed for viral scenarios?  
    Fail-open during spikes risks overwhelming backends and cascading failure.

39. What is the hybrid circuit breaker mode?  
    Degraded mode allowing roughly normal per-client rates using local counters.

40. How many Sentinel instances?  
    Typically 3–5 for quorum.

41. How often do Sentinels ping?  
    Every 1 second.

42. What down-after-milliseconds is used?  
    Aggressively 2–3 seconds.

43. Subjectively down vs objectively down?  
    One sentinel's detection vs majority agreement that the primary is down.

44. How do clients find the new primary?  
    Sentinel-aware libraries query sentinels instead of hardcoding addresses.

45. What happens during the failover window?  
    Circuit breaker opens; fallback is fail-closed, fail-open, or hybrid degraded.

46. Redis Cluster failover time?  
    Typically 5–15 seconds.

47. How does Redis Cluster detect failure?  
    Nodes gossip; a majority of primaries detecting failure promotes a replica.

48. What does repl-backlog-size help with?  
    Handles network blips without full resyncs.

49. What retry logic does the gateway use?  
    1–2 retries with 50ms backoff before degraded mode.

50. What prevents split-brain?  
    Quorum-based promotion plus fencing tokens (epoch numbers).

51. Why persistent connection pools?  
    New connections per request add handshake overhead.

52. Why colocate gateways and Redis?  
    Keeps network latency under a millisecond; cross-region adds 50–100ms.

53. Why a single Lua script for latency?  
    Avoids multiple round trips for GET, calculate, SET.

54. Trade-off of regional clusters?  
    Limits not consistent across regions (100 in Asia + 100 in Europe), but low latency.

55. How are rules first distributed?  
    Gateways poll a config service every few minutes and cache locally.

56. Downside of polling?  
    Rule changes take a few minutes to propagate.

57. When add push-based updates?  
    For faster response, e.g., throttling during incidents, via ZooKeeper watches.
