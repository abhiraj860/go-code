# Ride-Sharing Service - Uber - Review

## Key Takeaways to Remember

- **Matching must complete within 1–2 minutes**.
- **Redis geo (GEOSEARCH) for driver locations**; include availability status.
- **Distributed lock: SET NX with UUID token; release via Lua compare-and-delete**.
- **Queues are at-least-once → idempotent matching** (skip if driver assigned).
- **Validate fare estimate** (exists, owned, not expired) before creating a ride.
- **Ack only after processing**; lease-based claims prevent duplicate matches.

## Key Takeaways

### Requirements

1. What NFRs are core for real-time matching?  
   Low latency alongside consistency.

2. What latency bound for ride matching?  
   Within 1 to 2 minutes, or users abandon the app.

### Core Entities

3. Why separate Fare from Ride?  
   Pricing logic evolves independently; easier historical fare analysis.

4. What is this separation pattern called?  
   Decoupling.

5. Where should driver location live?  
   Its own entity/storage layer (time-series store or in-memory cache), not embedded in Driver.

6. Does fare estimation create a Fare or Ride entity? (conflict)  
   Takeaways: Fare entity, then POST /rides creates Ride; My Answers: estimate creates a Ride entity.

### API

7. Why define every endpoint's response?  
   Tells the client what happened and eases debugging.

8. POST /rides or PATCH /fares/:fareId to request a ride?  
   POST /rides with fareId in body; verb matches create intent.

9. Singular or plural paths?  
   Plural: /drivers/location, /rides/:rideId.

10. Where does driver/user identity come from?  
    JWT in the request header.

### High Level Design

11. What validation precedes creating a ride?  
    Fare ID exists, belongs to the rider, and hasn't expired.

12. Why do fare estimates expire?  
    Traffic and pricing inputs change.

13. What field must the driver location store include?  
    Availability status, to filter drivers already on trips.

14. How is a driver decline handled?  
    Update ride record; matching tries the next best candidate.

15. What must driver notifications include?  
    Rider pickup location, so drivers don't accept blindly.

### Deep Dives

16. How must a Redis lock be released?  
    Atomic Lua check-and-delete comparing value to owner token.

17. What goes wrong with separate GET then DEL?  
    TTL may expire between them, deleting another instance's lock.

18. What is the lock value?  
    A freshly generated UUID ownership token.

19. What does an SQS-style queue guarantee?  
    At-least-once, not exactly-once.

20. How is duplicate matching prevented?  
    Idempotency: at start, skip if ride already has a driver.

21. When should workers ack queue messages?  
    Only after successful processing; else visibility timeout redelivers.

22. Which queue buffers ride requests? (conflict)  
    Takeaways: SQS-style with visibility timeout; My Answers: Kafka partitioned by region.

## My Answers

### High Level Design

23. How is a fare estimated?  
    POST /rides/estimate; mapping API distance/time plus demand and base rates.

24. What status does a fare-estimated ride get?  
    "fare-estimated"; on request, "requested".

25. How do drivers update location?  
    POST /drivers/location to the Location Database.

26. How is the best driver selected?  
    Proximity search, ranked by proximity and driver rating.

27. How do drivers respond to offers?  
    POST /rides/:rideId/response with accept or decline.

### Deep Dives

28. How are high-throughput location writes and proximity searches handled?  
    Redis geospatial indexing with geohashing.

29. How often do drivers send location? (conflict)  
    Question: every couple seconds; My Answers: 30s active, 5 minutes idle.

30. Which Redis command finds nearby drivers?  
    GEOSEARCH with WITHDIST.

31. How is one request per driver guaranteed?  
    Redis lock keyed by driver ID with 10-second TTL.

32. What is the lock acquire command?  
    SET driver_lock:{driver_id} {token} NX EX 10.

33. What if the TTL expired before release?  
    Token mismatch; script returns 0, nothing deleted.

34. How are longer operations handled?  
    Lua lock-extension only if the token still owns the lock.

35. How are requests not dropped at peak?  
    Kafka topic partitioned by region; scale consumers by queue size.

36. What happens on match failure?  
    Re-queue with increased priority.

37. When is the offset committed?  
    Manually, after match result written to DB.

38. How does a worker claim a ride?  
    Conditional UPDATE to 'matching' with worker_id and 30s lease_expiry.

39. How is the final match recorded safely?  
    UPDATE to 'accepted' WHERE status = 'matching' AND worker_id = current.

40. How are stuck workers detected?  
    Kafka max.poll.interval.ms triggers partition reassignment.
