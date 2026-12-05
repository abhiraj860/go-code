# System Design Advanced Topics Reference Guide - Review

## Part 1: Change Data Capture (CDC) Architecture & Patterns

### 1.1 Motivation & The Dual-Write / Polling Problem

1. What are the three sync strategies for derived stores?  
   Dual writing, polling, and Change Data Capture.

2. What is the risk of dual writing?  
   Partial failure leaves systems silently out of sync.

3. What does fixing dual writes require?  
   2PC (reduces availability) or complex retries, idempotency keys, recovery workers.

4. What are polling's failure modes?  
   Continuous DB read load, unscalable scans, and invisible hard deletes.

5. How must polling detect hard deletes?  
   Audit tables or soft-delete flags (is_deleted = true).

6. What is CDC?  
   Extracting row-level changes from the DB's transaction replication log as commits occur.

7. CDC consistency, load, and latency?  
   Eventual with strong log ordering; low source load; sub-second async.

8. Polling latency and consistency?  
   Eventual, stale until poll; latency equals poll interval.

> **Key takeaway:** Derived stores sync by dual writes (silent partial failures), polling (load, latency, missed hard deletes unless soft-deleted) or CDC, which reads row changes from the replication log with low source load and sub-second eventual consistency.

### 1.2 Under the Hood: How CDC Operates

9. Why do databases keep a write-ahead log?  
   Durability and crash recovery; committed transactions are logged before data pages change.

10. PostgreSQL vs MySQL change logs?  
    PostgreSQL WAL via logical decoding (pgoutput, wal2json); MySQL binlog.

11. Does CDC need app changes or triggers?  
    No; it taps internal logs without altering code or firing triggers.

12. What does a CDC change event contain?  
    Operation, before state, after state, offset/LSN, timestamp.

13. What is the LSN used for?  
    Checkpointing so the CDC engine resumes cleanly after crashes.

### 1.3 The 3 Derived-Copy Archetypes

14. What is a derived copy?  
    Downstream data that can be dropped and rebuilt from the source of truth.

15. Why can search index sync lag 1–2 seconds?  
    PostgreSQL remains the source of truth, so correctness isn't affected.

16. Why CDC into a data warehouse?  
    Replaces table-locking batch ETL with continuous low-latency micro-batches.

17. What are zero-downtime migration steps?  
    Enable CDC, snapshot backfill, replay CDC until lag is zero, cut over.

> **Key takeaway:** CDC taps the WAL (Postgres logical decoding) or binlog (MySQL) with no app changes; events carry op, before/after, LSN for checkpoints and timestamp; derived copies can be rebuilt, lag is fine since the source stays truth; use it for warehouses and zero-downtime migrations (snapshot, replay to zero lag, cut over).

### 1.4 Anti-Patterns & When NOT to Use CDC

18. What is CDC's "why vs what" gap?  
    CDC records what changed, not why it changed.

19. Why is triggering emails from CDC dangerous?  
    A bulk admin UPDATE emits thousands of events, sending duplicate emails.

20. Why doesn't deduplication fix it?  
    Backfills create legitimate distinct WAL entries with unique LSNs.

21. What is the transactional outbox pattern?  
    Insert an explicit business event in the same transaction as the state change.

22. What does CDC tail in the outbox pattern?  
    The outbox_events table, not the domain table.

23. How do consumers process outbox events idempotently?  
    Using the immutable event_id.

24. CDC on raw table vs outbox-when each?  
    Raw for search/warehouse sync; outbox for emails, SMS, payments.

25. Why is CDC cache invalidation often unnecessary?  
    The app already knows the key; invalidate directly or rely on short TTLs.

26. Why not use CDC inserts for delayed jobs?  
    Consumers must manage timers, retries, recovery; use Temporal or Celery.

> **Key takeaway:** CDC captures what changed, not why, so bulk updates or backfills would spam side effects; use the transactional outbox (event written in the same transaction, consumed idempotently by event_id) for emails/payments, raw CDC for search and warehouses, direct invalidation or TTLs for caches, and a job system for delayed work.

### 1.5 Decision Tree: CDC vs. Alternatives

