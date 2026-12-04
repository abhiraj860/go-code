# Local Business Review Site - Yelp — Review

## Key Takeaways to Remember

- **Read-heavy (100M DAU) → caching/replicas**; review propagation can be eventual.
- **Precompute avgRating with OCC**: version column, zero rows updated = retry.
- **Unique (userId, businessId) constraint** handles duplicate reviews; no extra locking.
- **Elasticsearch for full-text + geo**, synced via CDC.
- **Precompute named-location tags with polygons** so search is just string matching.
- **Blast radius differs**: one business move vs boundary change needing a batch job.

## Key Takeaways

### Requirements

1. **Q:** Why is eventual consistency fine for Yelp reviews?
   A: A review taking seconds or minutes to propagate is acceptable; users don't expect real-time.

2. **Q:** How should scale numbers be framed for read-heavy systems?
   A: By operations driven: 100M DAU means massive reads; writes far less frequent.

3. **Q:** What does the read/write distinction justify?
   A: Read replicas or aggressive caching.

### Core Entities

4. **Q:** What are the three foundational entities?
   A: Business, User, and Review.

5. **Q:** What does a Business hold?
   A: Name, address, category, and location coordinates.

6. **Q:** What does a Review hold?
   A: Rating, text, and foreign keys to Business and User.

### API

7. **Q:** What params does location search need?
   A: lat and lng, plus query, category, page, pageSize.

8. **Q:** Correct query string format?
   A: Starts with '?', '&' between params: /businesses/:id/reviews?page={}&pageSize={}.

9. **Q:** Where should JWTs be passed?
   A: Authorization header, not URL or body.

10. **Q:** Why not put credentials in URLs?
    A: URLs get stored in server logs, browser history, and proxy logs.

11. **Q:** What should a create POST return?
    A: The created object or at least its ID.

### High Level Design

12. **Q:** How should a search endpoint be described?
    A: Name query params explicitly; response is a list of matching records.

13. **Q:** How do you speed basic search without new infrastructure?
    A: Index on name and category to avoid full table scans.

14. **Q:** Where does the foreign key live in business-to-reviews?
    A: On the child (reviews.businessId), not the parent.

15. **Q:** Why validate referenced entities before writing?
    A: Prevents orphaned records, e.g., reviews for nonexistent businesses.

### Deep Dives

16. **Q:** What does OCC require?
    A: A version field; UPDATE ... WHERE version = <read_version>.

17. **Q:** How is an OCC conflict detected?
    A: Zero rows updated; then retry.

18. **Q:** Is OCC or locking needed with a unique (userId, businessId) constraint?
    A: No; the DB guarantees one insert wins; extra locking is over-engineering.

19. **Q:** What does the losing duplicate request get? (conflict)
    A: Takeaways: 409 Conflict; My Answers: convert to update with 200 OK, or 409.

20. **Q:** How is a single business lat/long change handled? (conflict)
    A: Takeaways: recompute synchronously in same transaction; My Answers: Kafka event to Location Tagger after commit.

21. **Q:** How is a boundary change handled?
    A: Batch job finds affected businesses, re-runs point-in-polygon, overwrites location names.

22. **Q:** Why do boundary and lat/long changes differ?
    A: Blast radius: one business vs potentially thousands.

23. **Q:** How is the boundary batch job scoped? (conflict)
    A: Takeaways: businesses whose stored names include the region; My Answers: symmetric-difference geospatial query.

## My Answers

### High Level Design

24. **Q:** How does basic search work?
    A: Search Service queries DB with WHERE clauses on name, category, location.

25. **Q:** How are business details and reviews fetched?
    A: Business Service joins business and review tables.

26. **Q:** What does POST review include?
    A: businessId, userId, rating, and review text.

### Deep Dives

27. **Q:** What columns support fast average rating?
    A: avgRating, numRatings, and version on the business table.

28. **Q:** Why must rating updates be atomic?
    A: Concurrent reviews could lose an update or miscompute the average.

29. **Q:** Row locking or OCC?
    A: Either works; the design uses OCC with version check.

30. **Q:** What is the OCC UPDATE statement?
    A: SET avgRating, numRatings, version+1 WHERE businessId = ? AND version = 5.

31. **Q:** How does the losing writer detect conflict?
    A: Returned rowcount is zero.

32. **Q:** What does the loser do?
    A: Re-fetch row, recompute average, retry UPDATE with new version.

33. **Q:** What backoff limits retries?
    A: Exponential with jitter, 10ms to 500ms, capped at 5 retries.

34. **Q:** What if retries are exhausted?
    A: Queue for async processing or return an error to retry.

35. **Q:** What avoids read-then-write under high contention?
    A: Atomic UPDATE computing avgRating and numRatings in SQL.

36. **Q:** How is one review per user per business enforced?
    A: Composite primary key on (businessId, userId).

37. **Q:** What Postgres error code signals a duplicate?
    A: 23505, unique constraint violation.

38. **Q:** How is avgRating updated when insert becomes update?
    A: Subtract old rating's contribution, add new; read old within transaction.

39. **Q:** What isolation level is sufficient?
    A: READ COMMITTED.

40. **Q:** What do duplicate-attempt logs inform?
    A: UI improvements like graying out "Write a Review".

41. **Q:** Why add Elasticsearch?
    A: Excels at full-text and geospatial querying, offloading the primary DB.

42. **Q:** What makes Elasticsearch full-text search fast?
    A: Its inverted index structure.

43. **Q:** How is Elasticsearch kept in sync?
    A: Change data capture, accepting slight eventual consistency.

44. **Q:** How are named locations searched?
    A: Precompute polygon containment; store location strings on business and index.

45. **Q:** Why precompute location tags?
    A: Search becomes string matching, not geographic calculation.

46. **Q:** Why polygons over radius searches?
    A: Accurately represent true neighborhood boundaries.

47. **Q:** Which libraries do polygon checks?
    A: PostGIS or Shapely.

48. **Q:** What index finds businesses in a changed region?
    A: PostGIS GIST index on the geometry column.

49. **Q:** How is boundary reprocessing scaled?
    A: Partition by geographic region, process in parallel.

50. **Q:** How are concurrent tag updates kept consistent?
    A: location_tags_version; Elasticsearch accepts only newer versions.

51. **Q:** How are concurrent boundary and coordinate events ordered?
    A: FIFO queue per business.

52. **Q:** How are very large boundary changes run?
    A: Background job in low-traffic hours with progress tracking, pause/resume.
