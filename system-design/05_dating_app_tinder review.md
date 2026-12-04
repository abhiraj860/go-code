# Dating App - Tinder — Review

## Key Takeaways to Remember

- **Strong consistency on likes** so mutual matches surface immediately; stack load <200ms.
- **Atomic Lua script** writes the swipe and checks the reciprocal in one step.
- **Lua multi-key ops need same-shard keys**—shard by the sorted user pair.
- **Feed stack in Redis with destructive LPOP** prevents serving duplicates concurrently.
- **Bloom filters: false positives, never false negatives**—space-efficient seen-filtering.
- **Persist a Match record**; push notifications go via APNs/FCM.

## Key Takeaways

### Requirements

1. **Q:** What do non-functional requirements describe?
   A: Quality attributes like latency, consistency, and availability.

2. **Q:** Where does "2 billion swipes per day" belong?
   A: Capacity estimation, not non-functional requirements; it's a usage statistic.

3. **Q:** What consistency is needed when recording likes?
   A: Strong consistency, so a mutual like surfaces the match immediately.

4. **Q:** What breaks without strong consistency on likes?
   A: Users could silently miss matches, breaking the core feature.

5. **Q:** What is the latency target for Tinder?
   A: Load the recommended profile stack in under 200ms.

6. **Q:** Why tie latency to a specific action?
   A: Swiping is the core interaction; vague goals are hard to reason about in trade-offs.

### Core Entities

7. **Q:** What are the three core entities?
   A: User, Swipe, and Match.

8. **Q:** What does Swipe record?
   A: Directional actions (like or pass) between two users.

9. **Q:** When is a Match created?
   A: When two users have both swiped right on each other.

### API

10. **Q:** Where does the current user's identity come from?
    A: The auth token in request headers, never body or query params.

11. **Q:** Where should a targeted resource's ID go?
    A: In the URL path, e.g., POST /swipes/{targetUserId}.

12. **Q:** Which verb updates user preferences? (conflict)
    A: Takeaways: PUT or PATCH /preferences; My Answers use a POST.

13. **Q:** PUT vs PATCH?
    A: PUT is full replacement; PATCH is partial update.

14. **Q:** Should the feed endpoint take saved age/distance preferences as params?
    A: No; the server looks up stored data itself.

### High Level Design

15. **Q:** Is detecting a mutual swipe enough?
    A: No; persist a Match record as the durable source of truth.

16. **Q:** What are the three steps of match flow?
    A: Store the swipe, check for the reverse swipe, write a Match row.

17. **Q:** How should the reverse-swipe lookup be done?
    A: Targeted point lookup by user pair, not a table scan.

18. **Q:** Why is the pair lookup constant time?
    A: Matching is pairwise; key-value stores like Cassandra retrieve a user-pair key directly.

19. **Q:** How are push notifications delivered?
    A: Service sends to APNs or FCM, which deliver to the device.

### Deep Dives

20. **Q:** How do you detect mutual swipes in Redis without a race?
    A: Lua script atomically SETs swipe:A:B and GETs swipe:B:A.

21. **Q:** Why does a Lua script prevent the race?
    A: Redis executes Lua scripts as a single atomic unit.

22. **Q:** Directional vs canonical keys? (conflict)
    A: Takeaways: never merge IDs into a canonical key; My Answers: canonical sorted key for matches.

23. **Q:** How is the feed stack modeled in Redis? (conflict)
    A: Takeaways: List feed:{userId}; My Answers: list or sorted set stack:{userId}.

24. **Q:** Why store only profile IDs in the stack?
    A: Stale entries are cheap to discard; the structure stays lightweight.

25. **Q:** How are already-swiped profiles kept out? (conflict)
    A: Takeaways: seen:{userId} Set with ~30-day TTL; My Answers: 7-day recent set plus bloom filter.

26. **Q:** Why check the seen set at refill?
    A: Avoids a Cassandra lookup per candidate.

27. **Q:** Why is resurfacing after ~30 days acceptable?
    A: Users are unlikely to remember the earlier swipe.

28. **Q:** What is the fallback when the cache stack runs dry? (conflict)
    A: Takeaways: PostGIS-indexed DB; My Answers: real-time Elasticsearch queries.

29. **Q:** Why use PostGIS indexes on location and preferences?
    A: Fast geo-filtered queries at refill time keep latency low.

30. **Q:** What does the background job do after fallback?
    A: Replenishes the stack asynchronously so the next batch is ready.

