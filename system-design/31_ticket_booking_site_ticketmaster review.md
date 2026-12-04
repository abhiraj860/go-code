# Ticket Booking Site - Ticketmaster — Review

## Key Takeaways to Remember

- **The hard problem is burst traffic**; size by peak concurrent users.
- **Reserve seats as short atomic holds with expiry**, not long DB locks.
- **Separate Booking (payment state) from Ticket (seat)**.
- **pg_trgm + B-tree filters, or Elasticsearch via CDC**, for search.
- **SSE + per-event pub/sub** to scale seat-map updates.
- **Virtual waiting room**: FIFO fairness, controlled admission, live position updates.

## Key Takeaways

### Requirements

1. **Q:** What is the hardest scalability problem in ticket booking?
   A: Burst traffic, not total volume.

2. **Q:** What does burst traffic drive architecturally?
   A: Queuing, rate limiting, and seat reservation locks.

3. **Q:** How should scale be framed for bursty systems?
   A: Peak concurrent users, revealing worst-case load.

### Core Entities

4. **Q:** What are the three non-negotiable entities?
   A: User, Event, and Ticket.

5. **Q:** What supporting entities add depth?
   A: Venue, Performer, and Booking.

6. **Q:** Why separate Booking from Ticket?
   A: Booking tracks payment state; Ticket is the seat credential—eases failure handling.

7. **Q:** What does Venue store?
   A: Capacity and seating layout, critical for availability and preventing overselling.

### API

8. **Q:** GET /events vs GET /events/:eventId?
   A: Paginated discovery list vs full details of one event.

9. **Q:** What payment data goes in the booking request?
   A: A payment intent ID or token, even with Stripe charging.

10. **Q:** Two identical GET /events routes for view and search?
    A: Combine into one with optional params: query, venue, performers, startTime, endTime.

### High Level Design

11. **Q:** Why put eventId on Ticket?
    A: Foreign key on child enables filtering and joining to events.

12. **Q:** How should Event location be stored?
    A: Readable string or venueId reference, not just lat/long.

13. **Q:** Why draw the payment gateway explicitly?
    A: Missing it signals an incomplete request path.

14. **Q:** Why keep service names consistent?
    A: Switching names confuses the interviewer and signals imprecision.

### Deep Dives

15. **Q:** Why not hold DB locks for reservations?
    A: Long-lived locks don't scale for multi-minute windows.

16. **Q:** How are seats reserved without long locks? (conflict)
    A: Takeaways: SELECT FOR UPDATE flip to 'pending' with reservation_expires_at; My Answers: Redis SET NX EX 600.

17. **Q:** How are expired reservations released (Takeaways)?
    A: Background job resets expired pending tickets to 'open'.

18. **Q:** pg_trgm vs tsvector?
    A: Different features; pg_trgm enables fuzzy partial matching via GIN index.

19. **Q:** What is the pg_trgm index?
    A: CREATE INDEX ON events USING GIN (name gin_trgm_ops).

20. **Q:** How are fuzzy text and exact filters combined?
    A: Trigram condition plus B-tree exact filters; planner combines index scans.

21. **Q:** Which filters apply first?
    A: Exact B-tree filters, narrowing rows before trigram check.

22. **Q:** Why does horizontal scaling break SSE seat updates?
    A: A change on one instance doesn't reach clients on others.

23. **Q:** How is cross-instance SSE fixed?
    A: Redis Pub/Sub per-event channel keyed by eventId.

24. **Q:** Which instances subscribe to an event channel? (conflict)
    A: Takeaways: every instance; My Answers: only instances with connections for that event.

25. **Q:** How is the waiting room built? (conflict)
    A: Takeaways: Kafka plus timed access tokens, SSE positions; My Answers: Redis sorted set with ZRANGE.

26. **Q:** What three waiting room details must be explicit?
    A: Fairness rule, who owns admission, and how users get live updates.

## My Answers

### High Level Design

27. **Q:** What does event detail fetch include?
    A: Event plus Venue and Performer information.

28. **Q:** How does basic search work?
    A: Search Service filters primary DB by names, descriptions, venues, dates.

29. **Q:** What is the basic booking flow?
    A: POST with eventId, ticket, payment; Stripe charge; mark ticket booked.

30. **Q:** What risk does the basic booking flow have?
    A: Race conditions causing double booking.

### Deep Dives

31. **Q:** What TTL holds a seat reservation?
    A: 10 minutes.

32. **Q:** Why is check-then-lock wrong?
    A: It's exactly the race being avoided.

33. **Q:** What happens to concurrent SET NX requests?
    A: Exactly one gets OK; the other gets nil and picks another seat.

34. **Q:** How is lock release protected?
    A: Unique token value with Lua GET-compare-DELETE.

35. **Q:** How are multi-seat reservations handled?
    A: All-or-nothing; release acquired locks if any fails.

36. **Q:** Trade-off of Redis locks?
    A: Redis is critical path; failover could allow slight double-bookings.

37. **Q:** What is the final double-booking safety net?
    A: DB unique constraint on (ticketId, status='booked').

38. **Q:** How are 10M concurrent readers handled?
    A: Horizontally scale Event Service and cache event data in Redis/Memcached.

39. **Q:** Why cache event data?
    A: It doesn't change frequently.

40. **Q:** How is complex search improved?
    A: Elasticsearch, synced via CDC.

41. **Q:** How is "Taylor, Oct 9th, California" parsed?
    A: Fuzzy text term, date filter, location filter.

42. **Q:** What column is trigram-indexed?
    A: Denormalized search_text of performer, event, and venue names.

43. **Q:** What index handles structured filters?
    A: Multicolumn (event_date, location_id) B-tree.

44. **Q:** How does Postgres combine both indexes?
    A: Bitmap index scan AND-ing results.

45. **Q:** What similarity threshold is set?
    A: About 0.3.

46. **Q:** What does pg_trgm lack vs Elasticsearch?
    A: Stemming, synonyms, multi-field weighted relevance.

47. **Q:** How does the seat map refresh in real time?
    A: SSE connection to the Booking Service.

48. **Q:** How are 500k viewers spread?
    A: ~50 instances holding ~10k SSE connections each.

49. **Q:** How are seat-change publishes reduced?
    A: Batch within 50–100ms windows into diffs.

50. **Q:** How does the client handle update floods?
    A: Coalesce diffs and re-render a few times per second.

51. **Q:** Why must the SSE tier hold no unique state?
    A: Crashed instances' clients reconnect elsewhere.

52. **Q:** How does the waiting room order users?
    A: Sorted set with timestamp score; first-come-first-served.
