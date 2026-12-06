# Dating App - Tinder - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Tinder</b></summary>

![Tinder design](../z_assets/designs/05_dating_app_tinder/design.jpg)

</details>
<details>
<summary><b>Solution - Tinder</b></summary>

![Tinder solution](../z_assets/designs/05_dating_app_tinder/solution.jpg)

**Diagram (full resolution):**

![Tinder solution diagram](../z_assets/designs/05_dating_app_tinder/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What do non-functional requirements describe?  
   Quality attributes like latency, consistency, and availability.

2. Where does "2 billion swipes per day" belong?  
   Capacity estimation, not non-functional requirements; it's a usage statistic.

3. What consistency is needed when recording likes?  
   Strong consistency, so a mutual like surfaces the match immediately.

4. What breaks without strong consistency on likes?  
   Users could silently miss matches, breaking the core feature.

5. What is the latency target for Tinder?  
   Load the recommended profile stack in under 200ms.

6. Why tie latency to a specific action?  
   Swiping is the core interaction; vague goals are hard to reason about in trade-offs.

> **Key takeaway:** NFRs are quality attributes (usage numbers go in capacity estimation); likes need strong consistency so mutual matches are never missed, and latency should be tied to the core action (profile stack under 200ms).

### Core Entities

7. What are the three core entities?  
   User, Swipe, and Match.

8. What does Swipe record?  
   Directional actions (like or pass) between two users.

9. When is a Match created?  
   When two users have both swiped right on each other.

### API

10. Where does the current user's identity come from?  
    The auth token in request headers, never body or query params.

11. Where should a targeted resource's ID go?  
    In the URL path, e.g., POST /swipes/{targetUserId}.

12. Which verb updates user preferences? (conflict)  
    Takeaways: PUT or PATCH /preferences; My Answers use a POST.

13. PUT vs PATCH?  
    PUT is full replacement; PATCH is partial update.

14. Should the feed endpoint take saved age/distance preferences as params?  
    No; the server looks up stored data itself.

> **Key takeaway:** Entities are User, Swipe and Match; take the caller's identity from the auth token, put target ids in the path, use PUT for full and PATCH for partial updates, and let the server look up stored preferences.

### High Level Design

15. Is detecting a mutual swipe enough?  
    No; persist a Match record as the durable source of truth.

16. What are the three steps of match flow?  
    Store the swipe, check for the reverse swipe, write a Match row.

17. How should the reverse-swipe lookup be done?  
    Targeted point lookup by user pair, not a table scan.

18. Why is the pair lookup constant time?  
    Matching is pairwise; key-value stores like Cassandra retrieve a user-pair key directly.

19. How are push notifications delivered?  
    Service sends to APNs or FCM, which deliver to the device.

### Deep Dives

20. How do you detect mutual swipes in Redis without a race?  
    Lua script atomically SETs swipe:A:B and GETs swipe:B:A.

21. Why does a Lua script prevent the race?  
    Redis executes Lua scripts as a single atomic unit.

22. Directional vs canonical keys? (conflict)  
    Takeaways: never merge IDs into a canonical key; My Answers: canonical sorted key for matches.

23. How is the feed stack modeled in Redis? (conflict)  
    Takeaways: List feed:{userId}; My Answers: list or sorted set stack:{userId}.

24. Why store only profile IDs in the stack?  
    Stale entries are cheap to discard; the structure stays lightweight.

25. How are already-swiped profiles kept out? (conflict)  
    Takeaways: seen:{userId} Set with ~30-day TTL; My Answers: 7-day recent set plus bloom filter.

26. Why check the seen set at refill?  
    Avoids a Cassandra lookup per candidate.

27. Why is resurfacing after ~30 days acceptable?  
    Users are unlikely to remember the earlier swipe.

28. What is the fallback when the cache stack runs dry? (conflict)  
    Takeaways: PostGIS-indexed DB; My Answers: real-time Elasticsearch queries.

29. Why use PostGIS indexes on location and preferences?  
    Fast geo-filtered queries at refill time keep latency low.

30. What does the background job do after fallback?  
    Replenishes the stack asynchronously so the next batch is ready.

> **Key takeaway:** Persist Match rows: store swipe, point-lookup the reverse swipe, write the match; detect mutual swipes atomically with a Redis Lua script; keep feed stacks of ids only, filter with a seen set, and refill from a geo-indexed store (PostGIS or Elasticsearch) asynchronously.

## My Answers

### High Level Design

31. What preference fields are sent?  
    maxDistance, ageRange, and interests.

32. How is the naive recommendation stack built?  
    GET with location; Profile Service queries Profile DB filtering age and interests.

33. What does a swipe record contain?  
    User ID, target user ID, and swipe direction.

34. How are match notifications sent?  
    Swipe Service publishes to a queue; Notification Service pushes via APNs/FCM.

35. Why make notifications asynchronous?  
    Reliable, quick delivery even if one user's device is offline.

36. What else does the Notification Service handle?  
    Retries and tracking delivery status.

> **Key takeaway:** Send preferences (distance, age, interests), build the naive stack from a filtered Profile DB query, and publish match events to a queue so a Notification Service delivers via APNs/FCM with retries.

### Deep Dives

37. Why is Redis atomic without explicit locking?  
    Redis is single-threaded.

38. How is Redis scaled for swipes?  
    Redis cluster sharded by user ID; older swipes moved to Swipe DB.

39. What three steps does the Lua script do?  
    SADD swipe, SISMEMBER reciprocal check, SADD canonical match key.

40. Why is SADD idempotent for retries?  
    If the set already has the target, nothing changes.

41. How does canonical sorting make matches exactly-once?  
    Both swipes write matches:{min}:{max}; second SADD is a no-op returning 0.

42. How are duplicate match notifications avoided?  
    Only the swipe that got "newly created" publishes to the notification queue.

43. What is the Lua multi-key constraint?  
    All touched keys must be on the same Redis shard.

44. How is sharding chosen for the Lua script?  
    Hash of the sorted (userA, userB) pair, not individual userId.

45. How is feed latency reduced initially?  
    Elasticsearch indexed on location, age, interests, plus precomputed cached feeds.

46. Why Elasticsearch?  
    Efficient filtering and great at geospatial queries.

> **Key takeaway:** Redis is single-threaded so a Lua script (SADD swipe, SISMEMBER reverse, SADD canonical match) is atomic and idempotent; canonical min:max keys give exactly-once matches and only the creator notifies; shard on the sorted pair so all keys share a slot; Elasticsearch plus precomputed feeds cut latency.

47. What is the hybrid feed approach?  
    Serve cached feed on open; generate more with Elasticsearch for active users.

48. How many candidates does precompute push?  
    Say 50–100 profiles.

49. Why serve with a destructive pop?  
    Atomic LPOP/ZPOPMIN prevents concurrent requests receiving the same profiles.

50. Does a swipe mutate the cached stack?  
    No; the profile was already removed when served.

51. How is the stack kept filled?  
    Low-watermark (say 20) triggers async refill job pushing via RPUSH.

52. How does refill avoid double-stacking?  
    cached_in_stack:{userId} set, updated atomically with LPOP/RPUSH via Lua.

53. Trade-off of destructive pops?  
    Client crash loses popped-unswiped profiles; ack-tracking would add latency and complexity.

54. How are small vs large swipe histories filtered?  
    Small: server-side cache; large: per-user bloom filter.

55. What is a bloom filter?  
    Space-efficient probabilistic structure checking if an item was likely seen.

56. Bloom filter lookup complexity?  
    Constant time regardless of element count.

> **Key takeaway:** Hybrid feed serves a precomputed cache with atomic destructive pops and low-watermark async refills deduped via a Lua-maintained set; accept losing popped profiles on crash; filter large histories with a bloom filter (O(1), probabilistic).

57. What errors can bloom filters produce?  
    False positives, never false negatives.

58. What does a false positive mean here?  
    Occasionally filtering out a profile that wasn't swiped on.

59. How are bloom filter errors tuned?  
    Adjust parameters to balance memory vs false-positive rate.

60. Why tier the seen cache by activity?  
    Swiped profiles should stay hidden long-term; uniform expiration isn't the real goal.

61. What does recent_swipes:{userId} provide?  
    Exact (no false positives), small dedup for active sessions; 7-day TTL refreshed on open.

62. In what order is filtering applied?  
    Recent-swipes set first, then bloom filter for older history.

63. Can a bloom-filter user see a previously swiped profile? (conflict)  
    Earlier: never; later: "not seen" when seen is acceptable after months.

64. How is bloom filter size bounded?  
    Target ~1% false-positive rate; rebuild larger from Swipe DB and swap atomically.

65. What about users with millions of swipes?  
    Keep the last ~100k swipes in the filter; very old ones may reshow.

66. Trade-off of the 7-day TTL?  
    Too short feels broken after time off; too long raises memory pressure.

> **Key takeaway:** Bloom filters give false positives only (tune memory vs rate, ~1%, rebuild and swap); check an exact recent_swipes set first then the bloom filter, cap very large histories, and balance TTL length against memory.
