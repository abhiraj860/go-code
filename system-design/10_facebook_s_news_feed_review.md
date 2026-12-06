# Facebook's News Feed - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - FB News Feed</b></summary>

![FB News Feed design](../z_assets/designs/10_facebook_s_news_feed/design.jpg)

</details>
<details>
<summary><b>Solution - FB News Feed</b></summary>

![FB News Feed solution](../z_assets/designs/10_facebook_s_news_feed/solution.jpg)

**Diagram (full resolution):**

![FB News Feed solution diagram](../z_assets/designs/10_facebook_s_news_feed/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Availability or consistency for social feeds?  
   Availability (AP); a few seconds stale is fine, a failed load is not.

2. What latency target suits a social feed?  
   Under 500ms end-to-end.

3. What read throughput should you plan for?  
   Tens of thousands of reads per second; views far outnumber posts.

4. What is the celebrity/hotspot problem?  
   One post from a user with millions of followers causes massive fan-out writes.

5. How is the celebrity problem typically solved?  
   Hybrid push-pull delivery instead of pure fan-out on write.

### Core Entities

6. What are the three core entities?  
   Users, Posts, and Follows.

7. Why model Follow as its own entity?  
   Join table (follower_id, followee_id) makes social-graph queries simple, not nested parsing.

> **Key takeaway:** Feeds favor availability with under-500ms latency and read-heavy throughput; the celebrity fan-out problem is solved with hybrid push-pull; entities are Users, Posts and Follows (as a join table).

### API

8. Which endpoint for follow/unfollow?  
   PUT /users/:userId/followers instead of POST /follows.

9. Why PUT for follows?  
   PUT signals idempotency; double-clicking follow shouldn't duplicate relationships.

10. Where does the poster's identity come from?  
    The Authorization header token; body identity is a security risk.

11. Why include nextCursor in responses?  
    Tells the client whether more pages exist and what token to send.

12. Why avoid both GET /feeds and GET /feeds/:userId?  
    Duplicate endpoints confuse callers and hurt maintainability; consolidate.

### High Level Design

13. What columns should the follows table have?  
    followerId and followedUserId as separate columns.

14. What indexes support feed queries?  
    follows on followerId; posts on (userId, createdAt).

15. What should the pagination cursor be? (conflict)  
    Takeaways: timestamp plus post id; My Answers: timestamp of oldest post only.

16. Why add post id to the cursor?  
    Avoids edge cases where multiple posts share the same timestamp.

> **Key takeaway:** Use idempotent PUT for follows, take identity from the auth header, return nextCursor, consolidate duplicate endpoints, index follows by followerId and posts by (userId, createdAt), and use timestamp + post id cursors to break ties.

### Deep Dives

17. Sharding vs replication for hot content?  
    Sharding spreads different keys; replication spreads one hot key's reads. Hot content needs replication.

18. Async workers or cron for feed precomputation?  
    Async workers on post creation; cron leaves feeds stale for minutes.

19. How does the hybrid celebrity model work?  
    Skip fan-out above threshold; merge precomputed feed with live celebrity query at read.

20. How is the precomputed feed table modeled?  
    Rows of (userId, postId) ordered by time-a per-user inbox of post IDs.

## My Answers

### High Level Design

21. What does the Post Service store?  
    Post metadata (user ID, timestamp, content) in DynamoDB.

22. Are follows bidirectional?  
    No; follows are one-way, unlike Facebook friendships.

23. How is the Follow table keyed?  
    Partition key userFollowing, sort key userFollowed, plus GSI for reverse lookups.

24. How does the naive feed read work?  
    Query follows, fetch recent posts per followee, merge and sort chronologically.

25. What index supports fetching posts by user?  
    GSI on Posts: partition creatorID, sort createdAt.

26. What is the scaling problem of naive feed reads?  
    Users following many accounts.

27. How does timestamp cursor pagination work?  
    Return oldest timestamp as cursor; next request fetches posts older than it.

> **Key takeaway:** Hot content needs replication not sharding; precompute feeds with async workers on post creation, skipping fan-out for celebrities and merging them at read; one-way follows keyed with a GSI for reverse lookup; naive pull-and-merge breaks for users following many accounts.

### Deep Dives

28. How do you serve feeds for users following thousands?  
    Fan-out on write into a PrecomputedFeed table via async workers.

29. What is the precomputed feed storage estimate?  
    About 2TB: 2B users × 200 posts × 10 bytes per post ID.

30. What problem does fan-out on write create?  
    Write amplification when popular users post to millions.

31. What celebrity threshold is used?  
    E.g., 100,000 followers.

32. What is the trade-off of the hybrid approach?  
    Slightly more complex read logic, but prevents write overload.

33. How are viral "hot posts" cached?  
    Multiple independent cache instances with LRU, all serving the same content.

34. Why not shard the cache by post ID?  
    Viral posts create hot spots on one shard.

35. Cost of redundant caches?  
    Duplicate data and up to N DB requests per viral post instead of 1.

36. Why can hot posts use long TTLs?  
    Posts are rarely edited after creation.

37. How does the redundant cache scale?  
    Add cache instances horizontally without resharding.

> **Key takeaway:** Fan-out on write into a ~2TB precomputed feed table, with a follower threshold (~100k) to avoid write amplification; serve viral posts from redundant LRU caches with long TTLs (not post-id sharding) that scale horizontally.
