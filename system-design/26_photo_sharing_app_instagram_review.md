# Photo Sharing App - Instagram - Review

## Key Takeaways to Remember

- **Upload latency ≠ delivery latency**; images <200ms, video start <1s via CDN.
- **Hybrid feed**: fan-out on write for regular users, read-time merge for celebrities.
- **Return media URLs, not files**.
- **Direct-to-S3 multipart uploads** with server-driven completion.
- **Viral content: request collapsing, origin shield, cache warming**.

## Key Takeaways

### Requirements

1. Upload latency vs media delivery latency?  
   Separate concerns; upload happens once, viewing happens on every scroll.

2. Which latency is more critical for browsing?  
   Media delivery latency.

3. What delivery targets are given?  
   Images under 200ms; video start under 1 second.

4. How is fast media delivery achieved?  
   CDNs caching media close to users, separate from upload infrastructure.

### Core Entities

5. What are Instagram's core entities?  
   Users, Posts, Media, and Follows.

6. Why is a Follow entity essential?  
   The feed depends on the social graph to pick posts.

7. What two entity kinds should social designs identify?  
   Content entities (users, posts, media) and relationship entities (follows, likes, comments).

### API

8. Why must feed endpoints paginate?  
   Feeds grow unbounded; loading everything causes performance issues and timeouts.

9. /follow or /follows?  
   /follows; plural nouns represent collections.

10. Where should user identity come from?  
    JWT/session token in authorization header, not URL userId.

### High Level Design

11. How should multiple media per post be modeled?  
    An array or separate media table, not a single mediaLink field.

12. Should feeds return media files or URLs?  
    URLs (e.g., S3 links); clients fetch media separately with better caching.

13. What makes fan-out on read efficient?  
    Indexes on lookup columns like followerID.

14. How to clarify multi-table service boundaries?  
    Either direct DB access to both tables, or call other services via APIs.

### Deep Dives

15. How is unfollow handled in precomputed feeds? (conflict)  
    Takeaways: invalidate and rebuild lazily; My Answers: ZREM unfollowed user's posts.

16. What does S3 multipart upload give for files up to 4GB?  
    Independent chunk retries; resume from failed chunk.

17. What is CDN request collapsing?  
    Only one request reaches origin when thousands request the same uncached content.

18. What does request collapsing prevent?  
    Cache miss storms overwhelming S3 when viral content appears.

19. When should cache warming trigger?  
    Proactively on early viral signals like rapid view count increases.

## My Answers

### High Level Design

20. What does the Post Service store?  
    Metadata (user ID, timestamp, caption) in DB; media in S3 by reference.

21. Are Instagram follows bidirectional?  
    No; one-way.

22. What indexes support fan-out on read?  
    Followers on follower_id; Posts on user_id and creation_time.

### Deep Dives

23. What celebrity threshold is used?  
    100,000 followers.

24. How are regular vs celebrity posts delivered?  
    Regular: fan-out on write to Redis; celebrity: fan-out on read, merged.

25. How are feeds stored in Redis?  
    Sorted sets: post IDs as members, timestamps as scores.

26. What happens on follow?  
    Async job adds followee's last ~100 posts via ZADD.

27. What if the cache update fails?  
    Mark feed "stale"; next read triggers full rebuild.

28. How is follow-then-read race handled?  
    Feed version counter; mismatch with follow set version triggers rebuild.

29. How are bursty follow/unfollow ops handled?  
    Batch through a queue to avoid overwhelming Redis.

30. How are 4GB videos uploaded?  
    Pre-signed S3 multipart URLs; 5–10MB chunks uploaded in parallel.

31. How is upload completion tracked?  
    S3 event notifications trigger Lambda to mark post 'complete'.

32. Why server-driven completion?  
    More reliable than trusting clients to report completion.

33. How is media optimized for delivery?  
    Multiple resolutions/formats (e.g., WebP) and video quality levels for adaptive streaming.

34. How does the CDN pick variants?  
    Device capabilities and connection speed via headers and bandwidth estimation.

35. Why long CDN TTLs for video?  
    Posts are immutable once published; 24 hours or more.

36. What is origin shield?  
    Intermediate cache consolidating 200+ edge requests through regional shields.

37. What triggers predictive warming?  
    View rate climbing rapidly, say 1000+ views per minute.

38. How is metadata thundering herd handled?  
    Redis post:{post_id} cache with request coalescing to the DB.

39. How is bandwidth pressure reduced during spikes?  
    Prioritize lower bitrate adaptive streams temporarily.

40. What does the circuit breaker do under origin strain?  
    Serve slightly stale metadata rather than fail, favoring availability.