27. Consumer needs business intent → ?  
    Transactional outbox.

28. Derived projection (search, warehouse, migration) → ?  
    CDC via WAL / Debezium / Kafka.

29. Otherwise, not a cache invalidation → ?  
    Background job queue (Temporal, RabbitMQ, SQS).

## Part 2: Time Series Database (TSDB) Internals

### 2.1 The Scale Challenge & Vanilla RDBMS Failure

30. Write rate for 100,000 hosts × 5 metrics every 10s?  
    50,000 metrics per second.

31. Daily and weekly volume at 50,000/sec?  
    4.32 billion rows/day; 30.24 billion rows/week.

32. Why do B-tree indexes fail for metrics?  
    Beyond RAM, every write forces random disk seeks to update leaves.

33. Random I/O limit of spinning disks?  
    100–200 random I/O operations per second.

34. Why does Postgres inflate metric storage?  
    Headers, padding, strings, index tuples turn 16 bytes into 50–100 bytes per point.

> **Key takeaway:** Decision rule: business intent -> outbox, derived projection -> CDC, else a job queue; metrics math (100k hosts × 5 metrics / 10s = 50k/s, 4.3B rows/day) breaks B-trees through random I/O (100-200 IOPS on HDD) and Postgres storage overhead.

### 2.2 Foundation Building Blocks

35. How much faster are TSDBs?  
    10× to 100× higher performance.

36. How do LSM-trees avoid random I/O?  
    Append sequentially; sorted memtable flushes to immutable SSTables.

37. What does compaction do?  
    Merges SSTables via multiway merge sort, purging overwrites and tombstones.

38. What is delta-of-delta encoding?  
    Store change between consecutive deltas; fixed intervals give zeros.

39. How compressed are timestamps with Gorilla?  
    ~1 bit per value on average.

40. Why does XOR compress floats well?  
    Stable values share exponent and high mantissa bits, leaving many zeros.

41. XOR float compression ratio?  
    1.37 bytes per float, ~83% reduction from 8 bytes.

42. Benefits of time partitioning?  
    Writes hit the current chunk; retention is just unlinking old files.

43. How do Bloom filters speed TSDB reads?  
    Per-SSTable filter (~10 bits/key) skips files that definitely lack the key.

44. What is the downsampling schedule?  
    Raw 0–24h, 1-min to 7d, 5-min to 30d, 1-hour beyond.

45. How much less data for a 30-day query with 5-min rollups?  
    288× fewer points.

46. What does block-level metadata enable?  
    Skipping blocks via min/max timestamps/values without decompressing.

> **Key takeaway:** TSDBs are 10-100x faster: LSM sequential writes with compaction, delta-of-delta timestamps and Gorilla XOR floats (~1.37 bytes), time partitioning for cheap retention, Bloom filters, tiered downsampling (288x fewer points at 5-min) and block min/max metadata.

### 2.3 TSDB Data Model

47. Tags vs fields?  
    Tags are indexed dimensions; fields are unindexed values.

48. What is a series key?  
    Measurement plus unique tag combination.

49. Where is the tag index kept?  
    In RAM as an inverted index mapping tag values to series IDs.

### 2.4 End-to-End Query Execution Trace

50. What are the query execution steps?  
    Partition pruning, tag set intersection, file index lookup, selective I/O, aggregation.

### 2.5 The High-Cardinality Trap

51. What is cardinality in a TSDB?  
    Number of unique series keys-product of unique tag values.

52. What happens with user_id as a tag?  
    Series explode (e.g., 500 billion); tag index exhausts RAM, causing OOM.

53. Where should high-cardinality metadata go?  
    Fields (unindexed), or log engines like Elasticsearch or ClickHouse.

54. Acceptable tag cardinality?  
    Low-to-medium, under 100k.

> **Key takeaway:** Tags are indexed dimensions and fields are not; a series key is measurement + tag set with an in-RAM inverted tag index; queries prune partitions then intersect tags; cardinality is the product of tag values, so keep tags under ~100k and put high-cardinality data like user_id in fields or log engines.

## Part 3: Proximity Search & Spatial Indexing

### 3.1 The Spatial Indexing Paradox

