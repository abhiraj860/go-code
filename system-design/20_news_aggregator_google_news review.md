# News Aggregator - Google News — Review

## Key Takeaways to Remember

- **AP for news feeds; <200ms target**.
- **CDC into regional Redis sorted sets** (capped ~1–2k articles).
- **Article ID as ZSET member makes ZADD idempotent**; version-checked hash for metadata.
- **Stable cursors** (createdAt+id or ULID) for infinite scroll.
- **Pre-render fixed thumbnail sizes in URL paths** to keep CDN hit rates high.
- **Scale reads with replicas per region** (~100k rps each).

## Key Takeaways

### Requirements

1. **Q:** AP or CP for read-heavy news feeds?
   A: AP; users tolerate stale data better than errors or downtime.

2. **Q:** What feed latency target is given?
   A: Under 200ms.

3. **Q:** How are traffic spikes handled as an NFR?
   A: Horizontal scaling and auto-scaling policies.

### Core Entities

4. **Q:** What are the three core entities?
   A: Users, Publishers, and Articles.

### API

5. **Q:** How should an optional region filter be designed?
   A: One endpoint: GET /feed?region=&cursor=&pageSize=.

6. **Q:** Why cursor-based pagination for feeds?
   A: Points to last seen item; inserts don't cause duplicates or skips.

7. **Q:** Why /feed instead of /feeds?
   A: /feeds can be confused with RSS source feeds.

### High Level Design

8. **Q:** Why separate Publisher and Author tables?
   A: Feed belongs to publisher (RSS URL, last scraped); authors write articles.

9. **Q:** What is the regional feed query pattern?
   A: SELECT * FROM articles WHERE region = ? ORDER BY createdAt DESC LIMIT n.

10. **Q:** What internal step should the RSS collector show?
    A: A parser extracting article metadata, image links, thumbnails from XML.

### Deep Dives

11. **Q:** What cursor is used for infinite scroll? (conflict)
    A: Takeaways: composite (createdAt, articleId); My Answers: monotonically increasing ULID.

12. **Q:** Why a composite cursor?
    A: Prevents duplicates and gaps when many articles share a timestamp.

13. **Q:** What member and score in the Redis feed sorted set? (conflict)
    A: Member article_id; score publish timestamp (Takeaways) vs ULID or its timestamp (My Answers).

14. **Q:** Why does article_id as member dedupe?
    A: Redis identifies members by value; repeat CDC updates the score.

15. **Q:** ZADD XX vs NX?
    A: XX updates existing members only; NX inserts only if absent.

16. **Q:** How do you keep thumbnail CDN hit rates high?
    A: Pre-generate fixed canonical sizes; encode size in the URL path.

17. **Q:** Why do dynamic per-request sizes hurt caching?
    A: Each unique URL becomes its own cache key; hit rates collapse.

18. **Q:** What is the scaling unit for regional feed cache?
    A: Read replicas per region, not just sharding.

19. **Q:** How much can one Redis replica serve?
    A: Roughly 100k requests per second.

## My Answers

### High Level Design

20. **Q:** What does the Data Collection Service do?
    A: Polls RSS on schedule, extracts metadata, stores thumbnails in object storage.

21. **Q:** Why separate collection from delivery?
    A: Optimize each independently for different requirements.

### Deep Dives

22. **Q:** Why ULIDs as cursors?
    A: Eliminate timestamp collisions; query IDs less than the cursor.

23. **Q:** How are feeds precomputed?
    A: CDC updates regional Redis sorted sets; reads use ZREVRANGE.

24. **Q:** How many articles per region are kept?
    A: The most recent 1,000–2,000.

25. **Q:** Why do late CDC events still order correctly?
    A: Score reflects publication time, not arrival time.

26. **Q:** How are out-of-order update events handled?
    A: Article payload in Redis hash with version; conditional HSET only if newer.

27. **Q:** How is the sorted set capped?
    A: ZREMRANGEBYRANK after every insert; background sweep cleans orphan hash keys.

28. **Q:** Failure mode during CDC catch-up?
    A: Articles in roughly right position with slightly stale metadata.

29. **Q:** Why were 3–6 hour polls unacceptable?
    A: Breaking news delays; target is within 30 minutes.

30. **Q:** How is freshness achieved?
    A: Publisher webhooks, frequent RSS polling for priority sources, scraping fallback.

31. **Q:** What is the primary change signal without RSS?
    A: sitemap.xml / news-sitemap.xml with lastmod timestamps.

32. **Q:** How are listing-page refetches made cheap?
    A: Conditional requests with If-Modified-Since / If-None-Match for 304s.

33. **Q:** What if publishers lack cache headers?
    A: Hash the extracted article-link section; skip parse if unchanged.

34. **Q:** What does CrawlState store?
    A: last_crawled_at, last_modified_header, etag_header, listing_page_hash, seen_article_urls.

35. **Q:** How are seen URLs stored?
    A: Bloom filter or small set per publisher.

36. **Q:** What does scraping still miss?
    A: Articles quickly buried below the fold before the next crawl.

37. **Q:** What thumbnail sizes are generated?
    A: 150x100 mobile, 300x200 desktop, 600x400 retina.

38. **Q:** How much does CDN caching reduce S3 requests?
    A: Over 90%.

39. **Q:** Who selects thumbnail size?
    A: The client, from all three URLs in the feed response.

40. **Q:** Why avoid Accept/User-Agent negotiation at the CDN?
    A: Fragments the cache across device variants.

41. **Q:** Trade-off of pre-rendering three sizes?
    A: ~3x storage and occasional wrong size, outweighed by CDN hit rate.

42. **Q:** Why long Cache-Control max-age on thumbnails?
    A: Objects never change once generated.

43. **Q:** How is 10M concurrent users handled?
    A: Regional cache masters plus read replicas; ~100 instances total.

44. **Q:** Why avoid sharding regional feeds?
    A: ~2000 articles fit entirely in memory.
