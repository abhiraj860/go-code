# Live Comments System - Facebook - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - FB Live Comments</b></summary>

![FB Live Comments design](../z_assets/designs/15_live_comments_system_facebook/design.jpg)

</details>
<details>
<summary><b>Solution - FB Live Comments</b></summary>

![FB Live Comments solution](../z_assets/designs/15_live_comments_system_facebook/solution.jpg)

**Diagram (full resolution):**

![FB Live Comments solution diagram](../z_assets/designs/15_live_comments_system_facebook/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What latency threshold feels live for comments?  
   200ms; above it feels laggy.

2. Which consistency suits comment creation?  
   Eventual consistency.

3. Why not strong consistency for comments?  
   Coordinating writes before confirming adds latency and reduces availability.

4. What scale numbers anchor the design?  
   1M+ concurrent viewers and 1K+ comments per second.

### Core Entities

5. What are the three core entities?  
   User, Live Video, and Comment.

### API

6. Why cursor over offset pagination for live feeds?  
   New items shift offsets, causing duplicates or skipped items.

7. What marks the cursor position?  
   last_seen_id or last_comment_id.

8. Should userId come in the body for authenticated actions?  
   No; derive from JWT/session to prevent spoofing.

> **Key takeaway:** Live comments need ~200ms latency with eventual consistency at 1M+ viewers and 1K+ comments/s; entities are User, Live Video and Comment; use cursor pagination and take userId from the token.

### High Level Design

9. What must a polling client send?  
   A cursor like last_seen_comment_id or a timestamp to get only newer comments.

10. How should comment cache keys be structured?  
    comments:{liveVideoId}, sorted by creation time or comment ID.

11. What does a new viewer load initially?  
    Most recent N comments (e.g., 50); older history on scroll.

### Deep Dives

12. Does SSE reconnect recover missed events by itself?  
    No; events need IDs and the server must replay from Last-Event-ID.

13. How does SSE Last-Event-ID work?  
    Server tags events via 'id:'; browser sends Last-Event-ID header on reconnect.

14. Where is the replay buffer kept? (conflict)  
    Takeaways: Redis list/sorted set with TTL; My Answers: per-instance in-memory ~5 minutes.

15. What if the replay buffer TTL expired?  
    Fall back to paginated GET (My Answers: DynamoDB) to fill the gap.

16. How are SSE servers scaled horizontally?  
    Consistent hashing on video ID routes all viewers of a video to one server.

17. Which pub/sub channels does each server subscribe to?  
    Only for videos with connected viewers; unsubscribe when the last disconnects.

18. How is a real-time server failure handled?  
    LB drains gracefully for planned removal; clients reconnect with Last-Event-ID.

19. Who reconnects when a node fails with consistent hashing?  
    Only viewers whose video IDs map to the affected node.

> **Key takeaway:** Poll with a last-seen cursor, cache recent comments per video, load the latest N on join; SSE needs event ids and server replay from Last-Event-ID (buffer in Redis, fall back to paginated GET); route viewers of a video to one server by consistent hashing and subscribe only to active videos.

## My Answers

### High Level Design

20. How are comments stored?  
    DynamoDB with video ID partition key and timestamp sort key.

21. How is comment history paginated?  
    GET /comments/:liveVideoId with limit (e.g., 50) and timestamp cursor.

22. How does basic polling work?  
    GET ...?after={lastSeenTimestamp} every 3 seconds.

23. Downsides of polling?  
    Unnecessary load when no new comments and no true real-time updates.

### Deep Dives

> **Key takeaway:** Store comments in DynamoDB (video id partition, timestamp sort) with timestamp-cursor pagination; naive 3-second polling works but wastes load and isn't truly real time.

24. Why SSE over WebSockets for comments?  
    One-way server push, lighter, auto-reconnect, standard HTTP.

25. What limits the single-server SSE design?  
    All users must connect to the same server.

26. How are SSE event IDs formed?  
    Timestamp plus sequence number, monotonically increasing (e.g., 1716123456789-001).

27. How does reconnect to a different server still recover?  
    All servers query the same DynamoDB backend.

28. How is replay capped for long disconnections?  
    Limit to ~200 missed comments and tell the user some were missed.

29. Why a 15-second heartbeat?  
    Lets clients detect dead connections quickly and reconnect.

30. How does Redis pub/sub partition messages?  
    One channel per videoId.

31. Why route same-video viewers to one cluster?  
    Reduces topics each messaging instance subscribes to.

> **Key takeaway:** SSE beats WebSockets for one-way push; monotonic timestamp+sequence event ids let any server replay from the shared DB, cap replay for long gaps, heartbeat every 15s, and use one Redis pub/sub channel per video with co-located viewers.

32. What does decoupling delivery from persistence give?  
    Efficient, scalable real-time distribution.

33. What coordinates the hash ring?  
    Zookeeper holds authoritative ring topology; servers register on startup.

34. How many virtual nodes per server?  
    Say, 150.

35. How many videos move when a server is added?  
    Approximately 1/N.

36. How is a server addition handed off gracefully?  
    Old server drains existing viewers; new connections route to new server.

37. How is server removal detected?  
    Zookeeper ephemeral node expiration broadcasts topology change.

38. How is load shifted smoothly to a new server?  
    Weighted virtual nodes, increasing weight over a few minutes.

39. How are very hot videos handled?  
    Pin to high-capacity servers, opting out of consistent hashing.

> **Key takeaway:** Decouple delivery from persistence; ZooKeeper holds the consistent-hash ring (~150 virtual nodes, ~1/N moves), drain gracefully on scale changes, detect removal via ephemeral nodes, ramp weights slowly, and pin very hot videos to big servers.
