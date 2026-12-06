# Fitness Tracking App - Strava - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Strava</b></summary>

![Strava design](../z_assets/designs/12_fitness_tracking_app_strava/design.jpg)

</details>
<details>
<summary><b>Solution - Strava</b></summary>

![Strava solution](../z_assets/designs/12_fitness_tracking_app_strava/solution.jpg)

**Diagram (full resolution):**

![Strava solution diagram](../z_assets/designs/12_fitness_tracking_app_strava/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Which consistency suits fitness tracking?  
   Eventual consistency; stats can sync seconds late if the app stays responsive.

2. What does offline support require?  
   Client stores data locally and syncs when connectivity returns.

3. What latency target for local stat updates?  
   Under 100ms so the experience feels instant.

### Core Entities

4. Why a Friend/Follow entity?  
   Stores two user IDs and status; powers feeds, leaderboards, follower counts.

### API

5. How should one list endpoint serve own vs friends' data?  
   A 'mode' query param (USER or FRIENDS) instead of two endpoints.

6. Two PATCHes on the same path-what to do?  
   Collapse into one endpoint; the path is the resource identity.

7. What should PATCH return?  
   The updated resource, saving a follow-up GET.

> **Key takeaway:** Fitness tracking favors eventual consistency with offline-first local storage and under-100ms local stat updates; model Follow explicitly, use a mode param instead of duplicate endpoints, and have PATCH return the updated resource.

### High Level Design

8. Where should live pace/distance/time be computed? (conflict)  
   Takeaways: on device from local GPS; My Answers HLD: server updates totals per GPS upload.

9. Why compute live stats locally?  
   Avoids network round trips; stays responsive with poor connectivity.

10. Why separate feed list and activity detail endpoints?  
    Avoid loading heavy route data until the user opens an activity.

11. What does the list endpoint return?  
    Lightweight paginated cards with status COMPLETE for user and friends.

12. Minimum GPS route point schema?  
    latitude, longitude, and recorded_at.

13. Why store a timestamp on route points?  
    To order samples and compute elapsed time and pace.

14. Why store endedAt on Activity?  
    Easy duration calculation and filtering completed activities.

> **Key takeaway:** Compute live stats on the device to avoid round trips, split lightweight feed cards from heavy activity detail, and store route points as lat, lng, recorded_at with endedAt on Activity.

### Deep Dives

15. Can client timestamps be the authoritative ordering key?  
    No; clocks can be skewed or manipulated; treat as metadata only.

16. Who assigns the sequence number? (conflict)  
    Takeaways: server assigns; My Answers: device assigns monotonically increasing numbers.

17. How are duplicate GPS points prevented on retry?  
    Client UUID idempotency key per batch stored with TTL, checked before insert.

18. What DB safety net prevents duplicate points?  
    Unique constraint on (activityId, sequence_number).

19. Can a DB write and Redis write share one ACID transaction?  
    No; they're separate systems-use CDC or the outbox pattern.

20. How should DB and Redis be kept consistent? (conflict)  
    Takeaways and later answer: CDC/outbox; earlier My Answer: distributed two-phase commit.

21. Why ZADD absolute score instead of increment?  
    Replaying the same event is safe and won't inflate scores.

22. What safety net catches leaderboard drift?  
    Periodic reconciliation resetting Redis scores from the database.

> **Key takeaway:** Never trust client timestamps for ordering; dedupe GPS batches with idempotency keys plus a unique (activityId, sequence) constraint; keep DB and Redis consistent via CDC/outbox (no shared ACID), set absolute scores with ZADD, and reconcile periodically.

## My Answers

### High Level Design

23. How is an activity started?  
    POST /activities with type 'RUN' or 'RIDE'.

24. How are pause/resume/complete sent?  
    PATCH /activities/:activityId with state PAUSED, RESUMED, or COMPLETE.

25. How is active time calculated?  
    Log state changes with timestamps; sum durations excluding paused periods.

26. How often does the client record GPS?  
    At intervals, e.g., every 5 seconds.

### Deep Dives

> **Key takeaway:** Start activities with POST, change state via PATCH (PAUSED/RESUMED/COMPLETE), compute active time from timestamped state changes, and sample GPS every ~5 seconds.

27. How is total distance computed efficiently?  
    Incrementally add Haversine distance from previous point to running total.

28. What is the Haversine formula?  
    Pythagorean theorem over a sphere.

29. How are duplicate or out-of-order updates discarded?  
    Drop if sequence ≤ last_processed_sequence stored on the activity.

30. What happens atomically per valid update?  
    Read last point, add Haversine delta, insert point, update last_processed_sequence.

31. How are simultaneous updates handled?  
    Optimistic concurrency: conditional UPDATE on sequence; loser rejected and retried.

32. Two options for significantly out-of-order updates?  
    Discard (small path gap) or ~10-second reorder buffer (delayed but accurate).

33. How is offline recording protected?  
    In-memory buffer persisted to local storage, e.g., every 10 seconds.

34. How does offline data sync?  
    Single request on completion when online.

35. What IDs does the client generate offline?  
    UUID activity_id and per-point point_id (UUID or activity_id + sequence).

> **Key takeaway:** Accumulate distance incrementally with Haversine, drop updates with sequence <= last processed, update atomically with optimistic concurrency, choose discard vs a short reorder buffer, and persist offline buffers locally with client-generated UUIDs.

36. How is activity metadata uploaded idempotently?  
    PUT /activities/{activity_id} upsert plus unique constraint on activity_id.

37. How are route points uploaded idempotently?  
    Batches (say 500) with INSERT ... ON CONFLICT (point_id) DO NOTHING.

38. What does finalize do?  
    POST .../finalize recomputes summary from stored points; idempotent.

39. How are partial uploads resumed?  
    Local upload manifest tracks confirmed point_ids; re-upload only unconfirmed.

40. When does the client delete local data?  
    Only after explicit server confirmation all data synced.

41. How is offline clock drift handled?  
    Device-relative timestamps converted to UTC; server validates within activity window.

42. How are in-progress activities shared?  
    Periodic 5-second updates; friends poll at the same interval.

43. Why polling over WebSockets/SSE for live sharing?  
    Update timing is predictable, so the complexity isn't needed.

44. Why lag updates by a tick or two?  
    Animate the route smoothly instead of jumping between points.

> **Key takeaway:** Make offline sync idempotent (PUT upsert, batched INSERT ON CONFLICT, idempotent finalize, resumable manifest), delete local data only after server confirmation, normalize clock drift, and share live activities by simple polling with a slight lag for smooth animation.

45. How is the global distance leaderboard stored?  
    Redis sorted set of user IDs and total distances.

46. How are country leaderboards stored?  
    Separate sets like leaderboard:country:{country_code}.

47. What CDC tools are named?  
    Debezium or DynamoDB Streams, publishing to Kafka.

48. When is the Kafka offset committed?  
    Only after the Redis update succeeds.

49. How are older CDC events prevented from overwriting newer?  
    Lua script compares version stored in leaderboard_versions:{user_id}.

50. How often does full reconciliation run?  
    Nightly during low traffic, or manually.

51. How is divergence monitored?  
    Compare CDC events processed vs Redis updates; sample random users.

52. Why reject two-phase commit?  
    Operationally complex with performance costs; accept eventual consistency.

> **Key takeaway:** Leaderboards are Redis sorted sets (global and per country) fed by CDC (Debezium/DynamoDB Streams to Kafka), committing offsets only after Redis succeeds and version-checking in Lua; reconcile nightly, monitor drift, and avoid 2PC.
