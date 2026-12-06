# Online Auction Platform - eBay - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Online Auction</b></summary>

![Online Auction design](../z_assets/designs/22_online_auction_platform_ebay/design.jpg)

</details>
<details>
<summary><b>Solution - Online Auction</b></summary>

![Online Auction solution](../z_assets/designs/22_online_auction_platform_ebay/solution.jpg)

**Diagram (full resolution):**

![Online Auction solution diagram](../z_assets/designs/22_online_auction_platform_ebay/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Consistency or availability for auctions?  
   Strong consistency; every bid depends on knowing the current highest bid.

2. What goes wrong with stale bid data?  
   Two users both think they're highest bidder; the result becomes invalid.

3. Why is durability critical for bids?  
   Every bid is user intent that must survive failures.

4. How is bid durability achieved?  
   A database with write-ahead logging or replication, not in-memory only.

5. What real-time bid display latency is targeted?  
   Around 200ms; above 500ms feels laggy.

6. What does that latency imply?  
   Push mechanisms (WebSockets or SSE) over polling.

> **Key takeaway:** Auctions need strong consistency (stale highest bid invalidates results) and durable bids via WAL or replication, with ~200ms real-time display that implies push (SSE/WebSockets).

### Core Entities

7. Why separate Product from Auction?  
   Product metadata stands alone and can be relisted without duplication.

### API

8. What should GET /auctions/:auctionId return?  
   The full object including current highest bid, not a list.

9. Singular or plural resource paths?  
   Plural consistently: /auctions.

10. How is user identity passed?  
    Authorization: Bearer JWT header, never the request body.

11. Where do startDate/endDate filters belong?  
    On collection endpoints, not single-resource endpoints.

### High Level Design

12. What keeps an auction page fresh after initial GET?  
    Polling, SSE, or WebSockets.

13. Why is polling an acceptable start?  
    Simplest to add to REST, acknowledging added latency and server load.

14. Who should own a combined auction + highest bid response?  
    One clear owner, e.g., the auction service, in a single response.

15. Why store each bid as its own row?  
    Preserves full history; marks each accepted or rejected without overwriting.

16. What is the correct bid processing order?  
    Read current highest, compare, then write with accepted/rejected status.

> **Key takeaway:** Separate Product from Auction, return the full auction with highest bid from one owner, use plural paths and JWT headers, put date filters on collections, start with polling for freshness, store every bid as a row with accepted/rejected status, and read-compare-write correctly.

### Deep Dives

17. Why aren't two SELECTs with a write between safe?  
    Still a race condition.

18. What is the OCC bid UPDATE?  
    SET maxBid, version+1 WHERE id, version = read AND maxBid < newBid.

19. What if 0 rows are affected?  
    The bid is rejected or retried.

20. What happens if a Kafka consumer crashes before committing offset?  
    The same message is redelivered.

21. How is redelivery made safe?  
    Client-generated bidId stored with unique constraint; skip if exists.

22. How are SSE updates scaled?  
    Redis Pub/Sub between bid service and realtime servers.

23. Which channels does a realtime server subscribe to?  
    Only auctions with active SSE connections; unsubscribe on last disconnect.

24. Why does salting a hot auction across shards hurt?  
    Breaks single-row conditional update; must merge sub-shards for true max.

25. How should hot auctions be handled? (conflict)  
    Takeaways: Kafka partition serialization plus in-memory maxBid; My Answers: initially "no need", later dedicated shards/replicas/cache.

> **Key takeaway:** Two SELECTs around a write still race, so use an OCC UPDATE with version and maxBid < newBid; make Kafka redelivery safe with client bidIds under a unique constraint; scale SSE with Redis Pub/Sub on active auctions only; don't salt hot auctions since it breaks the single-row check.

## My Answers

### High Level Design

26. What does posting an auction store?  
    Item details, starting price, end date in Auction and Item tables.

27. What does the Bidding Service do?  
    Reads current highest, validates, stores bid as accepted or rejected.

### Deep Dives

28. How is strong bid consistency achieved?  
    OCC in a transaction updating max bid field and inserting bid atomically.

29. Why OCC over locks?  
    Avoids locks and scales well under high concurrency.

30. What columns support bid OCC?  
    current_max_bid, version, and max_bid_user_id on auctions.

31. What does the initial read check?  
    status = 'active' AND end_time > NOW().

32. How are OCC retries bounded?  
    Max ~5 attempts with exponential backoff.

33. What if a bid loses repeatedly?  
    Return an error or fall back to per-auction serialized queue.

34. How does Kafka make bids durable?  
    Bids persisted to queue first; service consumes asynchronously and recovers.

35. When is the Kafka offset committed?  
    Only after the DB transaction succeeds, using manual commits.

> **Key takeaway:** Bidding Service validates an active, unexpired auction and atomically updates current_max_bid/version while inserting the bid (OCC over locks), with bounded retries then a serialized queue; Kafka persists bids first and offsets commit only after the DB transaction.

36. What handles two consumers processing the same message during rebalance?  
    Unique bid_id constraint; violation treated as successful no-op.

37. How long is the bid_id index kept?  
    Indefinitely, or at least Kafka retention plus a safety margin.

38. What overall semantics result?  
    Exactly-once from the user's perspective despite at-least-once delivery.

39. Does SSE fan-out need consistent hashing?  
    No; any server serves any auction via Redis channels; round-robin LB.

40. What is the Redis channel naming?  
    auction_updates:{auction_id}.

41. How is Redis kept from bottlenecking?  
    Shard Redis by auction_id.

42. What is the DB scale requirement?  
    50K concurrent writes and 50TB of data per year.

43. What is the shard key?  
    Auction ID, keeping bids and auctions on the same shard.

> **Key takeaway:** A unique bid_id makes rebalance duplicates no-ops, giving user-visible exactly-once; SSE needs no consistent hashing with per-auction Redis channels sharded by auction_id; shard the DB by auction id to keep bids and auctions together at 50K writes/s.

44. Why might hot auctions be self-limiting?  
    Bids cost money; more bids price people out.

45. Where is routing metadata stored?  
    Zookeeper, cached locally with ~30 second TTL refresh.

46. When is a shard considered hot?  
    Above ~70% of capacity.

47. How is a hot auction migrated?  
    Dual-write to old and new shard, copy, switch reads, stop old writes.

48. How are hot auction reads served?  
    Read replicas, or Redis max-bid cache with ~1 second TTL.

49. Where do cross-auction analytics run?  
    A data warehouse populated via CDC.

50. What is predictive scaling here?  
    Scale shards up as auctions approach end times.

> **Key takeaway:** Hot auctions self-limit since bids cost money; keep routing in ZooKeeper with local caching, migrate hot shards via dual-write, serve reads from replicas or a 1s cache, run analytics in a warehouse via CDC, and scale shards before auctions end.
