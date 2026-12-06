# News Aggregator - Google News - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - News Aggregator</b></summary>

![News Aggregator design](../z_assets/designs/20_news_aggregator_google_news/design.jpg)

</details>
<details>
<summary><b>Solution - News Aggregator</b></summary>

![News Aggregator solution](../z_assets/designs/20_news_aggregator_google_news/solution.jpg)

**Diagram (full resolution):**

![News Aggregator solution diagram](../z_assets/designs/20_news_aggregator_google_news/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. AP or CP for read-heavy news feeds?  
   AP; users tolerate stale data better than errors or downtime.

2. What feed latency target is given?  
   Under 200ms.

3. How are traffic spikes handled as an NFR?  
   Horizontal scaling and auto-scaling policies.

### Core Entities

4. What are the three core entities?  
   Users, Publishers, and Articles.

### API

5. How should an optional region filter be designed?  
   One endpoint: GET /feed?region=&cursor=&pageSize=.

6. Why cursor-based pagination for feeds?  
   Points to last seen item; inserts don't cause duplicates or skips.

7. Why /feed instead of /feeds?  
   /feeds can be confused with RSS source feeds.

> **Key takeaway:** Read-heavy news feeds favor AP with under-200ms latency and auto-scaling for spikes; entities are Users, Publishers and Articles; use one /feed endpoint with optional region and cursor pagination.

### High Level Design

8. Why separate Publisher and Author tables?  
   Feed belongs to publisher (RSS URL, last scraped); authors write articles.

9. What is the regional feed query pattern?  
   SELECT * FROM articles WHERE region = ? ORDER BY createdAt DESC LIMIT n.

10. What internal step should the RSS collector show?  
    A parser extracting article metadata, image links, thumbnails from XML.

### Deep Dives

11. What cursor is used for infinite scroll? (conflict)  
    Takeaways: composite (createdAt, articleId); My Answers: monotonically increasing ULID.

12. Why a composite cursor?  
    Prevents duplicates and gaps when many articles share a timestamp.

13. What member and score in the Redis feed sorted set? (conflict)  
    Member article_id; score publish timestamp (Takeaways) vs ULID or its timestamp (My Answers).

14. Why does article_id as member dedupe?  
    Redis identifies members by value; repeat CDC updates the score.

15. ZADD XX vs NX?  
    XX updates existing members only; NX inserts only if absent.

16. How do you keep thumbnail CDN hit rates high?  
    Pre-generate fixed canonical sizes; encode size in the URL path.

17. Why do dynamic per-request sizes hurt caching?  
    Each unique URL becomes its own cache key; hit rates collapse.

18. What is the scaling unit for regional feed cache?  
    Read replicas per region, not just sharding.

19. How much can one Redis replica serve?  
    Roughly 100k requests per second.

> **Key takeaway:** Separate Publisher (RSS source) from Author, query regional feeds by region ordered by time, use composite or ULID cursors to avoid timestamp ties, and keep Redis sorted sets keyed by article_id (ZADD XX vs NX); pre-generate canonical thumbnail sizes for CDN hits and scale regional caches with replicas (~100k rps each).

## My Answers

### High Level Design

20. What does the Data Collection Service do?  
    Polls RSS on schedule, extracts metadata, stores thumbnails in object storage.

21. Why separate collection from delivery?  
    Optimize each independently for different requirements.

### Deep Dives

22. Why ULIDs as cursors?  
    Eliminate timestamp collisions; query IDs less than the cursor.

23. How are feeds precomputed?  
    CDC updates regional Redis sorted sets; reads use ZREVRANGE.

24. How many articles per region are kept?  
    The most recent 1,000–2,000.

25. Why do late CDC events still order correctly?  
    Score reflects publication time, not arrival time.

26. How are out-of-order update events handled?  
    Article payload in Redis hash with version; conditional HSET only if newer.

27. How is the sorted set capped?  
    ZREMRANGEBYRANK after every insert; background sweep cleans orphan hash keys.

28. Failure mode during CDC catch-up?  
    Articles in roughly right position with slightly stale metadata.

29. Why were 3–6 hour polls unacceptable?  
    Breaking news delays; target is within 30 minutes.

> **Key takeaway:** Separate collection (polling RSS, thumbnails to object storage) from delivery; CDC feeds capped regional Redis sorted sets scored by publish time so late events still order correctly, version-check payload hashes, trim with ZREMRANGEBYRANK, and aim for freshness within 30 minutes.

30. How is freshness achieved?  
    Publisher webhooks, frequent RSS polling for priority sources, scraping fallback.

31. What is the primary change signal without RSS?  
    sitemap.xml / news-sitemap.xml with lastmod timestamps.

32. How are listing-page refetches made cheap?  
    Conditional requests with If-Modified-Since / If-None-Match for 304s.

33. What if publishers lack cache headers?  
    Hash the extracted article-link section; skip parse if unchanged.

34. What does CrawlState store?  
    last_crawled_at, last_modified_header, etag_header, listing_page_hash, seen_article_urls.

35. How are seen URLs stored?  
    Bloom filter or small set per publisher.

36. What does scraping still miss?  
    Articles quickly buried below the fold before the next crawl.

37. What thumbnail sizes are generated?  
    150x100 mobile, 300x200 desktop, 600x400 retina.

> **Key takeaway:** Get freshness from webhooks, priority RSS polling and scraping fallback via news sitemaps; make refetches cheap with conditional requests or listing hashes, track CrawlState with bloom-filtered seen URLs, and pre-render three thumbnail sizes.

38. How much does CDN caching reduce S3 requests?  
    Over 90%.

39. Who selects thumbnail size?  
    The client, from all three URLs in the feed response.

40. Why avoid Accept/User-Agent negotiation at the CDN?  
    Fragments the cache across device variants.

41. Trade-off of pre-rendering three sizes?  
    ~3x storage and occasional wrong size, outweighed by CDN hit rate.

42. Why long Cache-Control max-age on thumbnails?  
    Objects never change once generated.

43. How is 10M concurrent users handled?  
    Regional cache masters plus read replicas; ~100 instances total.

44. Why avoid sharding regional feeds?  
    ~2000 articles fit entirely in memory.

> **Key takeaway:** CDN cuts S3 load over 90%: let clients pick from fixed sizes, avoid header-based negotiation, accept ~3x storage, use long max-age for immutable thumbnails, and serve 10M users with regional masters plus replicas instead of sharding small feeds.
