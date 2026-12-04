# URL Shortener - Bitly — Review

## Key Takeaways to Remember

- **Short URLs must be unique; redirects <100ms**.
- **Counter + Base62** (62^7 ≈ 3.5T codes); no hashing needed.
- **201 for create, 302 with Location for redirect**.
- **Three-tier caching: CDN → Redis (LRU) → DB**.
- **Redis cuts redirect lookup from ~100ms to ~1ms**.

## Key Takeaways

### Requirements

1. **Q:** Why must short URLs be unique?
   A: Otherwise multiple long URLs map to one short URL, misdirecting users.

2. **Q:** What redirect latency is targeted?
   A: Sub-100ms, not 200ms.

3. **Q:** Why such a tight redirect target?
   A: Redirects are synchronous; users perceive every millisecond.

4. **Q:** Redirection or creation latency—which matters more?
   A: Redirection; it's far more frequent and the critical path.

### Core Entities

5. **Q:** Separate ShortUrl/LongUrl entities or one?
   A: Single URLMapping (shortCode, longUrl, createdAt, userId) is simpler, avoiding joins.

6. **Q:** When do separate entities make sense?
   A: When tracking independent metadata for each URL type.

7. **Q:** What does a User entity enable?
   A: Custom aliases, per-user analytics, and access control.

### API

8. **Q:** Path or query parameter for short codes?
   A: Path: /urls/{shortCode}; more intuitive and cacheable.

9. **Q:** What are the two core endpoints?
   A: POST to create (longUrl, optional expirationTime, customAlias); GET to redirect.

### High Level Design

10. **Q:** What status does creation return?
    A: 201 Created.

11. **Q:** What does redirection return?
    A: 302 Found with the long URL in the Location header.

12. **Q:** What is the redirect flow?
    A: GET short URL, DB lookup, 302 with Location, browser follows.

### Deep Dives

13. **Q:** What is Base62 encoding?
    A: Converts counters into compact strings using a-z, A-Z, 0-9.

14. **Q:** How many URLs fit in 7 Base62 characters?
    A: About 3.5 trillion (62^7).

15. **Q:** Should counter values be hashed?
    A: No; counters already guarantee uniqueness.

16. **Q:** How much does Redis cut redirect latency?
    A: From ~100ms (database) to ~1ms (memory).

17. **Q:** Which eviction policy suits URL caching?
    A: LRU; some links are accessed far more than others.

18. **Q:** How does the described read-through pattern work?
    A: Check cache, fall back to DB on miss; application updates cache.

19. **Q:** What does a CDN add?
    A: Edge-cached redirects; lower latency and backend offload.

20. **Q:** What is the three-tier caching strategy?
    A: CDN (edge), Redis (application), Database (source of truth).

## My Answers

### High Level Design

21. **Q:** What validation precedes shortening?
    A: Well-formed, not malicious URL; custom alias availability.

22. **Q:** What if the long URL already exists?
    A: Return the existing short URL.

23. **Q:** Why 302?
    A: Default temporary redirect telling the client to follow.

### Deep Dives

24. **Q:** How are short codes generated?
    A: Global counter, incremented per URL, Base62 encoded.

25. **Q:** Why Redis for the counter?
    A: Shared across servers and in-memory fast.

26. **Q:** What does caching mappings achieve?
    A: Faster reads; only cache misses hit the database.

27. **Q:** How do you scale to 10k redirects/sec?
    A: CDN (e.g., Cloudflare), Redis cache, multi-region horizontal scaling.

28. **Q:** How are analytics kept with CDN caching?
    A: Via CDN logs and edge workers.
