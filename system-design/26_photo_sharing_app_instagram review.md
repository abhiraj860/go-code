# Photo Sharing App - Instagram — Review

## Key Takeaways to Remember

- **Upload latency ≠ delivery latency**; images <200ms, video start <1s via CDN.
- **Hybrid feed**: fan-out on write for regular users, read-time merge for celebrities.
- **Return media URLs, not files**.
- **Direct-to-S3 multipart uploads** with server-driven completion.
- **Viral content: request collapsing, origin shield, cache warming**.

## Key Takeaways

### Requirements

1. **Q:** Upload latency vs media delivery latency?
   A: Separate concerns; upload happens once, viewing happens on every scroll.

2. **Q:** Which latency is more critical for browsing?
   A: Media delivery latency.

3. **Q:** What delivery targets are given?
   A: Images under 200ms; video start under 1 second.

4. **Q:** How is fast media delivery achieved?
   A: CDNs caching media close to users, separate from upload infrastructure.

### Core Entities

5. **Q:** What are Instagram's core entities?
   A: Users, Posts, Media, and Follows.

6. **Q:** Why is a Follow entity essential?
   A: The feed depends on the social graph to pick posts.

7. **Q:** What two entity kinds should social designs identify?
   A: Content entities (users, posts, media) and relationship entities (follows, likes, comments).

### API

8. **Q:** Why must feed endpoints paginate?
   A: Feeds grow unbounded; loading everything causes performance issues and timeouts.

9. **Q:** /follow or /follows?
   A: /follows; plural nouns represent collections.

10. **Q:** Where should user identity come from?
    A: JWT/session token in authorization header, not URL userId.

### High Level Design

11. **Q:** How should multiple media per post be modeled?
    A: An array or separate media table, not a single mediaLink field.

12. **Q:** Should feeds return media files or URLs?
    A: URLs (e.g., S3 links); clients fetch media separately with better caching.

13. **Q:** What makes fan-out on read efficient?
    A: Indexes on lookup columns like followerID.

14. **Q:** How to clarify multi-table service boundaries?
    A: Either direct DB access to both tables, or call other services via APIs.

### Deep Dives

15. **Q:** How is unfollow handled in precomputed feeds? (conflict)
    A: Takeaways: invalidate and rebuild lazily; My Answers: ZREM unfollowed user's posts.

16. **Q:** What does S3 multipart upload give for files up to 4GB?
    A: Independent chunk retries; resume from failed chunk.

17. **Q:** What is CDN request collapsing?
    A: Only one request reaches origin when thousands request the same uncached content.

18. **Q:** What does request collapsing prevent?
    A: Cache miss storms overwhelming S3 when viral content appears.

19. **Q:** When should cache warming trigger?
    A: Proactively on early viral signals like rapid view count increases.

## My Answers

### High Level Design

20. **Q:** What does the Post Service store?
    A: Metadata (user ID, timestamp, caption) in DB; media in S3 by reference.

21. **Q:** Are Instagram follows bidirectional?
    A: No; one-way.

22. **Q:** What indexes support fan-out on read?
    A: Followers on follower_id; Posts on user_id and creation_time.

### Deep Dives

23. **Q:** What celebrity threshold is used?
    A: 100,000 followers.

24. **Q:** How are regular vs celebrity posts delivered?
    A: Regular: fan-out on write to Redis; celebrity: fan-out on read, merged.

25. **Q:** How are feeds stored in Redis?
    A: Sorted sets: post IDs as members, timestamps as scores.

26. **Q:** What happens on follow?
    A: Async job adds followee's last ~100 posts via ZADD.

27. **Q:** What if the cache update fails?
    A: Mark feed "stale"; next read triggers full rebuild.

28. **Q:** How is follow-then-read race handled?
    A: Feed version counter; mismatch with follow set version triggers rebuild.

29. **Q:** How are bursty follow/unfollow ops handled?
    A: Batch through a queue to avoid overwhelming Redis.

30. **Q:** How are 4GB videos uploaded?
    A: Pre-signed S3 multipart URLs; 5–10MB chunks uploaded in parallel.

31. **Q:** How is upload completion tracked?
    A: S3 event notifications trigger Lambda to mark post 'complete'.

32. **Q:** Why server-driven completion?
    A: More reliable than trusting clients to report completion.

33. **Q:** How is media optimized for delivery?
    A: Multiple resolutions/formats (e.g., WebP) and video quality levels for adaptive streaming.

34. **Q:** How does the CDN pick variants?
    A: Device capabilities and connection speed via headers and bandwidth estimation.

35. **Q:** Why long CDN TTLs for video?
    A: Posts are immutable once published; 24 hours or more.

36. **Q:** What is origin shield?
    A: Intermediate cache consolidating 200+ edge requests through regional shields.

37. **Q:** What triggers predictive warming?
    A: View rate climbing rapidly, say 1000+ views per minute.

38. **Q:** How is metadata thundering herd handled?
    A: Redis post:{post_id} cache with request coalescing to the DB.

39. **Q:** How is bandwidth pressure reduced during spikes?
    A: Prioritize lower bitrate adaptive streams temporarily.

40. **Q:** What does the circuit breaker do under origin strain?
    A: Serve slightly stale metadata rather than fail, favoring availability.
