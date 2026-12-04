# Food Review App — Review

## Key Takeaways to Remember

- **Pick consistency per feature**: reviews/votes eventual, payouts strong.
- **Correctness lives in the DB** (unique constraints); **performance lives in Redis** (counters) + reconciliation.
- **Exactly-once payouts = transactional outbox + provider idempotency key + reconciliation job**.
- **Composite cursor (score, id)** with row-value comparison prevents skips and duplicates.
- **Cache-aside with 30–60s TTL + jitter** for sub-500ms reads.
- **Never expose payout endpoints publicly**; read thresholds from config.

## Key Takeaways

### Requirements

1. **Q:** Do all features need the same consistency?
   A: No; votes/reviews can be eventual, payouts need strong consistency.

2. **Q:** How do you decide consistency per feature?
   A: Ask what stale data costs for each feature.

3. **Q:** What read latency target is used?
   A: Sub-500ms read latency.

4. **Q:** What does a 100:1 read-to-write ratio imply?
   A: Optimize reads: caching layers, read replicas, CDNs.

### Core Entities

5. **Q:** Why model Vote as its own entity?
   A: Enforces one vote per user per review and supports vote changes.

6. **Q:** Why model Payout separately from Review?
   A: Track payment status independently and prevent duplicate payouts.

### API

7. **Q:** Should payout endpoints be public?
   A: No; payouts are triggered internally; exposure risks security and breaks least privilege.

8. **Q:** One vote endpoint or two?
   A: One endpoint with a vote_type enum; easy to extend.

9. **Q:** Why return aggregate rating with the review list?
   A: Avoids an extra round trip and reduces frontend complexity.

### High Level Design

10. **Q:** Minimum Vote record fields?
    A: user_id, review_id, and vote_type.

11. **Q:** What backs a helpfulness sort?
    A: upvote_count and downvote_count columns, or a precomputed score column.

12. **Q:** Where should payout thresholds come from?
    A: A config table or environment setting, not hardcoded.

13. **Q:** Why avoid hardcoded thresholds?
    A: Business rules should change without a code deploy.

### Deep Dives

14. **Q:** What must a composite-sort cursor contain?
    A: Both helpfulness score AND review ID.

15. **Q:** Why include review ID in the cursor?
    A: Tiebreaker prevents duplicate or skipped results for equal scores.

16. **Q:** What does the transactional outbox solve?
    A: Reliability gap between saving state and publishing work.

17. **Q:** How does the outbox work?
    A: Write intent and outbox event in one transaction; poller delivers events.

18. **Q:** What does the outbox avoid needing?
    A: Distributed transactions.

19. **Q:** How are payment retries made safe?
    A: Idempotency key derived from payout ID, sent to provider every attempt.

20. **Q:** What outcome do idempotency keys achieve?
    A: Exactly-once business outcomes despite at-least-once delivery.

## My Answers

### High Level Design

21. **Q:** What is verified before accepting a review?
    A: That the user actually ordered the item.

22. **Q:** How are duplicate reviews prevented?
    A: Unique constraint on (user_id, item_id).

23. **Q:** How is aggregate rating maintained?
    A: Precomputed average and count on item row, updated per new review.

24. **Q:** How is helpfulness score defined?
    A: Upvotes minus downvotes.

25. **Q:** How are vote changes handled?
    A: Unique (user_id, review_id); update vote type and adjust counts in one transaction.

26. **Q:** How are duplicate payouts prevented? (conflict)
    A: HLD: unique constraint on review_id; deep dive: unique on review_id + threshold_level.

### Deep Dives

27. **Q:** How do you scale 10k votes/sec on one review?
    A: Vote table for correctness; Redis INCR counter for display.

28. **Q:** How many ops/sec can Redis do on one key?
    A: 100k+; no sharded counters needed.

29. **Q:** How is Redis counter drift corrected?
    A: Reconciliation worker every few minutes overwrites from Vote table.

30. **Q:** What if Redis is down?
    A: Fall back to querying the Vote table; slower but accurate.

31. **Q:** What is the key vote-scaling insight?
    A: Separate correctness (unique constraint) from performance (Redis counter), reconciled.

32. **Q:** What payout states exist?
    A: PENDING, PROCESSING, SUCCESS.

33. **Q:** How do outbox events reach the worker?
    A: Publisher polls outbox, publishes to SQS, marks sent.

34. **Q:** How is payout success confirmed?
    A: Provider webhook callback moves payout to SUCCESS.

35. **Q:** What if the webhook never arrives?
    A: Reconciliation every 15 min queries provider for payouts in PROCESSING over 10 min.

36. **Q:** Why an immutable audit table?
    A: Full paper trail of every state transition.

37. **Q:** What index serves sorted reviews?
    A: Composite (item_id, helpfulness_score), extended with review_id DESC.

38. **Q:** What cache layer handles peaks?
    A: Cache-aside with 30–60 second TTL.

39. **Q:** Why is 30–60s staleness acceptable?
    A: Eventual consistency was accepted for reviews.

40. **Q:** How are cache stampedes reduced?
    A: Add jitter to TTLs so items don't expire together.

41. **Q:** What if the cache goes down?
    A: Indexed query returns in single-digit milliseconds, under 500ms.

42. **Q:** Why do ties break pagination?
    A: Postgres returns tied rows in nondeterministic order across requests.

43. **Q:** What is the composite sort key?
    A: (helpfulness_score DESC, review_id DESC).

44. **Q:** What is the next-page query predicate?
    A: (helpfulness_score, review_id) < (last_score, last_review_id), row-value comparison.

45. **Q:** Why not freeze a sorted snapshot per session?
    A: Heavyweight and rarely worth it for review browsing.

46. **Q:** How is result-set cardinality stabilized?
    A: Cursor carries first-page timestamp; filter reviews created at or before it.

47. **Q:** How are page cache keys structured?
    A: reviews:item:{item_id}:cursor:{last_score}:{last_review_id}:limit:{N}.

48. **Q:** Which page benefits most from caching?
    A: The first page; deeper pages fragment naturally.

49. **Q:** Why cache the aggregate separately?
    A: Bundling would invalidate every page cache on each new review.

50. **Q:** How could review IDs in cursors be hidden?
    A: Base64-encode the cursor tuple (cosmetic only).
