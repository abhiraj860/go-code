# Posts Search - Facebook — Review

## Key Takeaways to Remember

- **State eventual consistency explicitly** (indexed within ~1 minute).
- **Inverted index in Redis sorted sets**, presorted by recency and likes.
- **Power-of-2 approximate like updates + overfetch and re-sort at query time**.
- **Bigrams chosen by query frequency**, not post popularity.
- **Hot/cold tiering needs eviction policy AND fallback read path**.
- **Cursor (pageToken) pagination**; TTL caching + coalescing for hot queries.

## Key Takeaways

### Requirements

1. **Q:** How should eventual consistency be stated for search?
   A: As its own NFR: posts indexed within a short window, e.g., under 1 minute.

2. **Q:** Which two design areas does eventual consistency shape?
   A: The indexing pipeline and index data replication.

### Core Entities

3. **Q:** Why is Likes more than a social feature in search?
   A: It's a ranking signal for sorting results by popularity.

### API

4. **Q:** What pagination params do search endpoints need?
   A: pageSize plus pageToken in request; nextPageToken in response.

5. **Q:** Why cursor (pageToken) over offset (page=2)?
   A: Stays accurate when new posts are added; offsets skip or duplicate.

### High Level Design

6. **Q:** Counter table vs per-user likes table?
   A: Counter (post_id, like_count) is cheap but can't dedupe; per-user table supports dedup and richer queries.

7. **Q:** What columns does a per-user likes table have?
   A: user_id, post_id, created_at.

8. **Q:** What should be validated before incrementing a like?
   A: That the post_id exists, preventing orphaned data.

9. **Q:** How should sort parameters be described?
   A: Service sorts by createdAt or like_count per the request's sort field.

10. **Q:** What is the small-scale search baseline?
    A: Full table scan of post content in the Post DB.

### Deep Dives

11. **Q:** What two Redis roles exist in likes ranking?
    A: Counter per postID absorbing writes; ZSET per keyword read by search.

12. **Q:** How are counters and ZSETs connected?
    A: A periodic batch job syncs counter values into ZSET scores.

13. **Q:** When is the index updated for likes?
    A: Only when like count crosses powers of 2 (1, 2, 4, 8, 16...).

14. **Q:** Why is a second pass needed at query time?
    A: Index counts are approximate; re-sort top N with real-time counts.

15. **Q:** Where do real-time counts come from in the second pass? (conflict)
    A: Takeaways: Likes DB; My Answers: Like Cache (Redis) via MGET.

16. **Q:** What signals which bigrams to precompute? (conflict)
    A: Takeaways: query frequency, not post popularity; My Answers: query frequency plus post co-occurrence lift.

17. **Q:** Why not choose bigrams by post popularity?
    A: Popular posts' word pairs aren't necessarily frequently searched.

18. **Q:** What completes a hot/cold index tiering strategy?
    A: Both an eviction policy and a fallback read path.

19. **Q:** What drives eviction to S3?
    A: Recency (time since last queried) and frequency over a rolling window.

20. **Q:** What is the cold fallback read path? (conflict)
    A: Takeaways: on insufficient hot results, fetch S3 and merge; My Answers: on cold marker, load from S3.

## My Answers

### High Level Design

21. **Q:** How is like count made retrievable for sorting?
    A: Redis Like Cache of counts, recalculated on each like.

### Deep Dives

22. **Q:** How is keyword search scaled to trillions of posts?
    A: Reverse index of keywords to posts in Redis sorted sets.

23. **Q:** How many indexes per keyword?
    A: Two: presorted by creation time and by like count.

24. **Q:** What does the Ingestion service do?
    A: On post create or like, tokenizes posts and updates indexes.

25. **Q:** Complexity of sorted set updates and range queries?
    A: O(log N) updates; O(log N + M) range queries.

26. **Q:** Why is per-like index update expensive?
    A: Each like updates every keyword index containing the post.

27. **Q:** How much write reduction does approximation give?
    A: 90%+ (and ~99% for popular posts).

28. **Q:** How often does a post's index get updated?
    A: Roughly log₂(N) times instead of N.

29. **Q:** What score does a 100-like post have?
    A: 64, the last power of 2 crossed.

30. **Q:** What overfetch ratio is used?
    A: 2x (40 for 20), up to 3–4x for contested queries.

31. **Q:** How are multi-word queries handled?
    A: Prefer bigram index; else intersect individual word indexes.

32. **Q:** What threshold promotes a bigram?
    A: Say, 1000 queries per day.

33. **Q:** How are low-value bigrams avoided?
    A: Stopword list skips bigrams with common words.

34. **Q:** How is bigram count bounded?
    A: Cap at top 1 million; demote below threshold LRU-style.

35. **Q:** What share of bigrams carry most traffic?
    A: Top 1% account for 80%+ of multi-word queries.

36. **Q:** Why are many-result queries fast?
    A: Indexes are presorted; only the first N are needed.

37. **Q:** What caches popular queries at the edge?
    A: CDN with LRU eviction.

38. **Q:** What CDN TTLs are used for hot queries?
    A: ~30 seconds for likes sort; 10 seconds for recency sort.

39. **Q:** What local service cache TTL?
    A: 5 seconds.

40. **Q:** Why not invalidate on each write for hot queries?
    A: Broadcasting invalidations to all edges costs more than it helps.

41. **Q:** How is thundering herd handled?
    A: Request coalescing.

42. **Q:** How are hot queries kept warm?
    A: Refresh top 1000 every 20 seconds before TTL expiry.

43. **Q:** How does breaking content surface quickly?
    A: "Fresh posts override" cache of top 5 recent with 1-second TTL.

44. **Q:** How are keyword accesses tracked?
    A: Redis keyword_access:{keyword} counters with 30-day TTL.

45. **Q:** What threshold marks a keyword cold?
    A: Fewer than ~10 accesses in 7 days.

46. **Q:** Why leave a marker after eviction?
    A: Distinguishes cold-stored keywords from non-existent ones.

47. **Q:** What latency for cold fetches?
    A: Typically 100–500ms; SLO sub-100ms hot, sub-1s cold.

48. **Q:** When is a cold index promoted back?
    A: Queried multiple times (say 5) within the 1-hour TTL.

49. **Q:** How are posts for cold keywords ingested?
    A: A "cold updates queue" applied on next load.

50. **Q:** How much Redis memory does tiering save?
    A: 70–90%.
