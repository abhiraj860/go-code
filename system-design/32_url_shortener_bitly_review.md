# URL Shortener - Bitly - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Bitly</b></summary>

![Bitly design](../z_assets/designs/32_url_shortener_bitly/design.jpg)

</details>
<details>
<summary><b>Solution - Bitly</b></summary>

![Bitly solution](../z_assets/designs/32_url_shortener_bitly/solution.jpg)

**Diagram (full resolution):**

![Bitly solution diagram](../z_assets/designs/32_url_shortener_bitly/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Why must short URLs be unique?  
   Otherwise multiple long URLs map to one short URL, misdirecting users.

2. What redirect latency is targeted?  
   Sub-100ms, not 200ms.

3. Why such a tight redirect target?  
   Redirects are synchronous; users perceive every millisecond.

4. Redirection or creation latency-which matters more?  
   Redirection; it's far more frequent and the critical path.

### Core Entities

5. Separate ShortUrl/LongUrl entities or one?  
   Single URLMapping (shortCode, longUrl, createdAt, userId) is simpler, avoiding joins.

6. When do separate entities make sense?  
   When tracking independent metadata for each URL type.

7. What does a User entity enable?  
   Custom aliases, per-user analytics, and access control.

> **Key takeaway:** Short codes must be unique and redirects are the critical path (sub-100ms, synchronous); a single URLMapping entity avoids joins, with User enabling custom aliases, analytics and access control.

### API

8. Path or query parameter for short codes?  
   Path: /urls/{shortCode}; more intuitive and cacheable.

9. What are the two core endpoints?  
   POST to create (longUrl, optional expirationTime, customAlias); GET to redirect.

### High Level Design

10. What status does creation return?  
    201 Created.

11. What does redirection return?  
    302 Found with the long URL in the Location header.

12. What is the redirect flow?  
    GET short URL, DB lookup, 302 with Location, browser follows.

### Deep Dives

13. What is Base62 encoding?  
    Converts counters into compact strings using a-z, A-Z, 0-9.

14. How many URLs fit in 7 Base62 characters?  
    About 3.5 trillion (62^7).

15. Should counter values be hashed?  
    No; counters already guarantee uniqueness.

16. How much does Redis cut redirect latency?  
    From ~100ms (database) to ~1ms (memory).

17. Which eviction policy suits URL caching?  
    LRU; some links are accessed far more than others.

18. How does the described read-through pattern work?  
    Check cache, fall back to DB on miss; application updates cache.

19. What does a CDN add?  
    Edge-cached redirects; lower latency and backend offload.

20. What is the three-tier caching strategy?  
    CDN (edge), Redis (application), Database (source of truth).

> **Key takeaway:** Use path params, POST returns 201 and GET redirects with 302 + Location; generate codes from a counter encoded in Base62 (7 chars ≈ 3.5T, no hashing needed), and layer CDN, Redis (LRU, ~1ms) and DB as source of truth.

## My Answers

### High Level Design

21. What validation precedes shortening?  
    Well-formed, not malicious URL; custom alias availability.

22. What if the long URL already exists?  
    Return the existing short URL.

23. Why 302?  
    Default temporary redirect telling the client to follow.

### Deep Dives

24. How are short codes generated?  
    Global counter, incremented per URL, Base62 encoded.

25. Why Redis for the counter?  
    Shared across servers and in-memory fast.

26. What does caching mappings achieve?  
    Faster reads; only cache misses hit the database.

27. How do you scale to 10k redirects/sec?  
    CDN (e.g., Cloudflare), Redis cache, multi-region horizontal scaling.

28. How are analytics kept with CDN caching?  
    Via CDN logs and edge workers.

> **Key takeaway:** Validate URLs and alias availability, return existing short URLs for duplicate long URLs, keep the counter in Redis shared across servers, cache mappings so only misses hit the DB, scale redirects with CDN + Redis + multi-region, and keep analytics via CDN logs and edge workers.
