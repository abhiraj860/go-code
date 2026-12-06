# Posts Search - Facebook - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - FB Post Search</b></summary>

![FB Post Search design](../z_assets/designs/27_posts_search_facebook/design.jpg)

</details>
<details>
<summary><b>Solution - FB Post Search</b></summary>

![FB Post Search solution](../z_assets/designs/27_posts_search_facebook/solution.jpg)

**Diagram (full resolution):**

![FB Post Search solution diagram](../z_assets/designs/27_posts_search_facebook/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. How should eventual consistency be stated for search?  
   As its own NFR: posts indexed within a short window, e.g., under 1 minute.

2. Which two design areas does eventual consistency shape?  
   The indexing pipeline and index data replication.

### Core Entities

3. Why is Likes more than a social feature in search?  
   It's a ranking signal for sorting results by popularity.

### API

4. What pagination params do search endpoints need?  
   pageSize plus pageToken in request; nextPageToken in response.

5. Why cursor (pageToken) over offset (page=2)?  
   Stays accurate when new posts are added; offsets skip or duplicate.

### High Level Design

6. Counter table vs per-user likes table?  
   Counter (post_id, like_count) is cheap but can't dedupe; per-user table supports dedup and richer queries.

7. What columns does a per-user likes table have?  
   user_id, post_id, created_at.

8. What should be validated before incrementing a like?  
   That the post_id exists, preventing orphaned data.

9. How should sort parameters be described?  
   Service sorts by createdAt or like_count per the request's sort field.

10. What is the small-scale search baseline?  
    Full table scan of post content in the Post DB.

> **Key takeaway:** State indexing lag as an explicit NFR (under 1 minute); likes are a ranking signal; use pageToken cursors; a per-user likes table enables dedup unlike a bare counter; validate post existence before liking; the baseline is a full scan.

### Deep Dives

11. What two Redis roles exist in likes ranking?  
    Counter per postID absorbing writes; ZSET per keyword read by search.

12. How are counters and ZSETs connected?  
    A periodic batch job syncs counter values into ZSET scores.

13. When is the index updated for likes?  
    Only when like count crosses powers of 2 (1, 2, 4, 8, 16...).

14. Why is a second pass needed at query time?  
    Index counts are approximate; re-sort top N with real-time counts.

15. Where do real-time counts come from in the second pass? (conflict)  
    Takeaways: Likes DB; My Answers: Like Cache (Redis) via MGET.

16. What signals which bigrams to precompute? (conflict)  
    Takeaways: query frequency, not post popularity; My Answers: query frequency plus post co-occurrence lift.

17. Why not choose bigrams by post popularity?  
    Popular posts' word pairs aren't necessarily frequently searched.

18. What completes a hot/cold index tiering strategy?  
    Both an eviction policy and a fallback read path.

19. What drives eviction to S3?  
    Recency (time since last queried) and frequency over a rolling window.

20. What is the cold fallback read path? (conflict)  
    Takeaways: on insufficient hot results, fetch S3 and merge; My Answers: on cold marker, load from S3.

> **Key takeaway:** Redis counters absorb likes and a batch job syncs keyword ZSET scores only at powers-of-2 crossings, with a second-pass re-sort of the top N on real counts; precompute bigrams by query frequency not post popularity; hot/cold tiering needs both an eviction policy (recency + frequency) and a cold fallback path.

## My Answers

### High Level Design

21. How is like count made retrievable for sorting?  
    Redis Like Cache of counts, recalculated on each like.

### Deep Dives

22. How is keyword search scaled to trillions of posts?  
    Reverse index of keywords to posts in Redis sorted sets.

23. How many indexes per keyword?  
    Two: presorted by creation time and by like count.

24. What does the Ingestion service do?  
    On post create or like, tokenizes posts and updates indexes.

25. Complexity of sorted set updates and range queries?  
    O(log N) updates; O(log N + M) range queries.

26. Why is per-like index update expensive?  
    Each like updates every keyword index containing the post.

27. How much write reduction does approximation give?  
    90%+ (and ~99% for popular posts).

28. How often does a post's index get updated?  
    Roughly log₂(N) times instead of N.

29. What score does a 100-like post have?  
    64, the last power of 2 crossed.

30. What overfetch ratio is used?  
    2x (40 for 20), up to 3–4x for contested queries.

31. How are multi-word queries handled?  
    Prefer bigram index; else intersect individual word indexes.

> **Key takeaway:** Scale keyword search with an inverted index in Redis sorted sets, two per keyword (recency and likes), updated by an ingestion service; log-scale approximation cuts likes writes by 90%+, so overfetch 2-4x and re-rank, preferring bigram indexes over intersections for multi-word queries.

32. What threshold promotes a bigram?  
    Say, 1000 queries per day.

33. How are low-value bigrams avoided?  
    Stopword list skips bigrams with common words.

34. How is bigram count bounded?  
    Cap at top 1 million; demote below threshold LRU-style.

35. What share of bigrams carry most traffic?  
    Top 1% account for 80%+ of multi-word queries.

36. Why are many-result queries fast?  
    Indexes are presorted; only the first N are needed.

37. What caches popular queries at the edge?  
    CDN with LRU eviction.

38. What CDN TTLs are used for hot queries?  
    ~30 seconds for likes sort; 10 seconds for recency sort.

39. What local service cache TTL?  
    5 seconds.

40. Why not invalidate on each write for hot queries?  
    Broadcasting invalidations to all edges costs more than it helps.

41. How is thundering herd handled?  
    Request coalescing.

> **Key takeaway:** Promote bigrams above a query threshold, skip stopwords, cap at the top ~1M with LRU demotion; presorted indexes keep big queries cheap; cache hot queries at the CDN and service with short TTLs instead of write invalidation, and coalesce requests.

42. How are hot queries kept warm?  
    Refresh top 1000 every 20 seconds before TTL expiry.

43. How does breaking content surface quickly?  
    "Fresh posts override" cache of top 5 recent with 1-second TTL.

44. How are keyword accesses tracked?  
    Redis keyword_access:{keyword} counters with 30-day TTL.

45. What threshold marks a keyword cold?  
    Fewer than ~10 accesses in 7 days.

46. Why leave a marker after eviction?  
    Distinguishes cold-stored keywords from non-existent ones.

47. What latency for cold fetches?  
    Typically 100–500ms; SLO sub-100ms hot, sub-1s cold.

48. When is a cold index promoted back?  
    Queried multiple times (say 5) within the 1-hour TTL.

49. How are posts for cold keywords ingested?  
    A "cold updates queue" applied on next load.

50. How much Redis memory does tiering save?  
    70–90%.

> **Key takeaway:** Proactively refresh the hottest queries, overlay a fresh-posts cache for breaking news, track keyword access to evict cold ones to S3 with a marker, promote back on repeated hits, queue updates for cold keywords, and save 70-90% Redis memory within hot/cold SLOs.
