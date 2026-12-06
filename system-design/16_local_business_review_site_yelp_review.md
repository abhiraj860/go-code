# Local Business Review Site - Yelp - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Yelp</b></summary>

![Yelp design](../z_assets/designs/16_local_business_review_site_yelp/design.jpg)

</details>
<details>
<summary><b>Solution - Yelp</b></summary>

![Yelp solution](../z_assets/designs/16_local_business_review_site_yelp/solution.jpg)

**Diagram (full resolution):**

![Yelp solution diagram](../z_assets/designs/16_local_business_review_site_yelp/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. Why is eventual consistency fine for Yelp reviews?  
   A review taking seconds or minutes to propagate is acceptable; users don't expect real-time.

2. How should scale numbers be framed for read-heavy systems?  
   By operations driven: 100M DAU means massive reads; writes far less frequent.

3. What does the read/write distinction justify?  
   Read replicas or aggressive caching.

### Core Entities

4. What are the three foundational entities?  
   Business, User, and Review.

5. What does a Business hold?  
   Name, address, category, and location coordinates.

6. What does a Review hold?  
   Rating, text, and foreign keys to Business and User.

> **Key takeaway:** Reviews tolerate eventual consistency; frame scale by read vs write load to justify replicas and caching; core entities are Business (with coordinates), User and Review.

### API

7. What params does location search need?  
   lat and lng, plus query, category, page, pageSize.

8. Correct query string format?  
   Starts with '?', '&' between params: /businesses/:id/reviews?page={}&pageSize={}.

9. Where should JWTs be passed?  
   Authorization header, not URL or body.

10. Why not put credentials in URLs?  
    URLs get stored in server logs, browser history, and proxy logs.

11. What should a create POST return?  
    The created object or at least its ID.

### High Level Design

12. How should a search endpoint be described?  
    Name query params explicitly; response is a list of matching records.

13. How do you speed basic search without new infrastructure?  
    Index on name and category to avoid full table scans.

14. Where does the foreign key live in business-to-reviews?  
    On the child (reviews.businessId), not the parent.

15. Why validate referenced entities before writing?  
    Prevents orphaned records, e.g., reviews for nonexistent businesses.

> **Key takeaway:** Location search takes lat/lng plus filters with correct query strings, JWTs go in the Authorization header never URLs, POST returns the created object, index name and category, put foreign keys on the child, and validate references before writes.

### Deep Dives

16. What does OCC require?  
    A version field; UPDATE ... WHERE version = <read_version>.

17. How is an OCC conflict detected?  
    Zero rows updated; then retry.

18. Is OCC or locking needed with a unique (userId, businessId) constraint?  
    No; the DB guarantees one insert wins; extra locking is over-engineering.

19. What does the losing duplicate request get? (conflict)  
    Takeaways: 409 Conflict; My Answers: convert to update with 200 OK, or 409.

20. How is a single business lat/long change handled? (conflict)  
    Takeaways: recompute synchronously in same transaction; My Answers: Kafka event to Location Tagger after commit.

21. How is a boundary change handled?  
    Batch job finds affected businesses, re-runs point-in-polygon, overwrites location names.

22. Why do boundary and lat/long changes differ?  
    Blast radius: one business vs potentially thousands.

23. How is the boundary batch job scoped? (conflict)  
    Takeaways: businesses whose stored names include the region; My Answers: symmetric-difference geospatial query.

> **Key takeaway:** OCC uses a version column and retries on zero rows updated; a unique (userId, businessId) constraint alone handles duplicate reviews; recompute a single business's location tags immediately but run boundary changes as scoped batch jobs because of blast radius.

## My Answers

### High Level Design

24. How does basic search work?  
    Search Service queries DB with WHERE clauses on name, category, location.

25. How are business details and reviews fetched?  
    Business Service joins business and review tables.

26. What does POST review include?  
    businessId, userId, rating, and review text.

### Deep Dives

> **Key takeaway:** Basic design: Search Service queries with WHERE clauses, Business Service joins business and reviews, and POST review carries business, user, rating and text.

27. What columns support fast average rating?  
    avgRating, numRatings, and version on the business table.

28. Why must rating updates be atomic?  
    Concurrent reviews could lose an update or miscompute the average.

29. Row locking or OCC?  
    Either works; the design uses OCC with version check.

30. What is the OCC UPDATE statement?  
    SET avgRating, numRatings, version+1 WHERE businessId = ? AND version = 5.

31. How does the losing writer detect conflict?  
    Returned rowcount is zero.

32. What does the loser do?  
    Re-fetch row, recompute average, retry UPDATE with new version.

33. What backoff limits retries?  
    Exponential with jitter, 10ms to 500ms, capped at 5 retries.

34. What if retries are exhausted?  
    Queue for async processing or return an error to retry.

35. What avoids read-then-write under high contention?  
    Atomic UPDATE computing avgRating and numRatings in SQL.

> **Key takeaway:** Keep avgRating, numRatings and version on the business and update atomically via OCC (loser re-reads and retries with jittered backoff, capped, then async) or a single atomic SQL UPDATE under high contention.

36. How is one review per user per business enforced?  
    Composite primary key on (businessId, userId).

37. What Postgres error code signals a duplicate?  
    23505, unique constraint violation.

38. How is avgRating updated when insert becomes update?  
    Subtract old rating's contribution, add new; read old within transaction.

39. What isolation level is sufficient?  
    READ COMMITTED.

40. What do duplicate-attempt logs inform?  
    UI improvements like graying out "Write a Review".

41. Why add Elasticsearch?  
    Excels at full-text and geospatial querying, offloading the primary DB.

42. What makes Elasticsearch full-text search fast?  
    Its inverted index structure.

43. How is Elasticsearch kept in sync?  
    Change data capture, accepting slight eventual consistency.

44. How are named locations searched?  
    Precompute polygon containment; store location strings on business and index.

> **Key takeaway:** Composite key on (businessId, userId) with Postgres 23505 for duplicates, adjust the average by swapping old rating for new, READ COMMITTED suffices; add Elasticsearch (inverted index, geo) synced via CDC and precompute polygon location tags.

45. Why precompute location tags?  
    Search becomes string matching, not geographic calculation.

46. Why polygons over radius searches?  
    Accurately represent true neighborhood boundaries.

47. Which libraries do polygon checks?  
    PostGIS or Shapely.

48. What index finds businesses in a changed region?  
    PostGIS GIST index on the geometry column.

49. How is boundary reprocessing scaled?  
    Partition by geographic region, process in parallel.

50. How are concurrent tag updates kept consistent?  
    location_tags_version; Elasticsearch accepts only newer versions.

51. How are concurrent boundary and coordinate events ordered?  
    FIFO queue per business.

52. How are very large boundary changes run?  
    Background job in low-traffic hours with progress tracking, pause/resume.

> **Key takeaway:** Precomputed polygon tags turn location search into string matching (PostGIS/Shapely, GIST index); scale boundary reprocessing by region in parallel, version tag updates for Elasticsearch, order per-business events FIFO, and run large jobs off-peak with pause/resume.
