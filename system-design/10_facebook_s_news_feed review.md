# Facebook's News Feed — Review

## Key Takeaways to Remember

- **Feeds are AP**: stale by seconds is fine, failing to load is not (<500ms).
- **Model Follow as its own join table**; index follows on followerId, posts on (userId, createdAt).
- **Fan-out on write via async workers** into precomputed per-user feeds.
- **Celebrity problem → hybrid**: skip fan-out above a threshold (e.g., 100k) and merge at read time.
- **Hot posts need replication, not just sharding**.
- **Cursor = timestamp + post id** to break timestamp ties.

## Key Takeaways

### Requirements

1. **Q:** Availability or consistency for social feeds?
   A: Availability (AP); a few seconds stale is fine, a failed load is not.

2. **Q:** What latency target suits a social feed?
   A: Under 500ms end-to-end.

3. **Q:** What read throughput should you plan for?
   A: Tens of thousands of reads per second; views far outnumber posts.

4. **Q:** What is the celebrity/hotspot problem?
   A: One post from a user with millions of followers causes massive fan-out writes.

5. **Q:** How is the celebrity problem typically solved?
   A: Hybrid push-pull delivery instead of pure fan-out on write.

### Core Entities

6. **Q:** What are the three core entities?
   A: Users, Posts, and Follows.

7. **Q:** Why model Follow as its own entity?
   A: Join table (follower_id, followee_id) makes social-graph queries simple, not nested parsing.

### API

8. **Q:** Which endpoint for follow/unfollow?
   A: PUT /users/:userId/followers instead of POST /follows.

9. **Q:** Why PUT for follows?
   A: PUT signals idempotency; double-clicking follow shouldn't duplicate relationships.

10. **Q:** Where does the poster's identity come from?
    A: The Authorization header token; body identity is a security risk.

11. **Q:** Why include nextCursor in responses?
    A: Tells the client whether more pages exist and what token to send.

12. **Q:** Why avoid both GET /feeds and GET /feeds/:userId?
    A: Duplicate endpoints confuse callers and hurt maintainability; consolidate.

### High Level Design

13. **Q:** What columns should the follows table have?
    A: followerId and followedUserId as separate columns.

14. **Q:** What indexes support feed queries?
    A: follows on followerId; posts on (userId, createdAt).

15. **Q:** What should the pagination cursor be? (conflict)
    A: Takeaways: timestamp plus post id; My Answers: timestamp of oldest post only.

16. **Q:** Why add post id to the cursor?
    A: Avoids edge cases where multiple posts share the same timestamp.

### Deep Dives

17. **Q:** Sharding vs replication for hot content?
    A: Sharding spreads different keys; replication spreads one hot key's reads. Hot content needs replication.

18. **Q:** Async workers or cron for feed precomputation?
    A: Async workers on post creation; cron leaves feeds stale for minutes.

19. **Q:** How does the hybrid celebrity model work?
    A: Skip fan-out above threshold; merge precomputed feed with live celebrity query at read.

20. **Q:** How is the precomputed feed table modeled?
    A: Rows of (userId, postId) ordered by time—a per-user inbox of post IDs.

## My Answers

### High Level Design

21. **Q:** What does the Post Service store?
    A: Post metadata (user ID, timestamp, content) in DynamoDB.

22. **Q:** Are follows bidirectional?
    A: No; follows are one-way, unlike Facebook friendships.

23. **Q:** How is the Follow table keyed?
    A: Partition key userFollowing, sort key userFollowed, plus GSI for reverse lookups.

24. **Q:** How does the naive feed read work?
    A: Query follows, fetch recent posts per followee, merge and sort chronologically.

25. **Q:** What index supports fetching posts by user?
    A: GSI on Posts: partition creatorID, sort createdAt.

26. **Q:** What is the scaling problem of naive feed reads?
    A: Users following many accounts.

27. **Q:** How does timestamp cursor pagination work?
    A: Return oldest timestamp as cursor; next request fetches posts older than it.

### Deep Dives

28. **Q:** How do you serve feeds for users following thousands?
    A: Fan-out on write into a PrecomputedFeed table via async workers.

29. **Q:** What is the precomputed feed storage estimate?
    A: About 2TB: 2B users × 200 posts × 10 bytes per post ID.

30. **Q:** What problem does fan-out on write create?
    A: Write amplification when popular users post to millions.

31. **Q:** What celebrity threshold is used?
    A: E.g., 100,000 followers.

32. **Q:** What is the trade-off of the hybrid approach?
    A: Slightly more complex read logic, but prevents write overload.

33. **Q:** How are viral "hot posts" cached?
    A: Multiple independent cache instances with LRU, all serving the same content.

34. **Q:** Why not shard the cache by post ID?
    A: Viral posts create hot spots on one shard.

35. **Q:** Cost of redundant caches?
    A: Duplicate data and up to N DB requests per viral post instead of 1.

36. **Q:** Why can hot posts use long TTLs?
    A: Posts are rarely edited after creation.

37. **Q:** How does the redundant cache scale?
    A: Add cache instances horizontally without resharding.