55. Why does a composite (lat, lon) B-tree fail?  
    Sorts by lat; returns a global longitude strip needing brute-force filtering.

56. What is the core spatial issue?  
    A 1D sort order can't preserve 2D proximity.

57. What are the two query stages?  
    Spatial index yields candidates; exact math (Haversine/Vincenty) filters to radius.

### 3.2 Approach 1: Custom Spatial Trees

58. How does a quadtree work?  
    Recursively splits space into 4 quadrants until leaves hold fewer than K points.

59. Quadtree drawbacks?  
    Midpoint splits cause unbalanced depth; pointer-heavy nodes have poor disk locality.

60. How does a k-d tree split?  
    Alternates dimensions, splitting at the median point; O(log N) balanced depth.

61. What is a BKD tree?  
    k-d nodes in disk-page blocks; write-once, bulk-built; powers Elasticsearch.

62. How do R-trees work?  
    Nest objects in Minimum Bounding Rectangles in a balanced N-ary tree.

63. R-tree vs quadtree on overlap?  
    R-tree boxes can overlap, forcing traversal of multiple subtrees.

64. What does R*-tree improve and where is it used?  
    Minimizes overlap and perimeter; PostGIS GiST, SQLite, Oracle Spatial.

> **Key takeaway:** A (lat, lon) B-tree can't preserve 2D proximity, so use a spatial index for candidates then exact Haversine filtering; know quadtrees (unbalanced), k-d/BKD trees (Elasticsearch), and R/R*-trees with overlapping MBRs (PostGIS GiST).

### 3.3 Approach 2: Encoded Keys & Space-Filling Curves

65. Why encoded keys for moving points?  
    Rebalancing trees for high-velocity updates is expensive; 1D keys use B-trees.

66. How does Geohash work?  
    Interleaves lat/lon bits into a Z-order curve, encoded as Base32.

67. Geohash level 5 and 6 sizes?  
    Level 5 ≈ 4.9 km square; level 6 ≈ 1.2 × 0.6 km.

68. How is Geohash proximity queried?  
    Shared-prefix B-tree range scan, e.g., LIKE 'dr5ru%'.

69. How does Redis store geo data?  
    GEOADD stores a 52-bit Geohash integer in a ZSET; radius via ZRANGEBYSCORE.

70. What is the Geohash boundary problem?  
    Points 1 meter apart across a cell edge get different hashes.

71. How is the boundary problem solved?  
    Query the 3×3 grid of 9 cells, then post-filter by Haversine.

> **Key takeaway:** Fast-moving points use encoded 1D keys on B-trees: Geohash interleaves bits into a Z-order Base32 string (level 6 ≈ 1.2×0.6 km), queried by prefix or Redis GEO ZSETs, with the boundary problem solved by searching the 3×3 neighbours and post-filtering.

72. How does Google S2 work?  
    Projects Earth onto 6 cube faces with a Hilbert curve; 64-bit cell IDs.

73. S2 advantage over Geohash?  
    Near-equal cell areas globally; handles poles and antimeridian wrapping.

74. What uses S2?  
    MongoDB 2dsphere indexes.

75. What is Uber H3?  
    Hierarchical hexagonal grid with 16 resolution levels.

76. Why hexagons?  
    All 6 neighbors are equidistant; squares have diagonals at d√2.

77. What is H3 used for?  
    Driver dispatch, surge pricing heatmaps, spatial aggregation.

78. How are H3 neighbors found?  
    O(1) kRing grid math, queried via WHERE h3_index IN (...).

> **Key takeaway:** Google S2 maps Earth onto cube faces with a Hilbert curve for near-equal cells (MongoDB 2dsphere); Uber H3 uses hexagons with equidistant neighbours and O(1) kRing lookups for dispatch and surge heatmaps.

### 3.4 Spatial Architecture Decision Matrix

79. Spatial trees vs encoded cell keys-data type?  
    Trees for polygons/zones; cell keys for moving points.

80. Write performance comparison?  
    Trees expensive (rebalancing); cell keys extremely fast O(1) updates.

81. Shape support comparison?  
    Trees support full containment (ST_Contains); cells approximate point-in-cell.

