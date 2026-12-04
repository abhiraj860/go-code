# Price Tracking Service - CamelCamelCamel — Review

## Key Takeaways to Remember

- **AP; <500ms history reads, <1h alert freshness**.
- **Crowd-source prices via extension** with deviation checks and corroboration.
- **Atomic upsert + unique constraint** to dedupe new products.
- **Event-driven alerts (CDC → Kafka)**; cron breaks real-time guarantees.
- **Index subscriptions by (product_id, threshold)** for fast lookup.
- **Chart resolution by window** (hourly/daily/weekly) with time-bucket aggregation.

## Key Takeaways

### Requirements

1. **Q:** AP or CP for price tracking?
   A: AP; stale prices are acceptable, downtime is not.

2. **Q:** What read latency target for price history?
   A: Under 500ms.

3. **Q:** What notification freshness target? (conflict)
   A: Takeaways: under 1 hour; My Answers HLD: cron runs every 2 hours.

4. **Q:** Why not a single relational DB at 500M products?
   A: Won't handle price history reads efficiently at that volume.

5. **Q:** What stores suit price history at scale?
   A: Time-series DB like InfluxDB or wide-column like Cassandra.

### Core Entities

6. **Q:** What are the four core entities?
   A: User, Product, PriceRecord, and Subscription.

7. **Q:** What is Subscription?
   A: Join entity linking a User to a Product they monitor.

### API

8. **Q:** POST /subscribe or POST /subscriptions?
   A: POST /subscriptions; plural noun names the resource, not the action.

9. **Q:** How should price history paginate?
   A: pageSize with a default (e.g., 50) plus cursor or page number.

10. **Q:** Why add notification_type to subscriptions?
    A: Extensible delivery (email, SMS) without hardcoding.

### High Level Design

11. **Q:** What are the three crawler pipeline steps?
    A: Fetch page, parse HTML into structured data, write to storage.

12. **Q:** What triggers recurring crawls?
    A: Scheduler enqueues products with stale last_crawled_at; crawler updates it.

13. **Q:** Why store source_url on products?
    A: Gives the crawler a concrete URL without reconstructing it.

14. **Q:** Minimum subscription fields?
    A: user_id, product_id, and threshold.

15. **Q:** How does the basic alert cron work?
    A: Read subscriptions, fetch latest price, notify if price ≤ threshold.

### Deep Dives

16. **Q:** How should client-reported prices be validated? (conflict)
    A: Takeaways: reject >50% deviation; My Answers: flag >80% drop or >500% increase for corroboration.

17. **Q:** Why aren't timestamp/equality checks enough?
    A: They don't stop extreme values like $0.01 or $99,999.

18. **Q:** Why is check-then-insert unsafe?
    A: Concurrent reports pass the check before any insert commits, creating duplicates.

19. **Q:** What fixes duplicate product inserts?
    A: Atomic upsert plus unique constraint on product ID or URL.

20. **Q:** How are price change events emitted? (conflict)
    A: Takeaways: CDC on Price DB into Kafka; My Answers: publish event on detection.

21. **Q:** Why does a cron break near-real-time alerts?
    A: Delivery depends on schedule timing rather than event arrival.

22. **Q:** What index supports subscriber lookup?
    A: Index on productID in subscriptions.

23. **Q:** Should long-range charts return raw points?
    A: No; choose resolution by window: hourly days, daily months, weekly year+.

24. **Q:** Precomputed rollups vs on-the-fly aggregation? (conflict)
    A: Takeaways: rollups cost storage and staleness; My Answers: TimescaleDB time_bucket, no precompute.

## My Answers

### High Level Design

25. **Q:** How are prices updated without an Amazon API?
    A: Scheduled crawlers scrape product pages and parse HTML.

26. **Q:** What limits basic crawling?
    A: Millions of products and Amazon's rate limiting.

### Deep Dives

27. **Q:** How does the Chrome extension help detect changes?
    A: Crowd-sourced: captures prices as users browse and reports changes.

28. **Q:** What do crawlers focus on then?
    A: Subscribed products not recently viewed by extension users.

29. **Q:** What happens on a repeated unchanged price?
    A: Update "last seen" timestamp without creating a change event.

30. **Q:** How does corroboration work?
    A: Redis key price_update:{product_id}:{new_price}, 5-min TTL; accept after ~3 distinct users.

31. **Q:** What is the reputation score for?
    A: Weight trustworthy extensions; discount or block frequently invalidated ones.

32. **Q:** How are new products discovered?
    A: Extension reports unseen product pages; plus crawling New Releases and trending.

33. **Q:** How are product URLs normalized?
    A: Extract ASIN from /dp/{ASIN}/ or /gp/product/{ASIN}/, stripping tracking params.

34. **Q:** How is concurrent discovery deduplicated?
    A: Redis SET NX new_product:{ASIN} with 10-min TTL.

35. **Q:** What is the DB safety net?
    A: Unique constraint on ASIN.

36. **Q:** How are duplicate crawl jobs avoided?
    A: SQS deduplication or Kafka compaction key on ASIN.

37. **Q:** What index finds affected subscribers?
    A: Composite (product_id, price_threshold) with threshold ≥ new price.

38. **Q:** What Redis structure speeds subscriber lookup?
    A: Sorted set subscriptions:{product_id}, score = threshold; ZRANGEBYSCORE new_price +inf.

39. **Q:** What is the sorted set lookup complexity?
    A: O(log N + M).

40. **Q:** Which is the source of truth for subscriptions?
    A: The database; Redis is for fast lookups.

41. **Q:** How are hot products with millions of subscribers handled?
    A: Shard sorted set by hashed user IDs; parallel notification batches.

42. **Q:** How are consumers scaled?
    A: Partition by product_id ranges.

43. **Q:** What chart latency is claimed?
    A: Under 200ms even for year-long histories.
