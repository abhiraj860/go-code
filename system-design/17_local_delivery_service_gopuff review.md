# Local Delivery Service - Gopuff — Review

## Key Takeaways to Remember

- **Availability reads eventual (~100ms); orders strongly consistent**.
- **Re-check inventory at order time in one transaction**: check, decrement, insert.
- **Resolve travel time per fulfillment center, not per item**.
- **Geohash prefix cache keys** (6 chars ≈ 1km) so nearby users share entries.
- **Read replicas + regional partitioning** protect the primary on cache misses.

## Key Takeaways

### Requirements

1. **Q:** What consistency suits availability queries?
   A: Eventual consistency; a slightly stale count is acceptable.

2. **Q:** What latency target for availability reads?
   A: Around 100ms.

3. **Q:** What consistency must order placement have?
   A: Strong; two users must never buy the same unique physical item.

4. **Q:** How is strong order consistency typically achieved?
   A: A database transaction or locking mechanism.

### Core Entities

5. **Q:** What are the four core entities?
   A: Catalog Item, Inventory, Fulfillment Center, and Order.

6. **Q:** What is an Order Item?
   A: Join table linking Orders to Catalog Items with quantity and price at purchase.

7. **Q:** Is Order Item a top-level entity early on?
   A: No; it's an implementation detail.

### API

8. **Q:** Why use query params for GET filtering?
   A: GET requests have no body; e.g., GET /availability?location=NYC&item=pizza.

9. **Q:** Why use a body for POST /order?
   A: Data is complex, sensitive, and not idempotent.

### High Level Design

10. **Q:** Resolve travel time per item or per fulfillment center?
    A: Per fulfillment center; per-item collapses as the catalog grows.

11. **Q:** What is the delivery eligibility flow?
    A: Find nearby centers, filter by one-hour travel via mapping service, return their stocked items.

12. **Q:** Why must ordering re-check inventory?
    A: The availability read can go stale before checkout.

13. **Q:** What happens in the order transaction?
    A: Check inventory, decrement stock, insert order, all-or-nothing.

14. **Q:** Why no distributed locks needed?
    A: Inventory and orders share one relational database.

### Deep Dives

15. **Q:** Why are raw lat/long bad cache keys?
    A: Users a block apart generate different keys and miss shared results.

16. **Q:** What cache key should be used instead?
    A: A geohash prefix shared by nearby users.

17. **Q:** What area does a 6-character geohash cover?
    A: Roughly a 1km square.

18. **Q:** Does caching eliminate DB load?
    A: No; expiry and warm-up fall back to the database.

19. **Q:** How is the primary protected on cache misses?
    A: Reads to read replicas; writes stay on the primary.

20. **Q:** Why partition the DB by region?
    A: Chicago queries hit only the Chicago partition, not a global table.

## My Answers

### High Level Design

21. **Q:** Why is no specialized index strictly needed for fulfillment centers?
    A: They rarely move and are few (<10k); PostGIS makes it faster.

22. **Q:** How is the one-hour constraint computed?
    A: External service finds centers reachable within one hour, then items present there.

23. **Q:** What extension helps location queries?
    A: PostGIS for Postgres.

24. **Q:** What does the one-hour answer say beyond that?
    A: Unclear in text.

25. **Q:** What is the basic order solution?
    A: Postgres Orders table; availability check, decrement inventory, write order.

26. **Q:** What three steps run in the race-free order transaction?
    A: Check availability at chosen locations, decrement counts, create Order record.

### Deep Dives

27. **Q:** How is nearby-center lookup cached?
    A: Separate service with geohash-prefix cache keys.

28. **Q:** Why can service instances cache centers locally with long TTL?
    A: Fulfillment centers rarely change.

29. **Q:** Trade-off of reading availability from replicas?
    A: Lookups may be slightly stale, which is acceptable.