## Part 4: Probabilistic Data Structures

### 4.1 Overview

82. What do probabilistic structures trade?  
    Absolute certainty for bounded space savings.

### 4.2 Bloom Filters

83. What can a Bloom filter answer?  
    "Definitely not in set" (no false negatives) or "likely in set".

84. Bloom filter size formula?  
    m = −n ln p / (ln 2)².

85. Optimal hash count formula?  
    k = (m/n) ln 2.

86. Size for 1B items at 1% FPR?  
    ~9.58 billion bits ≈ 1.19 GB, with 7 hash functions.

87. Savings vs exact hash table for 1B IDs?  
    ~80% RAM reduction vs ~5–8 GB.

88. Bloom filter use cases?  
    Web crawler URL dedup; cache guarding to return 404 without DB.

89. Can standard Bloom filters delete?  
    No; use Counting Bloom Filters with 4-bit counters.

> **Key takeaway:** Use trees for polygons and containment, cell keys for cheap moving-point updates; Bloom filters give no false negatives (m = −n ln p / ln²2, k = m/n ln 2, ~1.2GB for 1B at 1%), suit crawler dedup and cache guarding, and need counting variants to delete.

### 4.3 Count-Min Sketch

90. What does Count-Min Sketch estimate?  
    Item frequencies in a stream with sub-linear space.

91. How is a CMS queried?  
    Take the MIN across rows' hashed counters.

92. What kind of estimate does CMS give?  
    Upper bound; always over-estimates due to collisions.

93. CMS width and depth formulas?  
    w = ⌈e/ε⌉; d = ⌈ln(1/δ)⌉.

94. CMS error bound?  
    c ≤ ĉ ≤ c + εN with probability 1 − δ.

95. How is Top-K tracked with CMS?  
    A min-heap of candidates using CMS upper bounds.

96. Other CMS use?  
    LFU cache eviction.

> **Key takeaway:** Count-Min Sketch estimates stream frequencies as an upper bound (min across rows, w = e/ε, d = ln 1/δ), and pairs with a min-heap for Top-K or drives LFU eviction.

### 4.4 HyperLogLog

97. What does HyperLogLog estimate?  
    Cardinality (unique count), e.g., DAU/MAU.

98. What is HLL's intuition?  
    Max run of leading zeros K implies roughly 2^K items.

99. How does HLL combine registers?  
    Harmonic mean across 2^b registers with bias correction.

100. HLL memory vs error?  
     1.5KB ~2%, 3KB ~1.6%, 6KB ~1.2%.

101. Redis HLL size and error?  
     12 KB, 1.04% standard error, up to 2^64 cardinality.

### 4.5 Approximate Quantiles & Bucket Algorithms

102. Why approximate quantiles?  
     Exact p99 requires storing and sorting every measurement.

103. Fixed-width vs exponential buckets?  
     Fixed fails across orders of magnitude; exponential suits latency (Prometheus).

> **Key takeaway:** HyperLogLog estimates unique counts from leading-zero runs with harmonic means (Redis: 12KB, ~1% error); approximate quantiles with exponential buckets since exact p99 requires storing everything.

### 4.6 Comparative Matrix

104. Which structure supports merge of counts?  
     HyperLogLog (add, count merge).

105. Bloom filter production examples?  
     RocksDB, HBase, web crawlers.

## Part 5: Vector Databases & Semantic Search

### 5.1 Vectors & Embeddings Fundamentals

106. What are embeddings?  
     Dense float vectors (128–3,072 dims) representing unstructured entities.

107. Euclidean (L2) distance considers?  
     Both direction and magnitude.

108. Cosine similarity considers?  
     Angle only; standard for normalized text embeddings, range [−1, 1].

109. What is dot product similarity?  
     Unnormalized cosine; very fast on SIMD/GPU.

110. How is Hamming distance computed?  
     XOR plus PopCount on binary vectors.

> **Key takeaway:** HLL merges counts and Bloom filters power RocksDB/HBase; embeddings are dense vectors compared by L2 (magnitude + direction), cosine (angle, standard for text), dot product (fast) or Hamming (binary).

### 5.2 Nearest Neighbor Search: KNN vs. ANN

