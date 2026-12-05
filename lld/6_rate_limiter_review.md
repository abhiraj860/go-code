# 6 · Rate Limiter - Review

## Requirements

1. Core job?  
   Limit client requests per time window.

2. Per-request decision?  
   Allow or reject from recent usage.

3. Algorithms?  
   Multiple, swappable without changing callers.

4. Different limits?  
   Per client or endpoint, configurable.

5. Concurrency requirement?  
   Correct under simultaneous requests.

6. Out of scope?  
   Billing, quota dashboards, abuse detection.

7. Non-functional asks?  
   Low latency per check, small memory per key, correct under concurrency.

> **Key takeaway:** Requirements: allow/reject per request from recent usage, swappable algorithms, configurable limits per client or endpoint, low latency, small memory per key, and correctness under concurrency.

## Classes

8. Core classes?  
   RuleRegistry, LimitAlgorithm, UsageTracker, RateLimiter.

9. What is a tracker?  
   Tiny counter per client plus endpoint.

10. Who creates trackers?  
   The algorithm, a factory-like step.

11. How are rules changed?  
   Immutable, replaced whole.

12. Key fields?  
   Rule(limit, window, algorithm); UsageTracker(key, state, lock); RateLimiter(rules, trackers).

13. Relationships?  
   RateLimiter has a RuleRegistry and many trackers keyed by (client, endpoint); each tracker made by one algorithm.

> **Key takeaway:** RateLimiter holds an immutable RuleRegistry and per-(client, endpoint) UsageTrackers; the algorithm acts as a factory creating trackers.

## Public API

14. RateLimiter API?  
   allow(client, endpoint, now) -> bool; set_rule(endpoint, rule).

## Methods

15. Fixed window?  
   Window = now // window; allow up to limit.

16. Sliding log?  
   Drop timestamps ≤ now − window; allow if under limit.

17. Token bucket new key?  
   Starts full.

18. Token bucket refill?  
   elapsed × rate, capped at capacity.

19. Token bucket allow?  
   If at least one token; take it.

20. Leaky bucket?  
   Queue drains at fixed rate; request allowed if queue not full. Smooth output.

21. Sliding window counter?  
   prev_count × overlap fraction + cur_count < limit. Near-exact, O(1) memory.

> **Key takeaway:** Know each algorithm cold: fixed window, sliding log, token bucket (starts full, refill capped), leaky bucket (smooth output), and sliding window counter (near-exact, O(1) memory).

## Patterns and Principles

22. Which pattern?  
   Strategy for the algorithm.

23. SOLID shown?  
   OCP: new algorithm class; DIP: limiter depends on LimitAlgorithm interface.

## State and Flow

24. Request flow?  
   Find rule -> get or create tracker -> tracker.allow(now) -> allow or reject.

## Concurrency

25. How does each check stay correct?  
   Tracker checks and updates under its own lock.

26. Per-key state?  
   Every key has its own state.

## Extensibility

27. Extension: free vs pro users-how?  
   ClientLimiter with make_limiter(client) per client.

28. When is a client's limiter created?  
   Once, on first call, under a lock.

> **Key takeaway:** Strategy for the algorithm (OCP, DIP); flow is find rule, get-or-create tracker, tracker.allow under its own lock; per-client tiers create limiters lazily under a lock.

## Trade-offs and Failures

29. Fixed window weakness?  
   Burst allowed at window boundary.

30. Sliding log trade-off?  
   Exact but uses memory.

31. Idle trackers leak memory?  
   Record last-used time and sweep.

32. Interviewers test what here?  
   Knowledge of the core data structure.

33. Rejected response?  
   HTTP 429 with Retry-After and X-RateLimit-Remaining.

34. Distributed limit?  
   Counter in Redis, atomic INCR + EXPIRE or Lua script; local cache trades exactness for speed.

35. Token vs leaky bucket?  
   Token allows bursts up to capacity; leaky smooths to constant rate.

## Testing

36. How to test?  
   Inject now; hit limit+1 at same time; move time past window; boundary burst.

> **Key takeaway:** Know trade-offs (fixed window boundary burst, sliding log memory, token allows bursts vs leaky smooths), sweep idle trackers, return 429 with Retry-After, use Redis INCR/Lua for distributed limits, and test with injected time.

**Takeaway:** Per-key tracker with its own lock; know fixed, sliding, and token bucket.
