# Local Delivery Service - Gopuff - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Local Delivery Service</b></summary>

![Local Delivery Service design](../z_assets/designs/17_local_delivery_service_gopuff/design.jpg)

</details>
<details>
<summary><b>Solution - Local Delivery Service</b></summary>

![Local Delivery Service solution](../z_assets/designs/17_local_delivery_service_gopuff/solution.jpg)

**Diagram (full resolution):**

![Local Delivery Service solution diagram](../z_assets/designs/17_local_delivery_service_gopuff/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What consistency suits availability queries?  
   Eventual consistency; a slightly stale count is acceptable.

2. What latency target for availability reads?  
   Around 100ms.

3. What consistency must order placement have?  
   Strong; two users must never buy the same unique physical item.

4. How is strong order consistency typically achieved?  
   A database transaction or locking mechanism.

### Core Entities

5. What are the four core entities?  
   Catalog Item, Inventory, Fulfillment Center, and Order.

6. What is an Order Item?  
   Join table linking Orders to Catalog Items with quantity and price at purchase.

7. Is Order Item a top-level entity early on?  
   No; it's an implementation detail.

> **Key takeaway:** Availability reads are eventually consistent (~100ms) but order placement must be strongly consistent via a DB transaction or lock; entities are Catalog Item, Inventory, Fulfillment Center and Order (Order Item is a detail).

### API

8. Why use query params for GET filtering?  
   GET requests have no body; e.g., GET /availability?location=NYC&item=pizza.

9. Why use a body for POST /order?  
   Data is complex, sensitive, and not idempotent.

### High Level Design

10. Resolve travel time per item or per fulfillment center?  
    Per fulfillment center; per-item collapses as the catalog grows.

11. What is the delivery eligibility flow?  
    Find nearby centers, filter by one-hour travel via mapping service, return their stocked items.

12. Why must ordering re-check inventory?  
    The availability read can go stale before checkout.

13. What happens in the order transaction?  
    Check inventory, decrement stock, insert order, all-or-nothing.

14. Why no distributed locks needed?  
    Inventory and orders share one relational database.

> **Key takeaway:** Use query params for GET filters and a body for POST orders; compute travel time per fulfillment center, re-check inventory at checkout, and do check-decrement-insert in one transaction, so no distributed locks are needed with a single DB.

### Deep Dives

15. Why are raw lat/long bad cache keys?  
    Users a block apart generate different keys and miss shared results.

16. What cache key should be used instead?  
    A geohash prefix shared by nearby users.

17. What area does a 6-character geohash cover?  
    Roughly a 1km square.

18. Does caching eliminate DB load?  
    No; expiry and warm-up fall back to the database.

19. How is the primary protected on cache misses?  
    Reads to read replicas; writes stay on the primary.

20. Why partition the DB by region?  
    Chicago queries hit only the Chicago partition, not a global table.

> **Key takeaway:** Cache by geohash prefix (6 chars is ~1km) instead of raw lat/long, send cache misses to read replicas, and partition the DB by region so queries stay local.

## My Answers

### High Level Design

21. Why is no specialized index strictly needed for fulfillment centers?  
    They rarely move and are few (<10k); PostGIS makes it faster.

22. How is the one-hour constraint computed?  
    External service finds centers reachable within one hour, then items present there.

23. What extension helps location queries?  
    PostGIS for Postgres.

24. What does the one-hour answer say beyond that?  
    Unclear in text.

25. What is the basic order solution?  
    Postgres Orders table; availability check, decrement inventory, write order.

26. What three steps run in the race-free order transaction?  
    Check availability at chosen locations, decrement counts, create Order record.

> **Key takeaway:** Few, static fulfillment centers need no special index (PostGIS helps); a mapping service finds centers within one hour, and the race-free order transaction checks availability, decrements and creates the order.

### Deep Dives

27. How is nearby-center lookup cached?  
    Separate service with geohash-prefix cache keys.

28. Why can service instances cache centers locally with long TTL?  
    Fulfillment centers rarely change.

29. Trade-off of reading availability from replicas?  
    Lookups may be slightly stale, which is acceptable.

> **Key takeaway:** Cache nearby-center lookups with geohash keys and long local TTLs since centers rarely change, accepting slightly stale availability from replicas.
