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

## Classes

6. Core classes?  
   RuleRegistry, LimitAlgorithm, UsageTracker, RateLimiter.

7. What is a tracker?  
   Tiny counter per client plus endpoint.

8. Who creates trackers?  
   The algorithm, a factory-like step.

9. How are rules changed?  
   Immutable, replaced whole.

## Methods

10. Fixed window?  
   Window = now // window; allow up to limit.

11. Sliding log?  
   Drop timestamps ≤ now − window; allow if under limit.

12. Token bucket new key?  
   Starts full.

13. Token bucket refill?  
   elapsed × rate, capped at capacity.

14. Token bucket allow?  
   If at least one token; take it.

## Patterns and Principles

15. Which pattern?  
   Strategy for the algorithm.

## Concurrency

16. How does each check stay correct?  
   Tracker checks and updates under its own lock.

17. Per-key state?  
   Every key has its own state.

## Extensibility

18. Extension: free vs pro users-how?  
   ClientLimiter with make_limiter(client) per client.

19. When is a client's limiter created?  
   Once, on first call, under a lock.

## Trade-offs and Failures

20. Fixed window weakness?  
   Burst allowed at window boundary.

21. Sliding log trade-off?  
   Exact but uses memory.

22. Idle trackers leak memory?  
   Record last-used time and sweep.

23. Interviewers test what here?  
   Knowledge of the core data structure.

**Takeaway:** Per-key tracker with its own lock; know fixed, sliding, and token bucket.
