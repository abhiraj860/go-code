# 23 · Web Crawler - Review

## Requirements

1. Start?  
   Seed URLs.

2. Links?  
   Extracted and queued.

3. Revisits?  
   Never the same URL twice.

4. Limits?  
   Depth and domains.

5. Parallelism?  
   Multiple threads.

6. Politeness?  
   Limit hits per domain; follow crawling rules.

7. Processing?  
   Easy to add new ways.

8. Failures?  
   Retried with timeouts.

9. Out of scope?  
   JavaScript rendering, indexing, ranking.

> **Key takeaway:** Clarify seeds, link extraction, never revisiting a URL, depth and domain limits, parallel threads, politeness and robots rules, pluggable processing, and retries with timeouts.

## Classes

10. Core classes?  
   Normalizer, Frontier, Fetcher, Extractor, RobotsCache, policies, processors, Crawler, pool.

11. How is the frontier grouped?  
   By site, with next-allowed time.

12. Key fields?  
   Frontier(site -> queue, next_allowed, seen); RobotsCache(site -> rules); Crawler(frontier, fetcher, processors, max_pages).

13. Relationships?  
   Crawler has one Frontier, Fetcher, Extractor, RobotsCache and many processors.

## Public API

14. Crawler API?  
   crawl(seeds, max_pages, max_depth) -> visited count; add_processor(p).

## Methods

15. Visited once guarantee?  
   Normalize and claim in seen before queueing.

16. robots(site)?  
   Cached per site; calls counted.

17. Site serving order?  
   Round-robin in first-seen order.

18. Skip rules?  
   Already seen, or disallowed path prefix.

19. Stop?  
   At max_pages.

20. URL normalization?  
   Lowercase host, drop fragment, default port, resolve relative, sort query.

> **Key takeaway:** Frontier groups URLs per site with a next-allowed time; normalize and claim URLs in seen before queueing; cache robots rules per site; serve sites round-robin; normalize host, fragment, port, relative paths and query order.

## Patterns and Principles

21. Which patterns?  
   Strategy for processors, queue + workers.

22. SOLID shown?  
   OCP: new processor; SRP: Frontier orders, Fetcher fetches.

## State and Flow

23. Worker loop?  
   Take, robots check, fetch, process, queue links.

24. Why per-site queues?  
   Slow site doesn't block others.

## Concurrency

25. Worker concurrency?  
   Pool of workers; seen claim and frontier take under locks; per-site next_allowed keeps politeness.

## Extensibility

26. Extension: processing-how?  
   processors' process(url, links) per visited page.

27. Processors?  
   LinkCounter total, PagesPerSite counts.

> **Key takeaway:** Strategy for processors with a queue + worker pool; worker loop is take, robots check, fetch, process, enqueue; per-site queues keep a slow site from blocking others while next_allowed enforces politeness.

## Trade-offs and Failures

28. Billions of pages?  
   Shard by domain; shared seen or Bloom filter.

29. Frontier at that scale?  
   A durable queue.

30. Same content, different URL?  
   Hash page content; skip if hash seen.

31. Crawler traps?  
   Max depth, max URL length, max pages per site.

32. Fetch failure?  
   Retry with backoff a few times; then drop and record.

## Testing

33. How to test?  
   Fake fetcher with an in-memory link graph; assert each URL once and robots respected.

> **Key takeaway:** At scale shard by domain with a Bloom filter for seen and a durable frontier, dedupe by content hash, defend against traps with depth/length/per-site caps, retry with backoff, and test on a fake in-memory link graph.

**Takeaway:** Claim URLs before queueing, per-site round-robin, cache robots rules.