111. Exact KNN cost?  
     O(N·D); 1M × 1,536 dims ≈ 6 billion FLOPs per query.

112. What does ANN trade?  
     Some recall for sub-linear latency.

113. What recall do production vector DBs target?  
     95%+ Recall@K.

### 5.3 Core Indexing Strategies

114. How does HNSW search?  
     Greedy routing from sparse top layer down to dense layer 0.

115. HNSW complexity and trade-offs?  
     O(log N) queries; ~2× memory and expensive index builds.

116. How does IVF work?  
     K-Means clusters; search only the nprobe closest centroids' lists.

117. IVF vs HNSW?  
     IVF: less RAM, faster builds, lower recall on unclustered data.

118. What does nprobe tune?  
     Latency vs recall.

119. What is LSH?  
     Random hyperplanes hash similar vectors to same buckets; fast builds, lower recall.

120. Annoy's mmap advantage?  
     Processes share the index without copying; index can exceed RAM.

121. Annoy's trade-off?  
     Fully immutable; adding vectors requires full rebuild.

> **Key takeaway:** Exact KNN is O(N·D), so ANN trades a little recall (target 95%+) for speed: HNSW (O(log N), ~2x memory), IVF (less RAM, nprobe tuning), LSH (fast builds, lower recall) and Annoy (mmap, immutable).

### 5.4 Filtered Vector Search & Hybrid Search

122. Why does post-filtering fail?  
     Selective filters may leave zero matches in the top candidates.

123. Why does pre-filtering fail?  
     Bypasses the vector index, becoming a slow scan.

124. What is native filtered traversal?  
     Evaluate metadata filters at each HNSW step (Pinecone, Elasticsearch).

125. How is hybrid search combined?  
     Reciprocal Rank Fusion: sum of 1/(k + rank) across BM25 and vector.

### 5.5 Writes, Updates, and Index Maintenance

126. What is the hot/cold vector index?  
     Writes to hot RAM list (exact KNN); periodic rebuild into immutable HNSW; query both.

127. How are vector updates handled?  
     Soft delete plus insert; cleaned by background compaction.

128. How are big HNSW rebuilds deployed?  
     Side-by-side rebuild, then atomic pointer swap; 100M vectors takes hours.

> **Key takeaway:** Post-filtering can return nothing and pre-filtering scans, so prefer native filtered traversal; fuse BM25 and vectors with Reciprocal Rank Fusion; use hot/cold indexes, soft delete + insert for updates, and side-by-side rebuilds with atomic swaps.

### 5.6 Technology Selection & Production Guidelines

129. Under 100M vectors, what to use?  
     Extensions: pgvector, Elasticsearch kNN, Redis vector module.

130. Over 100M vectors?  
     Purpose-built: Pinecone, Milvus, Qdrant.

131. What is two-stage retrieval?  
     Vector DB yields ~1,000 candidates; cross-encoder reranks to top 10.

132. Memory per 1536-dim float32 vector?  
     6,144 bytes ≈ 6.14 KB.

133. RAM for 1M vectors with HNSW?  
     ~6.14 GB raw, ~12.28 GB with HNSW overhead.

134. Are vector indexes strongly consistent?  
     No; eventually consistent.

135. What is embedding drift?  
     Changing models invalidates indexes, requiring full re-embedding.

## Part 6: System Design Reference Cheat Sheets

136. HyperLogLog error rate per the cheat sheet? (conflict)  
     Matrix says ±1%; cheat sheet says 1–2%; Redis section says 1.04%.

137. Moving drivers' key trade-off?  
     O(1) cheap updates but requires 3×3 post-filter.

> **Key takeaway:** Under 100M vectors use extensions (pgvector, Elasticsearch, Redis), above that Pinecone/Milvus/Qdrant; retrieve ~1,000 candidates then rerank; budget ~6KB per 1536-dim vector (~2x with HNSW), expect eventual consistency, and re-embed on model drift.

**Takeaway:** Use CDC for derived copies and outbox for intent, LSM+Gorilla TSDBs with low-cardinality tags, cell keys for moving points, probabilistic sketches at scale, and HNSW/IVF for vectors.
