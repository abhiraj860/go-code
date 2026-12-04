# Fitness Tracking App - Strava — Review

## Key Takeaways to Remember

- **Compute live stats on device** (<100ms); support offline with local storage and later sync.
- **Never trust client timestamps for ordering**; use sequence numbers.
- **Idempotent sync**: client UUIDs + ON CONFLICT DO NOTHING + unique (activityId, sequence).
- **DB and Redis can't share an ACID transaction** → CDC/outbox, not 2PC.
- **ZADD absolute totals, never deltas**, so retries are safe; reconcile periodically.
- **Incremental Haversine distance** avoids recomputing the whole route.

## Key Takeaways

### Requirements

1. **Q:** Which consistency suits fitness tracking?
   A: Eventual consistency; stats can sync seconds late if the app stays responsive.

2. **Q:** What does offline support require?
   A: Client stores data locally and syncs when connectivity returns.

3. **Q:** What latency target for local stat updates?
   A: Under 100ms so the experience feels instant.

### Core Entities

4. **Q:** Why a Friend/Follow entity?
   A: Stores two user IDs and status; powers feeds, leaderboards, follower counts.

### API

5. **Q:** How should one list endpoint serve own vs friends' data?
   A: A 'mode' query param (USER or FRIENDS) instead of two endpoints.

6. **Q:** Two PATCHes on the same path—what to do?
   A: Collapse into one endpoint; the path is the resource identity.

7. **Q:** What should PATCH return?
   A: The updated resource, saving a follow-up GET.

### High Level Design

8. **Q:** Where should live pace/distance/time be computed? (conflict)
   A: Takeaways: on device from local GPS; My Answers HLD: server updates totals per GPS upload.

9. **Q:** Why compute live stats locally?
   A: Avoids network round trips; stays responsive with poor connectivity.

10. **Q:** Why separate feed list and activity detail endpoints?
    A: Avoid loading heavy route data until the user opens an activity.

11. **Q:** What does the list endpoint return?
    A: Lightweight paginated cards with status COMPLETE for user and friends.

12. **Q:** Minimum GPS route point schema?
    A: latitude, longitude, and recorded_at.

13. **Q:** Why store a timestamp on route points?
    A: To order samples and compute elapsed time and pace.

14. **Q:** Why store endedAt on Activity?
    A: Easy duration calculation and filtering completed activities.

### Deep Dives

15. **Q:** Can client timestamps be the authoritative ordering key?
    A: No; clocks can be skewed or manipulated; treat as metadata only.

16. **Q:** Who assigns the sequence number? (conflict)
    A: Takeaways: server assigns; My Answers: device assigns monotonically increasing numbers.

17. **Q:** How are duplicate GPS points prevented on retry?
    A: Client UUID idempotency key per batch stored with TTL, checked before insert.

18. **Q:** What DB safety net prevents duplicate points?
    A: Unique constraint on (activityId, sequence_number).

19. **Q:** Can a DB write and Redis write share one ACID transaction?
    A: No; they're separate systems—use CDC or the outbox pattern.

20. **Q:** How should DB and Redis be kept consistent? (conflict)
    A: Takeaways and later answer: CDC/outbox; earlier My Answer: distributed two-phase commit.

21. **Q:** Why ZADD absolute score instead of increment?
    A: Replaying the same event is safe and won't inflate scores.

22. **Q:** What safety net catches leaderboard drift?
    A: Periodic reconciliation resetting Redis scores from the database.

## My Answers

### High Level Design

23. **Q:** How is an activity started?
    A: POST /activities with type 'RUN' or 'RIDE'.

24. **Q:** How are pause/resume/complete sent?
    A: PATCH /activities/:activityId with state PAUSED, RESUMED, or COMPLETE.

25. **Q:** How is active time calculated?
    A: Log state changes with timestamps; sum durations excluding paused periods.

26. **Q:** How often does the client record GPS?
    A: At intervals, e.g., every 5 seconds.

### Deep Dives

27. **Q:** How is total distance computed efficiently?
    A: Incrementally add Haversine distance from previous point to running total.

28. **Q:** What is the Haversine formula?
    A: Pythagorean theorem over a sphere.

29. **Q:** How are duplicate or out-of-order updates discarded?
    A: Drop if sequence ≤ last_processed_sequence stored on the activity.

30. **Q:** What happens atomically per valid update?
    A: Read last point, add Haversine delta, insert point, update last_processed_sequence.

31. **Q:** How are simultaneous updates handled?
    A: Optimistic concurrency: conditional UPDATE on sequence; loser rejected and retried.

32. **Q:** Two options for significantly out-of-order updates?
    A: Discard (small path gap) or ~10-second reorder buffer (delayed but accurate).

33. **Q:** How is offline recording protected?
    A: In-memory buffer persisted to local storage, e.g., every 10 seconds.

34. **Q:** How does offline data sync?
    A: Single request on completion when online.

35. **Q:** What IDs does the client generate offline?
    A: UUID activity_id and per-point point_id (UUID or activity_id + sequence).

36. **Q:** How is activity metadata uploaded idempotently?
    A: PUT /activities/{activity_id} upsert plus unique constraint on activity_id.

37. **Q:** How are route points uploaded idempotently?
    A: Batches (say 500) with INSERT ... ON CONFLICT (point_id) DO NOTHING.

38. **Q:** What does finalize do?
    A: POST .../finalize recomputes summary from stored points; idempotent.

39. **Q:** How are partial uploads resumed?
    A: Local upload manifest tracks confirmed point_ids; re-upload only unconfirmed.

40. **Q:** When does the client delete local data?
    A: Only after explicit server confirmation all data synced.

41. **Q:** How is offline clock drift handled?
    A: Device-relative timestamps converted to UTC; server validates within activity window.

42. **Q:** How are in-progress activities shared?
    A: Periodic 5-second updates; friends poll at the same interval.

43. **Q:** Why polling over WebSockets/SSE for live sharing?
    A: Update timing is predictable, so the complexity isn't needed.

44. **Q:** Why lag updates by a tick or two?
    A: Animate the route smoothly instead of jumping between points.

45. **Q:** How is the global distance leaderboard stored?
    A: Redis sorted set of user IDs and total distances.

46. **Q:** How are country leaderboards stored?
    A: Separate sets like leaderboard:country:{country_code}.

47. **Q:** What CDC tools are named?
    A: Debezium or DynamoDB Streams, publishing to Kafka.

48. **Q:** When is the Kafka offset committed?
    A: Only after the Redis update succeeds.

49. **Q:** How are older CDC events prevented from overwriting newer?
    A: Lua script compares version stored in leaderboard_versions:{user_id}.

50. **Q:** How often does full reconciliation run?
    A: Nightly during low traffic, or manually.

51. **Q:** How is divergence monitored?
    A: Compare CDC events processed vs Redis updates; sample random users.

52. **Q:** Why reject two-phase commit?
    A: Operationally complex with performance costs; accept eventual consistency.
