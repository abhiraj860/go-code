# Web Crawler - Review

## Key Takeaways to Remember

- **10B pages / 5 days ≈ 23,000 pages/sec**.
- **Crawl is a cycle**: extracted URLs go back to the frontier; define a stopping condition.
- **Politeness: robots.txt + centralized Redis per-domain rate limiter**.
- **Retries with backoff, then DLQ**.
- **Dedupe by content hash**, not just URL.
- **Fault tolerance via persistent queue/checkpoints**; adaptive recrawl priority.

## Key Takeaways

### Requirements

1. Why does fault tolerance matter for crawlers?  
   Crawls run days or weeks; crashes mustn't force re-crawling billions of pages.

2. How is crawler fault tolerance achieved?  
   Checkpointing or a persistent queue to resume.

3. What is crawler politeness?  
   Respect robots.txt and delay between requests to the same domain.

4. What happens without politeness?  
   IP bans or unintentional denial-of-service on targets.

5. What throughput does 10B pages in 5 days require?  
   Roughly 23,000 pages per second.

6. What page size assumption is used?  
   2MB per page.

### Core Entities

7. What are the two core entities?  
   URL and WebPage (PageData).

8. What does URL track?  
   Page address with crawl status and last visited time.

9. Are Domain and URL interchangeable?  
   No; one domain has many URLs, each fetched independently.

### System Interface

10. What are crawler input and output?  
    Seed URLs in; extracted text and metadata out.

11. What else does complete output include?  
    URL, crawl timestamp, HTTP response metadata, outbound links.

12. Why include those extra fields?  
    For scheduling recrawls and building a search index.

### Data Flow

13. What happens if extracted URLs aren't re-queued?  
    Crawl dies after the seed URLs.

14. Is crawler data flow linear?  
    No; it's a cycle feeding extracted URLs back to the frontier.

15. What is the crawl loop?  
    Pull URL, DNS resolve, fetch HTML, store text, extract URLs, push to frontier.

### High Level Design

16. Why must a crawler have a stopping condition?  
    Otherwise it runs forever.

17. Name common stopping conditions.  
    Empty frontier, max pages crawled, or time limit reached.

18. Where is extracted text stored?  
    Blob storage like S3.

### Deep Dives

19. What is a dead-letter queue?  
    Queue for messages exceeding max retries, for inspection or discard.

20. What is the retry pattern?  
    Exponential backoff, max retry threshold, then DLQ.

21. Why do local rate limiters fail when distributed?  
    50 instances' separate counters allow 50x the intended rate.

22. What fixes distributed rate limiting?  
    Centralized Redis per-domain counter checked before every request.

23. Why isn't URL dedup enough?  
    Different URLs can serve identical content.

24. Where is content-hash dedup stored? (conflict)  
    Takeaways: Redis Set, O(1) lookup; My Answers: URL metadata DB with indexed hash.

25. Where should the content-hash check happen?  
    In the Parser Worker, before storing and enqueuing outbound URLs.

26. What signals set initial priority for new URLs?  
    Linking domain authority, crawl depth, domain's observed change frequency.

27. How does depth affect priority?  
    Deeper URLs are statistically less valuable.

## My Answers

### High Level Design

28. What are the main HLD components?  
    Crawler fleet, frontier queue (Kafka or SQS), blob storage (S3/Azure Blob).

### Deep Dives

29. How are failed downloads retried?  
    SQS visibility timeout (~30 seconds) re-exposes unconsumed messages.

30. How is robots.txt cached?  
    In Redis domain metadata, fetched on first encounter.

31. What per-domain rate limit is used? (conflict)  
    Earlier: e.g., 10 requests per second; later: 1 request per second.

32. How is the sliding window rate limiter built?  
    Redis ZSET ratelimit:{domain}, timestamp scores.

33. What does the Lua rate-limit script do?  
    ZREMRANGEBYSCORE old, ZCARD, ZADD if under limit, else return oldest timestamp.

34. How are inactive domain keys cleaned?  
    TTL of 2–3 seconds.

35. How is crawling parallelized?  
    Many crawlers on SQS, autoscaled by queue depth.

36. How is the queue partitioned? (conflict)  
    One answer: all crawlers share one SQS queue; question premise: consistent hashing on domain.

37. What makes a domain hot?  
    URL count above a threshold, say 10,000.

38. How are hot domains handled?  
    Separate queue, partitioned by path prefix or URL hash; Redis limiter keeps politeness.

39. What prevents idle crawlers?  
    Work-stealing from an overflow queue.

40. What is the freshness floor?  
    Crawl every page about once a quarter.

41. How are changing pages recrawled faster?  
    Cron re-adds due pages; changedCount shortens the recrawl interval.

42. What URL structure signals higher priority?  
    Date patterns or /news/, /blog/, /breaking/.

43. What signals lower priority?  
    /about/, /privacy-policy/, /archive/.

44. What default frequency for new URLs?  
    Say, weekly, then adapted to observed changes.
