# Live Comments System - Facebook — Review

## Key Takeaways to Remember

- **<200ms feels live**; eventual consistency for comments.
- **SSE over WebSockets** for one-way broadcast.
- **Reconnect needs event IDs + Last-Event-ID replay** from a short-lived buffer.
- **Redis pub/sub channel per video**; servers subscribe only for videos with viewers.
- **Consistent hashing (vnodes, Zookeeper) on video ID**; only ~1/N viewers move.
- **Cursor pagination by last comment ID** for append-heavy feeds.

## Key Takeaways

### Requirements

1. **Q:** What latency threshold feels live for comments?
   A: 200ms; above it feels laggy.

2. **Q:** Which consistency suits comment creation?
   A: Eventual consistency.

3. **Q:** Why not strong consistency for comments?
   A: Coordinating writes before confirming adds latency and reduces availability.

4. **Q:** What scale numbers anchor the design?
   A: 1M+ concurrent viewers and 1K+ comments per second.

### Core Entities

5. **Q:** What are the three core entities?
   A: User, Live Video, and Comment.

### API

6. **Q:** Why cursor over offset pagination for live feeds?
   A: New items shift offsets, causing duplicates or skipped items.

7. **Q:** What marks the cursor position?
   A: last_seen_id or last_comment_id.

8. **Q:** Should userId come in the body for authenticated actions?
   A: No; derive from JWT/session to prevent spoofing.

### High Level Design

9. **Q:** What must a polling client send?
   A: A cursor like last_seen_comment_id or a timestamp to get only newer comments.

10. **Q:** How should comment cache keys be structured?
    A: comments:{liveVideoId}, sorted by creation time or comment ID.

11. **Q:** What does a new viewer load initially?
    A: Most recent N comments (e.g., 50); older history on scroll.

### Deep Dives

12. **Q:** Does SSE reconnect recover missed events by itself?
    A: No; events need IDs and the server must replay from Last-Event-ID.

13. **Q:** How does SSE Last-Event-ID work?
    A: Server tags events via 'id:'; browser sends Last-Event-ID header on reconnect.

14. **Q:** Where is the replay buffer kept? (conflict)
    A: Takeaways: Redis list/sorted set with TTL; My Answers: per-instance in-memory ~5 minutes.

15. **Q:** What if the replay buffer TTL expired?
    A: Fall back to paginated GET (My Answers: DynamoDB) to fill the gap.

16. **Q:** How are SSE servers scaled horizontally?
    A: Consistent hashing on video ID routes all viewers of a video to one server.

17. **Q:** Which pub/sub channels does each server subscribe to?
    A: Only for videos with connected viewers; unsubscribe when the last disconnects.

18. **Q:** How is a real-time server failure handled?
    A: LB drains gracefully for planned removal; clients reconnect with Last-Event-ID.

19. **Q:** Who reconnects when a node fails with consistent hashing?
    A: Only viewers whose video IDs map to the affected node.

## My Answers

### High Level Design

20. **Q:** How are comments stored?
    A: DynamoDB with video ID partition key and timestamp sort key.

21. **Q:** How is comment history paginated?
    A: GET /comments/:liveVideoId with limit (e.g., 50) and timestamp cursor.

22. **Q:** How does basic polling work?
    A: GET ...?after={lastSeenTimestamp} every 3 seconds.

23. **Q:** Downsides of polling?
    A: Unnecessary load when no new comments and no true real-time updates.

### Deep Dives

24. **Q:** Why SSE over WebSockets for comments?
    A: One-way server push, lighter, auto-reconnect, standard HTTP.

25. **Q:** What limits the single-server SSE design?
    A: All users must connect to the same server.

26. **Q:** How are SSE event IDs formed?
    A: Timestamp plus sequence number, monotonically increasing (e.g., 1716123456789-001).

27. **Q:** How does reconnect to a different server still recover?
    A: All servers query the same DynamoDB backend.

28. **Q:** How is replay capped for long disconnections?
    A: Limit to ~200 missed comments and tell the user some were missed.

29. **Q:** Why a 15-second heartbeat?
    A: Lets clients detect dead connections quickly and reconnect.

30. **Q:** How does Redis pub/sub partition messages?
    A: One channel per videoId.

31. **Q:** Why route same-video viewers to one cluster?
    A: Reduces topics each messaging instance subscribes to.

32. **Q:** What does decoupling delivery from persistence give?
    A: Efficient, scalable real-time distribution.

33. **Q:** What coordinates the hash ring?
    A: Zookeeper holds authoritative ring topology; servers register on startup.

34. **Q:** How many virtual nodes per server?
    A: Say, 150.

35. **Q:** How many videos move when a server is added?
    A: Approximately 1/N.

36. **Q:** How is a server addition handed off gracefully?
    A: Old server drains existing viewers; new connections route to new server.

37. **Q:** How is server removal detected?
    A: Zookeeper ephemeral node expiration broadcasts topology change.

38. **Q:** How is load shifted smoothly to a new server?
    A: Weighted virtual nodes, increasing weight over a few minutes.

39. **Q:** How are very hot videos handled?
    A: Pin to high-capacity servers, opting out of consistent hashing.
