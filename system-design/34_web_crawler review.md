# Web Crawler — Review

## Key Takeaways to Remember

- **10B pages / 5 days ≈ 23,000 pages/sec**.
- **Crawl is a cycle**: extracted URLs go back to the frontier; define a stopping condition.
- **Politeness: robots.txt + centralized Redis per-domain rate limiter**.
- **Retries with backoff, then DLQ**.
- **Dedupe by content hash**, not just URL.
- **Fault tolerance via persistent queue/checkpoints**; adaptive recrawl priority.

## Key Takeaways

### Requirements

1. **Q:** Why does fault tolerance matter for crawlers?
   A: Crawls run days or weeks; crashes mustn't force re-crawling billions of pages.

2. **Q:** How is crawler fault tolerance achieved?
   A: Checkpointing or a persistent queue to resume.

3. **Q:** What is crawler politeness?
   A: Respect robots.txt and delay between requests to the same domain.

4. **Q:** What happens without politeness?
   A: IP bans or unintentional denial-of-service on targets.

5. **Q:** What throughput does 10B pages in 5 days require?
   A: Roughly 23,000 pages per second.

6. **Q:** What page size assumption is used?
   A: 2MB per page.

### Core Entities

7. **Q:** What are the two core entities?
   A: URL and WebPage (PageData).

8. **Q:** What does URL track?
   A: Page address with crawl status and last visited time.

9. **Q:** Are Domain and URL interchangeable?
   A: No; one domain has many URLs, each fetched independently.

### System Interface

10. **Q:** What are crawler input and output?
    A: Seed URLs in; extracted text and metadata out.

11. **Q:** What else does complete output include?
    A: URL, crawl timestamp, HTTP response metadata, outbound links.

12. **Q:** Why include those extra fields?
    A: For scheduling recrawls and building a search index.

### Data Flow

13. **Q:** What happens if extracted URLs aren't re-queued?
    A: Crawl dies after the seed URLs.

14. **Q:** Is crawler data flow linear?
    A: No; it's a cycle feeding extracted URLs back to the frontier.

15. **Q:** What is the crawl loop?
    A: Pull URL, DNS resolve, fetch HTML, store text, extract URLs, push to frontier.

### High Level Design

16. **Q:** Why must a crawler have a stopping condition?
    A: Otherwise it runs forever.

17. **Q:** Name common stopping conditions.
    A: Empty frontier, max pages crawled, or time limit reached.

18. **Q:** Where is extracted text stored?
    A: Blob storage like S3.

### Deep Dives

19. **Q:** What is a dead-letter queue?
    A: Queue for messages exceeding max retries, for inspection or discard.

20. **Q:** What is the retry pattern?
    A: Exponential backoff, max retry threshold, then DLQ.

21. **Q:** Why do local rate limiters fail when distributed?
    A: 50 instances' separate counters allow 50x the intended rate.

22. **Q:** What fixes distributed rate limiting?
    A: Centralized Redis per-domain counter checked before every request.

23. **Q:** Why isn't URL dedup enough?
    A: Different URLs can serve identical content.

24. **Q:** Where is content-hash dedup stored? (conflict)
    A: Takeaways: Redis Set, O(1) lookup; My Answers: URL metadata DB with indexed hash.

25. **Q:** Where should the content-hash check happen?
    A: In the Parser Worker, before storing and enqueuing outbound URLs.

26. **Q:** What signals set initial priority for new URLs?
    A: Linking domain authority, crawl depth, domain's observed change frequency.

27. **Q:** How does depth affect priority?
    A: Deeper URLs are statistically less valuable.

## My Answers

### High Level Design

28. **Q:** What are the main HLD components?
    A: Crawler fleet, frontier queue (Kafka or SQS), blob storage (S3/Azure Blob).

### Deep Dives

29. **Q:** How are failed downloads retried?
    A: SQS visibility timeout (~30 seconds) re-exposes unconsumed messages.

30. **Q:** How is robots.txt cached?
    A: In Redis domain metadata, fetched on first encounter.

31. **Q:** What per-domain rate limit is used? (conflict)
    A: Earlier: e.g., 10 requests per second; later: 1 request per second.

32. **Q:** How is the sliding window rate limiter built?
    A: Redis ZSET ratelimit:{domain}, timestamp scores.

33. **Q:** What does the Lua rate-limit script do?
    A: ZREMRANGEBYSCORE old, ZCARD, ZADD if under limit, else return oldest timestamp.

34. **Q:** How are inactive domain keys cleaned?
    A: TTL of 2–3 seconds.

35. **Q:** How is crawling parallelized?
    A: Many crawlers on SQS, autoscaled by queue depth.

36. **Q:** How is the queue partitioned? (conflict)
    A: One answer: all crawlers share one SQS queue; question premise: consistent hashing on domain.

37. **Q:** What makes a domain hot?
    A: URL count above a threshold, say 10,000.

38. **Q:** How are hot domains handled?
    A: Separate queue, partitioned by path prefix or URL hash; Redis limiter keeps politeness.

39. **Q:** What prevents idle crawlers?
    A: Work-stealing from an overflow queue.

40. **Q:** What is the freshness floor?
    A: Crawl every page about once a quarter.

41. **Q:** How are changing pages recrawled faster?
    A: Cron re-adds due pages; changedCount shortens the recrawl interval.

42. **Q:** What URL structure signals higher priority?
    A: Date patterns or /news/, /blog/, /breaking/.

43. **Q:** What signals lower priority?
    A: /about/, /privacy-policy/, /archive/.

44. **Q:** What default frequency for new URLs?
    A: Say, weekly, then adapted to observed changes.
