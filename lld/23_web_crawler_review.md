# 23 · Web Crawler — Review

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

## Classes

9. Core classes?  
   Normalizer, Frontier, Fetcher, Extractor, RobotsCache, policies, processors, Crawler, pool.

10. How is the frontier grouped?  
   By site, with next-allowed time.

## Methods

11. Visited once guarantee?  
   Normalize and claim in seen before queueing.

12. robots(site)?  
   Cached per site; calls counted.

13. Site serving order?  
   Round-robin in first-seen order.

14. Skip rules?  
   Already seen, or disallowed path prefix.

15. Stop?  
   At max_pages.

## Patterns and Principles

16. Which patterns?  
   Strategy for processors, queue + workers.

## State and Flow

17. Worker loop?  
   Take, robots check, fetch, process, queue links.

18. Why per-site queues?  
   Slow site doesn't block others.

## Extensibility

19. Extension: processing—how?  
   processors' process(url, links) per visited page.

20. Processors?  
   LinkCounter total, PagesPerSite counts.

## Trade-offs and Failures

21. Billions of pages?  
   Shard by domain; shared seen or Bloom filter.

22. Frontier at that scale?  
   A durable queue.

**Takeaway:** Claim URLs before queueing, per-site round-robin, cache robots rules.
