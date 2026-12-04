# Ride-Sharing Service - Uber — Review

## Key Takeaways to Remember

- **Matching must complete within 1–2 minutes**.
- **Redis geo (GEOSEARCH) for driver locations**; include availability status.
- **Distributed lock: SET NX with UUID token; release via Lua compare-and-delete**.
- **Queues are at-least-once → idempotent matching** (skip if driver assigned).
- **Validate fare estimate** (exists, owned, not expired) before creating a ride.
- **Ack only after processing**; lease-based claims prevent duplicate matches.

## Key Takeaways

### Requirements

1. **Q:** What NFRs are core for real-time matching?
   A: Low latency alongside consistency.

2. **Q:** What latency bound for ride matching?
   A: Within 1 to 2 minutes, or users abandon the app.

### Core Entities

3. **Q:** Why separate Fare from Ride?
   A: Pricing logic evolves independently; easier historical fare analysis.

4. **Q:** What is this separation pattern called?
   A: Decoupling.

5. **Q:** Where should driver location live?
   A: Its own entity/storage layer (time-series store or in-memory cache), not embedded in Driver.

6. **Q:** Does fare estimation create a Fare or Ride entity? (conflict)
   A: Takeaways: Fare entity, then POST /rides creates Ride; My Answers: estimate creates a Ride entity.

### API

7. **Q:** Why define every endpoint's response?
   A: Tells the client what happened and eases debugging.

8. **Q:** POST /rides or PATCH /fares/:fareId to request a ride?
   A: POST /rides with fareId in body; verb matches create intent.

9. **Q:** Singular or plural paths?
   A: Plural: /drivers/location, /rides/:rideId.

10. **Q:** Where does driver/user identity come from?
    A: JWT in the request header.

### High Level Design

11. **Q:** What validation precedes creating a ride?
    A: Fare ID exists, belongs to the rider, and hasn't expired.

12. **Q:** Why do fare estimates expire?
    A: Traffic and pricing inputs change.

13. **Q:** What field must the driver location store include?
    A: Availability status, to filter drivers already on trips.

14. **Q:** How is a driver decline handled?
    A: Update ride record; matching tries the next best candidate.

15. **Q:** What must driver notifications include?
    A: Rider pickup location, so drivers don't accept blindly.

### Deep Dives

16. **Q:** How must a Redis lock be released?
    A: Atomic Lua check-and-delete comparing value to owner token.

17. **Q:** What goes wrong with separate GET then DEL?
    A: TTL may expire between them, deleting another instance's lock.

18. **Q:** What is the lock value?
    A: A freshly generated UUID ownership token.

19. **Q:** What does an SQS-style queue guarantee?
    A: At-least-once, not exactly-once.

20. **Q:** How is duplicate matching prevented?
    A: Idempotency: at start, skip if ride already has a driver.

21. **Q:** When should workers ack queue messages?
    A: Only after successful processing; else visibility timeout redelivers.

22. **Q:** Which queue buffers ride requests? (conflict)
    A: Takeaways: SQS-style with visibility timeout; My Answers: Kafka partitioned by region.

## My Answers

### High Level Design

23. **Q:** How is a fare estimated?
    A: POST /rides/estimate; mapping API distance/time plus demand and base rates.

24. **Q:** What status does a fare-estimated ride get?
    A: "fare-estimated"; on request, "requested".

25. **Q:** How do drivers update location?
    A: POST /drivers/location to the Location Database.

26. **Q:** How is the best driver selected?
    A: Proximity search, ranked by proximity and driver rating.

27. **Q:** How do drivers respond to offers?
    A: POST /rides/:rideId/response with accept or decline.

### Deep Dives

28. **Q:** How are high-throughput location writes and proximity searches handled?
    A: Redis geospatial indexing with geohashing.

29. **Q:** How often do drivers send location? (conflict)
    A: Question: every couple seconds; My Answers: 30s active, 5 minutes idle.

30. **Q:** Which Redis command finds nearby drivers?
    A: GEOSEARCH with WITHDIST.

31. **Q:** How is one request per driver guaranteed?
    A: Redis lock keyed by driver ID with 10-second TTL.

32. **Q:** What is the lock acquire command?
    A: SET driver_lock:{driver_id} {token} NX EX 10.

33. **Q:** What if the TTL expired before release?
    A: Token mismatch; script returns 0, nothing deleted.

34. **Q:** How are longer operations handled?
    A: Lua lock-extension only if the token still owns the lock.

35. **Q:** How are requests not dropped at peak?
    A: Kafka topic partitioned by region; scale consumers by queue size.

36. **Q:** What happens on match failure?
    A: Re-queue with increased priority.

37. **Q:** When is the offset committed?
    A: Manually, after match result written to DB.

38. **Q:** How does a worker claim a ride?
    A: Conditional UPDATE to 'matching' with worker_id and 30s lease_expiry.

39. **Q:** How is the final match recorded safely?
    A: UPDATE to 'accepted' WHERE status = 'matching' AND worker_id = current.

40. **Q:** How are stuck workers detected?
    A: Kafka max.poll.interval.ms triggers partition reassignment.