## My Answers

### High Level Design

31. **Q:** What preference fields are sent?
    A: maxDistance, ageRange, and interests.

32. **Q:** How is the naive recommendation stack built?
    A: GET with location; Profile Service queries Profile DB filtering age and interests.

33. **Q:** What does a swipe record contain?
    A: User ID, target user ID, and swipe direction.

34. **Q:** How are match notifications sent?
    A: Swipe Service publishes to a queue; Notification Service pushes via APNs/FCM.

35. **Q:** Why make notifications asynchronous?
    A: Reliable, quick delivery even if one user's device is offline.

36. **Q:** What else does the Notification Service handle?
    A: Retries and tracking delivery status.

### Deep Dives

37. **Q:** Why is Redis atomic without explicit locking?
    A: Redis is single-threaded.

38. **Q:** How is Redis scaled for swipes?
    A: Redis cluster sharded by user ID; older swipes moved to Swipe DB.

39. **Q:** What three steps does the Lua script do?
    A: SADD swipe, SISMEMBER reciprocal check, SADD canonical match key.

40. **Q:** Why is SADD idempotent for retries?
    A: If the set already has the target, nothing changes.

41. **Q:** How does canonical sorting make matches exactly-once?
    A: Both swipes write matches:{min}:{max}; second SADD is a no-op returning 0.

42. **Q:** How are duplicate match notifications avoided?
    A: Only the swipe that got "newly created" publishes to the notification queue.

43. **Q:** What is the Lua multi-key constraint?
    A: All touched keys must be on the same Redis shard.

44. **Q:** How is sharding chosen for the Lua script?
    A: Hash of the sorted (userA, userB) pair, not individual userId.

45. **Q:** How is feed latency reduced initially?
    A: Elasticsearch indexed on location, age, interests, plus precomputed cached feeds.

46. **Q:** Why Elasticsearch?
    A: Efficient filtering and great at geospatial queries.

47. **Q:** What is the hybrid feed approach?
    A: Serve cached feed on open; generate more with Elasticsearch for active users.

48. **Q:** How many candidates does precompute push?
    A: Say 50–100 profiles.

49. **Q:** Why serve with a destructive pop?
    A: Atomic LPOP/ZPOPMIN prevents concurrent requests receiving the same profiles.

50. **Q:** Does a swipe mutate the cached stack?
    A: No; the profile was already removed when served.

51. **Q:** How is the stack kept filled?
    A: Low-watermark (say 20) triggers async refill job pushing via RPUSH.

52. **Q:** How does refill avoid double-stacking?
    A: cached_in_stack:{userId} set, updated atomically with LPOP/RPUSH via Lua.

53. **Q:** Trade-off of destructive pops?
    A: Client crash loses popped-unswiped profiles; ack-tracking would add latency and complexity.

54. **Q:** How are small vs large swipe histories filtered?
    A: Small: server-side cache; large: per-user bloom filter.

55. **Q:** What is a bloom filter?
    A: Space-efficient probabilistic structure checking if an item was likely seen.

56. **Q:** Bloom filter lookup complexity?
    A: Constant time regardless of element count.

57. **Q:** What errors can bloom filters produce?
    A: False positives, never false negatives.

58. **Q:** What does a false positive mean here?
    A: Occasionally filtering out a profile that wasn't swiped on.

59. **Q:** How are bloom filter errors tuned?
    A: Adjust parameters to balance memory vs false-positive rate.

60. **Q:** Why tier the seen cache by activity?
    A: Swiped profiles should stay hidden long-term; uniform expiration isn't the real goal.

61. **Q:** What does recent_swipes:{userId} provide?
    A: Exact (no false positives), small dedup for active sessions; 7-day TTL refreshed on open.

62. **Q:** In what order is filtering applied?
    A: Recent-swipes set first, then bloom filter for older history.

63. **Q:** Can a bloom-filter user see a previously swiped profile? (conflict)
    A: Earlier: never; later: "not seen" when seen is acceptable after months.

64. **Q:** How is bloom filter size bounded?
    A: Target ~1% false-positive rate; rebuild larger from Swipe DB and swap atomically.

65. **Q:** What about users with millions of swipes?
    A: Keep the last ~100k swipes in the filter; very old ones may reshow.

66. **Q:** Trade-off of the 7-day TTL?
    A: Too short feels broken after time off; too long raises memory pressure.
