# Food Review App - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Solution - Food Review App</b></summary>

![Food Review App solution](../z_assets/designs/13_food_review_app/solution.jpg)

**Diagram (full resolution):**

![Food Review App solution diagram](../z_assets/designs/13_food_review_app/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Do all features need the same consistency?  
   No; votes/reviews can be eventual, payouts need strong consistency.

2. How do you decide consistency per feature?  
   Ask what stale data costs for each feature.

3. What read latency target is used?  
   Sub-500ms read latency.

4. What does a 100:1 read-to-write ratio imply?  
   Optimize reads: caching layers, read replicas, CDNs.

### Core Entities

5. Why model Vote as its own entity?  
   Enforces one vote per user per review and supports vote changes.

6. Why model Payout separately from Review?  
   Track payment status independently and prevent duplicate payouts.

> **Key takeaway:** Pick consistency per feature by the cost of staleness (votes eventual, payouts strong); sub-500ms reads and a 100:1 read ratio call for caches and replicas; Vote and Payout are separate entities for uniqueness and status tracking.

### API

7. Should payout endpoints be public?  
   No; payouts are triggered internally; exposure risks security and breaks least privilege.

8. One vote endpoint or two?  
   One endpoint with a vote_type enum; easy to extend.

9. Why return aggregate rating with the review list?  
   Avoids an extra round trip and reduces frontend complexity.

### High Level Design

10. Minimum Vote record fields?  
    user_id, review_id, and vote_type.

11. What backs a helpfulness sort?  
    upvote_count and downvote_count columns, or a precomputed score column.

12. Where should payout thresholds come from?  
    A config table or environment setting, not hardcoded.

13. Why avoid hardcoded thresholds?  
    Business rules should change without a code deploy.

> **Key takeaway:** Keep payout triggers internal, use one vote endpoint with a vote_type enum, return the aggregate rating with the list, back helpfulness sort with counts or a precomputed score, and keep thresholds in config not code.

### Deep Dives

14. What must a composite-sort cursor contain?  
    Both helpfulness score AND review ID.

15. Why include review ID in the cursor?  
    Tiebreaker prevents duplicate or skipped results for equal scores.

16. What does the transactional outbox solve?  
    Reliability gap between saving state and publishing work.

17. How does the outbox work?  
    Write intent and outbox event in one transaction; poller delivers events.

18. What does the outbox avoid needing?  
    Distributed transactions.

19. How are payment retries made safe?  
    Idempotency key derived from payout ID, sent to provider every attempt.

20. What outcome do idempotency keys achieve?  
    Exactly-once business outcomes despite at-least-once delivery.

> **Key takeaway:** Composite-sort cursors need score plus review id as tiebreaker; the transactional outbox reliably links state changes to published work without distributed transactions; payout-id idempotency keys give exactly-once outcomes over at-least-once delivery.

## My Answers

### High Level Design

21. What is verified before accepting a review?  
    That the user actually ordered the item.

22. How are duplicate reviews prevented?  
    Unique constraint on (user_id, item_id).

23. How is aggregate rating maintained?  
    Precomputed average and count on item row, updated per new review.

24. How is helpfulness score defined?  
    Upvotes minus downvotes.

25. How are vote changes handled?  
    Unique (user_id, review_id); update vote type and adjust counts in one transaction.

26. How are duplicate payouts prevented? (conflict)  
    HLD: unique constraint on review_id; deep dive: unique on review_id + threshold_level.

> **Key takeaway:** Verify the user ordered the item, prevent duplicate reviews and votes with unique constraints, maintain precomputed average and count, define helpfulness as up minus down, and adjust counts in the same transaction as vote changes.

### Deep Dives

27. How do you scale 10k votes/sec on one review?  
    Vote table for correctness; Redis INCR counter for display.

28. How many ops/sec can Redis do on one key?  
    100k+; no sharded counters needed.

29. How is Redis counter drift corrected?  
    Reconciliation worker every few minutes overwrites from Vote table.

30. What if Redis is down?  
    Fall back to querying the Vote table; slower but accurate.

31. What is the key vote-scaling insight?  
    Separate correctness (unique constraint) from performance (Redis counter), reconciled.

32. What payout states exist?  
    PENDING, PROCESSING, SUCCESS.

33. How do outbox events reach the worker?  
    Publisher polls outbox, publishes to SQS, marks sent.

34. How is payout success confirmed?  
    Provider webhook callback moves payout to SUCCESS.

> **Key takeaway:** Separate correctness (Vote table with unique constraint) from performance (Redis INCR display counter) and reconcile periodically, falling back to the DB if Redis is down; payouts go PENDING -> PROCESSING -> SUCCESS via outbox, SQS and provider webhooks.

35. What if the webhook never arrives?  
    Reconciliation every 15 min queries provider for payouts in PROCESSING over 10 min.

36. Why an immutable audit table?  
    Full paper trail of every state transition.

37. What index serves sorted reviews?  
    Composite (item_id, helpfulness_score), extended with review_id DESC.

38. What cache layer handles peaks?  
    Cache-aside with 30–60 second TTL.

39. Why is 30–60s staleness acceptable?  
    Eventual consistency was accepted for reviews.

40. How are cache stampedes reduced?  
    Add jitter to TTLs so items don't expire together.

41. What if the cache goes down?  
    Indexed query returns in single-digit milliseconds, under 500ms.

42. Why do ties break pagination?  
    Postgres returns tied rows in nondeterministic order across requests.

> **Key takeaway:** Reconcile stuck PROCESSING payouts by polling the provider, keep an immutable audit table, index (item_id, helpfulness_score, review_id), use cache-aside with jittered 30-60s TTLs, and remember ties make Postgres order nondeterministic.

43. What is the composite sort key?  
    (helpfulness_score DESC, review_id DESC).

44. What is the next-page query predicate?  
    (helpfulness_score, review_id) < (last_score, last_review_id), row-value comparison.

45. Why not freeze a sorted snapshot per session?  
    Heavyweight and rarely worth it for review browsing.

46. How is result-set cardinality stabilized?  
    Cursor carries first-page timestamp; filter reviews created at or before it.

47. How are page cache keys structured?  
    reviews:item:{item_id}:cursor:{last_score}:{last_review_id}:limit:{N}.

48. Which page benefits most from caching?  
    The first page; deeper pages fragment naturally.

49. Why cache the aggregate separately?  
    Bundling would invalidate every page cache on each new review.

50. How could review IDs in cursors be hidden?  
    Base64-encode the cursor tuple (cosmetic only).

> **Key takeaway:** Paginate with row-value comparison on (score DESC, id DESC), stabilize results with a first-page timestamp instead of frozen snapshots, cache mainly the first page with cursor-based keys, cache the aggregate separately, and Base64 cursors only for cosmetics.
