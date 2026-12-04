# Online Auction Platform - eBay — Review

## Key Takeaways to Remember

- **Auctions need strong consistency (CP) and durability**.
- **OCC via single conditional UPDATE** (version and maxBid < newBid); 0 rows = reject/retry.
- **Kafka for bid durability + idempotent bidId** with unique constraint.
- **SSE + Redis pub/sub** for real-time bids (~200ms).
- **Store every bid as a row** to preserve history.
- **Shard by auctionId**; salting breaks the single-row max-bid update.

## Key Takeaways

### Requirements

1. **Q:** Consistency or availability for auctions?
   A: Strong consistency; every bid depends on knowing the current highest bid.

2. **Q:** What goes wrong with stale bid data?
   A: Two users both think they're highest bidder; the result becomes invalid.

3. **Q:** Why is durability critical for bids?
   A: Every bid is user intent that must survive failures.

4. **Q:** How is bid durability achieved?
   A: A database with write-ahead logging or replication, not in-memory only.

5. **Q:** What real-time bid display latency is targeted?
   A: Around 200ms; above 500ms feels laggy.

6. **Q:** What does that latency imply?
   A: Push mechanisms (WebSockets or SSE) over polling.

### Core Entities

7. **Q:** Why separate Product from Auction?
   A: Product metadata stands alone and can be relisted without duplication.

### API

8. **Q:** What should GET /auctions/:auctionId return?
   A: The full object including current highest bid, not a list.

9. **Q:** Singular or plural resource paths?
   A: Plural consistently: /auctions.

10. **Q:** How is user identity passed?
    A: Authorization: Bearer JWT header, never the request body.

11. **Q:** Where do startDate/endDate filters belong?
    A: On collection endpoints, not single-resource endpoints.

### High Level Design

12. **Q:** What keeps an auction page fresh after initial GET?
    A: Polling, SSE, or WebSockets.

13. **Q:** Why is polling an acceptable start?
    A: Simplest to add to REST, acknowledging added latency and server load.

14. **Q:** Who should own a combined auction + highest bid response?
    A: One clear owner, e.g., the auction service, in a single response.

15. **Q:** Why store each bid as its own row?
    A: Preserves full history; marks each accepted or rejected without overwriting.

16. **Q:** What is the correct bid processing order?
    A: Read current highest, compare, then write with accepted/rejected status.

### Deep Dives

17. **Q:** Why aren't two SELECTs with a write between safe?
    A: Still a race condition.

18. **Q:** What is the OCC bid UPDATE?
    A: SET maxBid, version+1 WHERE id, version = read AND maxBid < newBid.

19. **Q:** What if 0 rows are affected?
    A: The bid is rejected or retried.

20. **Q:** What happens if a Kafka consumer crashes before committing offset?
    A: The same message is redelivered.

21. **Q:** How is redelivery made safe?
    A: Client-generated bidId stored with unique constraint; skip if exists.

22. **Q:** How are SSE updates scaled?
    A: Redis Pub/Sub between bid service and realtime servers.

23. **Q:** Which channels does a realtime server subscribe to?
    A: Only auctions with active SSE connections; unsubscribe on last disconnect.

24. **Q:** Why does salting a hot auction across shards hurt?
    A: Breaks single-row conditional update; must merge sub-shards for true max.

25. **Q:** How should hot auctions be handled? (conflict)
    A: Takeaways: Kafka partition serialization plus in-memory maxBid; My Answers: initially "no need", later dedicated shards/replicas/cache.

## My Answers

### High Level Design

26. **Q:** What does posting an auction store?
    A: Item details, starting price, end date in Auction and Item tables.

27. **Q:** What does the Bidding Service do?
    A: Reads current highest, validates, stores bid as accepted or rejected.

### Deep Dives

28. **Q:** How is strong bid consistency achieved?
    A: OCC in a transaction updating max bid field and inserting bid atomically.

29. **Q:** Why OCC over locks?
    A: Avoids locks and scales well under high concurrency.

30. **Q:** What columns support bid OCC?
    A: current_max_bid, version, and max_bid_user_id on auctions.

31. **Q:** What does the initial read check?
    A: status = 'active' AND end_time > NOW().

32. **Q:** How are OCC retries bounded?
    A: Max ~5 attempts with exponential backoff.

33. **Q:** What if a bid loses repeatedly?
    A: Return an error or fall back to per-auction serialized queue.

34. **Q:** How does Kafka make bids durable?
    A: Bids persisted to queue first; service consumes asynchronously and recovers.

35. **Q:** When is the Kafka offset committed?
    A: Only after the DB transaction succeeds, using manual commits.

36. **Q:** What handles two consumers processing the same message during rebalance?
    A: Unique bid_id constraint; violation treated as successful no-op.

37. **Q:** How long is the bid_id index kept?
    A: Indefinitely, or at least Kafka retention plus a safety margin.

38. **Q:** What overall semantics result?
    A: Exactly-once from the user's perspective despite at-least-once delivery.

39. **Q:** Does SSE fan-out need consistent hashing?
    A: No; any server serves any auction via Redis channels; round-robin LB.

40. **Q:** What is the Redis channel naming?
    A: auction_updates:{auction_id}.

41. **Q:** How is Redis kept from bottlenecking?
    A: Shard Redis by auction_id.

42. **Q:** What is the DB scale requirement?
    A: 50K concurrent writes and 50TB of data per year.

43. **Q:** What is the shard key?
    A: Auction ID, keeping bids and auctions on the same shard.

44. **Q:** Why might hot auctions be self-limiting?
    A: Bids cost money; more bids price people out.

45. **Q:** Where is routing metadata stored?
    A: Zookeeper, cached locally with ~30 second TTL refresh.

46. **Q:** When is a shard considered hot?
    A: Above ~70% of capacity.

47. **Q:** How is a hot auction migrated?
    A: Dual-write to old and new shard, copy, switch reads, stop old writes.

48. **Q:** How are hot auction reads served?
    A: Read replicas, or Redis max-bid cache with ~1 second TTL.

49. **Q:** Where do cross-auction analytics run?
    A: A data warehouse populated via CDC.

50. **Q:** What is predictive scaling here?
    A: Scale shards up as auctions approach end times.
