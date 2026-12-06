# Price Tracking Service - CamelCamelCamel - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Price Tracking Service</b></summary>

![Price Tracking Service design](../z_assets/designs/28_price_tracking_service_camelcamelcamel/design.jpg)

</details>
<details>
<summary><b>Solution - Price Tracking Service</b></summary>

![Price Tracking Service solution](../z_assets/designs/28_price_tracking_service_camelcamelcamel/solution.jpg)

**Diagram (full resolution):**

![Price Tracking Service solution diagram](../z_assets/designs/28_price_tracking_service_camelcamelcamel/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. AP or CP for price tracking?  
   AP; stale prices are acceptable, downtime is not.

2. What read latency target for price history?  
   Under 500ms.

3. What notification freshness target? (conflict)  
   Takeaways: under 1 hour; My Answers HLD: cron runs every 2 hours.

4. Why not a single relational DB at 500M products?  
   Won't handle price history reads efficiently at that volume.

5. What stores suit price history at scale?  
   Time-series DB like InfluxDB or wide-column like Cassandra.

### Core Entities

6. What are the four core entities?  
   User, Product, PriceRecord, and Subscription.

7. What is Subscription?  
   Join entity linking a User to a Product they monitor.

> **Key takeaway:** Price tracking favors AP with under-500ms history reads and alerts within about an hour; at 500M products use a time-series or wide-column store; entities are User, Product, PriceRecord and Subscription (join entity).

### API

8. POST /subscribe or POST /subscriptions?  
   POST /subscriptions; plural noun names the resource, not the action.

9. How should price history paginate?  
   pageSize with a default (e.g., 50) plus cursor or page number.

10. Why add notification_type to subscriptions?  
    Extensible delivery (email, SMS) without hardcoding.

### High Level Design

11. What are the three crawler pipeline steps?  
    Fetch page, parse HTML into structured data, write to storage.

12. What triggers recurring crawls?  
    Scheduler enqueues products with stale last_crawled_at; crawler updates it.

13. Why store source_url on products?  
    Gives the crawler a concrete URL without reconstructing it.

14. Minimum subscription fields?  
    user_id, product_id, and threshold.

15. How does the basic alert cron work?  
    Read subscriptions, fetch latest price, notify if price ≤ threshold.

> **Key takeaway:** Use POST /subscriptions, paginate history with defaults, add notification_type for extensibility, crawl via fetch-parse-store driven by stale last_crawled_at with source_url stored, and baseline alerts with a cron comparing latest price to thresholds.

### Deep Dives

16. How should client-reported prices be validated? (conflict)  
    Takeaways: reject >50% deviation; My Answers: flag >80% drop or >500% increase for corroboration.

17. Why aren't timestamp/equality checks enough?  
    They don't stop extreme values like $0.01 or $99,999.

18. Why is check-then-insert unsafe?  
    Concurrent reports pass the check before any insert commits, creating duplicates.

19. What fixes duplicate product inserts?  
    Atomic upsert plus unique constraint on product ID or URL.

20. How are price change events emitted? (conflict)  
    Takeaways: CDC on Price DB into Kafka; My Answers: publish event on detection.

21. Why does a cron break near-real-time alerts?  
    Delivery depends on schedule timing rather than event arrival.

22. What index supports subscriber lookup?  
    Index on productID in subscriptions.

23. Should long-range charts return raw points?  
    No; choose resolution by window: hourly days, daily months, weekly year+.

24. Precomputed rollups vs on-the-fly aggregation? (conflict)  
    Takeaways: rollups cost storage and staleness; My Answers: TimescaleDB time_bucket, no precompute.

> **Key takeaway:** Validate crowd-sourced prices against extreme deviations, replace check-then-insert with atomic upserts on unique keys, emit price-change events (CDC to Kafka) instead of cron for timely alerts, index subscriptions by product, and downsample long charts by window.

## My Answers

### High Level Design

25. How are prices updated without an Amazon API?  
    Scheduled crawlers scrape product pages and parse HTML.

26. What limits basic crawling?  
    Millions of products and Amazon's rate limiting.

### Deep Dives

27. How does the Chrome extension help detect changes?  
    Crowd-sourced: captures prices as users browse and reports changes.

28. What do crawlers focus on then?  
    Subscribed products not recently viewed by extension users.

29. What happens on a repeated unchanged price?  
    Update "last seen" timestamp without creating a change event.

30. How does corroboration work?  
    Redis key price_update:{product_id}:{new_price}, 5-min TTL; accept after ~3 distinct users.

31. What is the reputation score for?  
    Weight trustworthy extensions; discount or block frequently invalidated ones.

32. How are new products discovered?  
    Extension reports unseen product pages; plus crawling New Releases and trending.

33. How are product URLs normalized?  
    Extract ASIN from /dp/{ASIN}/ or /gp/product/{ASIN}/, stripping tracking params.

34. How is concurrent discovery deduplicated?  
    Redis SET NX new_product:{ASIN} with 10-min TTL.

35. What is the DB safety net?  
    Unique constraint on ASIN.

> **Key takeaway:** Without an API, crawl but respect rate limits; a browser extension crowd-sources prices so crawlers focus on unviewed subscribed products; corroborate changes across ~3 users with Redis TTL keys and reputation scores, normalize URLs to ASIN, and dedupe discovery with SET NX plus a unique constraint.

36. How are duplicate crawl jobs avoided?  
    SQS deduplication or Kafka compaction key on ASIN.

37. What index finds affected subscribers?  
    Composite (product_id, price_threshold) with threshold ≥ new price.

38. What Redis structure speeds subscriber lookup?  
    Sorted set subscriptions:{product_id}, score = threshold; ZRANGEBYSCORE new_price +inf.

39. What is the sorted set lookup complexity?  
    O(log N + M).

40. Which is the source of truth for subscriptions?  
    The database; Redis is for fast lookups.

41. How are hot products with millions of subscribers handled?  
    Shard sorted set by hashed user IDs; parallel notification batches.

42. How are consumers scaled?  
    Partition by product_id ranges.

43. What chart latency is claimed?  
    Under 200ms even for year-long histories.

> **Key takeaway:** Dedupe crawl jobs by ASIN, find affected subscribers via a (product_id, threshold) index or Redis sorted set ZRANGEBYSCORE (DB stays source of truth), shard hot products' subscriber sets, and partition consumers by product range for sub-200ms charts.
