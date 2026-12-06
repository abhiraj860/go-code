# Ticket Booking Site - Ticketmaster - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Ticketmaster</b></summary>

![Ticketmaster design](../z_assets/designs/31_ticket_booking_site_ticketmaster/design.jpg)

</details>
<details>
<summary><b>Solution - Ticketmaster</b></summary>

![Ticketmaster solution](../z_assets/designs/31_ticket_booking_site_ticketmaster/solution.jpg)

**Diagram (full resolution):**

![Ticketmaster solution diagram](../z_assets/designs/31_ticket_booking_site_ticketmaster/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What is the hardest scalability problem in ticket booking?  
   Burst traffic, not total volume.

2. What does burst traffic drive architecturally?  
   Queuing, rate limiting, and seat reservation locks.

3. How should scale be framed for bursty systems?  
   Peak concurrent users, revealing worst-case load.

### Core Entities

4. What are the three non-negotiable entities?  
   User, Event, and Ticket.

5. What supporting entities add depth?  
   Venue, Performer, and Booking.

6. Why separate Booking from Ticket?  
   Booking tracks payment state; Ticket is the seat credential-eases failure handling.

7. What does Venue store?  
   Capacity and seating layout, critical for availability and preventing overselling.

> **Key takeaway:** The hard problem is burst traffic (frame scale as peak concurrency), driving queues, rate limits and reservation locks; core entities are User, Event and Ticket, with Venue, Performer and Booking (payment state) adding depth.

### API

8. GET /events vs GET /events/:eventId?  
   Paginated discovery list vs full details of one event.

9. What payment data goes in the booking request?  
   A payment intent ID or token, even with Stripe charging.

10. Two identical GET /events routes for view and search?  
    Combine into one with optional params: query, venue, performers, startTime, endTime.

### High Level Design

11. Why put eventId on Ticket?  
    Foreign key on child enables filtering and joining to events.

12. How should Event location be stored?  
    Readable string or venueId reference, not just lat/long.

13. Why draw the payment gateway explicitly?  
    Missing it signals an incomplete request path.

14. Why keep service names consistent?  
    Switching names confuses the interviewer and signals imprecision.

> **Key takeaway:** Separate list vs detail endpoints, send a payment token not card data, merge duplicate search routes into optional params, put eventId on Ticket, store readable locations or venueId, draw the payment gateway, and keep service names consistent.

### Deep Dives

15. Why not hold DB locks for reservations?  
    Long-lived locks don't scale for multi-minute windows.

16. How are seats reserved without long locks? (conflict)  
    Takeaways: SELECT FOR UPDATE flip to 'pending' with reservation_expires_at; My Answers: Redis SET NX EX 600.

17. How are expired reservations released (Takeaways)?  
    Background job resets expired pending tickets to 'open'.

18. pg_trgm vs tsvector?  
    Different features; pg_trgm enables fuzzy partial matching via GIN index.

19. What is the pg_trgm index?  
    CREATE INDEX ON events USING GIN (name gin_trgm_ops).

20. How are fuzzy text and exact filters combined?  
    Trigram condition plus B-tree exact filters; planner combines index scans.

21. Which filters apply first?  
    Exact B-tree filters, narrowing rows before trigram check.

22. Why does horizontal scaling break SSE seat updates?  
    A change on one instance doesn't reach clients on others.

23. How is cross-instance SSE fixed?  
    Redis Pub/Sub per-event channel keyed by eventId.

24. Which instances subscribe to an event channel? (conflict)  
    Takeaways: every instance; My Answers: only instances with connections for that event.

25. How is the waiting room built? (conflict)  
    Takeaways: Kafka plus timed access tokens, SSE positions; My Answers: Redis sorted set with ZRANGE.

26. What three waiting room details must be explicit?  
    Fairness rule, who owns admission, and how users get live updates.

> **Key takeaway:** Avoid long DB locks for multi-minute holds (status + expiry or Redis SET NX EX, with expiry release); pg_trgm with GIN gives fuzzy search combined with B-tree exact filters first; scale SSE via per-event Redis channels; spell out the waiting room's fairness, admission owner and live updates.

## My Answers

### High Level Design

27. What does event detail fetch include?  
    Event plus Venue and Performer information.

28. How does basic search work?  
    Search Service filters primary DB by names, descriptions, venues, dates.

29. What is the basic booking flow?  
    POST with eventId, ticket, payment; Stripe charge; mark ticket booked.

30. What risk does the basic booking flow have?  
    Race conditions causing double booking.

### Deep Dives

> **Key takeaway:** Event details join Venue and Performer, basic search filters the primary DB, and the basic booking flow charges Stripe then marks the ticket booked, which races into double booking.

31. What TTL holds a seat reservation?  
    10 minutes.

32. Why is check-then-lock wrong?  
    It's exactly the race being avoided.

33. What happens to concurrent SET NX requests?  
    Exactly one gets OK; the other gets nil and picks another seat.

34. How is lock release protected?  
    Unique token value with Lua GET-compare-DELETE.

35. How are multi-seat reservations handled?  
    All-or-nothing; release acquired locks if any fails.

36. Trade-off of Redis locks?  
    Redis is critical path; failover could allow slight double-bookings.

37. What is the final double-booking safety net?  
    DB unique constraint on (ticketId, status='booked').

38. How are 10M concurrent readers handled?  
    Horizontally scale Event Service and cache event data in Redis/Memcached.

> **Key takeaway:** Hold seats 10 minutes with SET NX (one winner, never check-then-lock), release with token compare-and-delete in Lua, reserve multiple seats all-or-nothing, back Redis with a DB unique constraint since failover can leak, and cache event data for 10M readers.

39. Why cache event data?  
    It doesn't change frequently.

40. How is complex search improved?  
    Elasticsearch, synced via CDC.

41. How is "Taylor, Oct 9th, California" parsed?  
    Fuzzy text term, date filter, location filter.

42. What column is trigram-indexed?  
    Denormalized search_text of performer, event, and venue names.

43. What index handles structured filters?  
    Multicolumn (event_date, location_id) B-tree.

44. How does Postgres combine both indexes?  
    Bitmap index scan AND-ing results.

45. What similarity threshold is set?  
    About 0.3.

46. What does pg_trgm lack vs Elasticsearch?  
    Stemming, synonyms, multi-field weighted relevance.

> **Key takeaway:** Cache rarely changing events, add Elasticsearch via CDC for rich search or parse queries into a trigram-indexed denormalized search_text plus a B-tree (date, location) combined by bitmap scans (~0.3 similarity), knowing pg_trgm lacks stemming and relevance.

47. How does the seat map refresh in real time?  
    SSE connection to the Booking Service.

48. How are 500k viewers spread?  
    ~50 instances holding ~10k SSE connections each.

49. How are seat-change publishes reduced?  
    Batch within 50–100ms windows into diffs.

50. How does the client handle update floods?  
    Coalesce diffs and re-render a few times per second.

51. Why must the SSE tier hold no unique state?  
    Crashed instances' clients reconnect elsewhere.

52. How does the waiting room order users?  
    Sorted set with timestamp score; first-come-first-served.

> **Key takeaway:** Push seat maps over SSE from ~50 stateless instances (~10k connections each), batch changes into 50-100ms diffs that clients coalesce, and order the waiting room first-come-first-served with a timestamp-scored sorted set.
