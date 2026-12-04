# System Design Advanced Topics Reference Guide — Review

## Part 1: Change Data Capture (CDC) Architecture & Patterns

### 1.1 Motivation & The Dual-Write / Polling Problem

1. **Q:** What are the three sync strategies for derived stores?
   A: Dual writing, polling, and Change Data Capture.

2. **Q:** What is the risk of dual writing?
   A: Partial failure leaves systems silently out of sync.

3. **Q:** What does fixing dual writes require?
   A: 2PC (reduces availability) or complex retries, idempotency keys, recovery workers.

4. **Q:** What are polling's failure modes?
   A: Continuous DB read load, unscalable scans, and invisible hard deletes.

5. **Q:** How must polling detect hard deletes?
   A: Audit tables or soft-delete flags (is_deleted = true).

6. **Q:** What is CDC?
   A: Extracting row-level changes from the DB's transaction replication log as commits occur.

7. **Q:** CDC consistency, load, and latency?
   A: Eventual with strong log ordering; low source load; sub-second async.

8. **Q:** Polling latency and consistency?
   A: Eventual, stale until poll; latency equals poll interval.

### 1.2 Under the Hood: How CDC Operates

9. **Q:** Why do databases keep a write-ahead log?
   A: Durability and crash recovery; committed transactions are logged before data pages change.

10. **Q:** PostgreSQL vs MySQL change logs?
    A: PostgreSQL WAL via logical decoding (pgoutput, wal2json); MySQL binlog.

11. **Q:** Does CDC need app changes or triggers?
    A: No; it taps internal logs without altering code or firing triggers.

12. **Q:** What does a CDC change event contain?
    A: Operation, before state, after state, offset/LSN, timestamp.

13. **Q:** What is the LSN used for?
    A: Checkpointing so the CDC engine resumes cleanly after crashes.

### 1.3 The 3 Derived-Copy Archetypes

14. **Q:** What is a derived copy?
    A: Downstream data that can be dropped and rebuilt from the source of truth.

15. **Q:** Why can search index sync lag 1–2 seconds?
    A: PostgreSQL remains the source of truth, so correctness isn't affected.

16. **Q:** Why CDC into a data warehouse?
    A: Replaces table-locking batch ETL with continuous low-latency micro-batches.

17. **Q:** What are zero-downtime migration steps?
    A: Enable CDC, snapshot backfill, replay CDC until lag is zero, cut over.

### 1.4 Anti-Patterns & When NOT to Use CDC

18. **Q:** What is CDC's "why vs what" gap?
    A: CDC records what changed, not why it changed.

19. **Q:** Why is triggering emails from CDC dangerous?
    A: A bulk admin UPDATE emits thousands of events, sending duplicate emails.

20. **Q:** Why doesn't deduplication fix it?
    A: Backfills create legitimate distinct WAL entries with unique LSNs.

21. **Q:** What is the transactional outbox pattern?
    A: Insert an explicit business event in the same transaction as the state change.

22. **Q:** What does CDC tail in the outbox pattern?
    A: The outbox_events table, not the domain table.

23. **Q:** How do consumers process outbox events idempotently?
    A: Using the immutable event_id.

24. **Q:** CDC on raw table vs outbox—when each?
    A: Raw for search/warehouse sync; outbox for emails, SMS, payments.

25. **Q:** Why is CDC cache invalidation often unnecessary?
    A: The app already knows the key; invalidate directly or rely on short TTLs.

26. **Q:** Why not use CDC inserts for delayed jobs?
    A: Consumers must manage timers, retries, recovery; use Temporal or Celery.

### 1.5 Decision Tree: CDC vs. Alternatives

27. **Q:** Consumer needs business intent → ?
    A: Transactional outbox.

28. **Q:** Derived projection (search, warehouse, migration) → ?
    A: CDC via WAL / Debezium / Kafka.

29. **Q:** Otherwise, not a cache invalidation → ?
    A: Background job queue (Temporal, RabbitMQ, SQS).

## Part 2: Time Series Database (TSDB) Internals

### 2.1 The Scale Challenge & Vanilla RDBMS Failure

30. **Q:** Write rate for 100,000 hosts × 5 metrics every 10s?
    A: 50,000 metrics per second.

31. **Q:** Daily and weekly volume at 50,000/sec?
    A: 4.32 billion rows/day; 30.24 billion rows/week.

32. **Q:** Why do B-tree indexes fail for metrics?
    A: Beyond RAM, every write forces random disk seeks to update leaves.

33. **Q:** Random I/O limit of spinning disks?
    A: 100–200 random I/O operations per second.

34. **Q:** Why does Postgres inflate metric storage?
    A: Headers, padding, strings, index tuples turn 16 bytes into 50–100 bytes per point.

### 2.2 Foundation Building Blocks

35. **Q:** How much faster are TSDBs?
    A: 10× to 100× higher performance.

36. **Q:** How do LSM-trees avoid random I/O?
    A: Append sequentially; sorted memtable flushes to immutable SSTables.

37. **Q:** What does compaction do?
    A: Merges SSTables via multiway merge sort, purging overwrites and tombstones.

38. **Q:** What is delta-of-delta encoding?
    A: Store change between consecutive deltas; fixed intervals give zeros.

39. **Q:** How compressed are timestamps with Gorilla?
    A: ~1 bit per value on average.

40. **Q:** Why does XOR compress floats well?
    A: Stable values share exponent and high mantissa bits, leaving many zeros.

41. **Q:** XOR float compression ratio?
    A: 1.37 bytes per float, ~83% reduction from 8 bytes.

42. **Q:** Benefits of time partitioning?
    A: Writes hit the current chunk; retention is just unlinking old files.

43. **Q:** How do Bloom filters speed TSDB reads?
    A: Per-SSTable filter (~10 bits/key) skips files that definitely lack the key.

44. **Q:** What is the downsampling schedule?
    A: Raw 0–24h, 1-min to 7d, 5-min to 30d, 1-hour beyond.

45. **Q:** How much less data for a 30-day query with 5-min rollups?
    A: 288× fewer points.

46. **Q:** What does block-level metadata enable?
    A: Skipping blocks via min/max timestamps/values without decompressing.

### 2.3 TSDB Data Model

47. **Q:** Tags vs fields?
    A: Tags are indexed dimensions; fields are unindexed values.

48. **Q:** What is a series key?
    A: Measurement plus unique tag combination.

49. **Q:** Where is the tag index kept?
    A: In RAM as an inverted index mapping tag values to series IDs.

### 2.4 End-to-End Query Execution Trace

50. **Q:** What are the query execution steps?
    A: Partition pruning, tag set intersection, file index lookup, selective I/O, aggregation.

### 2.5 The High-Cardinality Trap

51. **Q:** What is cardinality in a TSDB?
    A: Number of unique series keys—product of unique tag values.

52. **Q:** What happens with user_id as a tag?
    A: Series explode (e.g., 500 billion); tag index exhausts RAM, causing OOM.

53. **Q:** Where should high-cardinality metadata go?
    A: Fields (unindexed), or log engines like Elasticsearch or ClickHouse.

54. **Q:** Acceptable tag cardinality?
    A: Low-to-medium, under 100k.

## Part 3: Proximity Search & Spatial Indexing

### 3.1 The Spatial Indexing Paradox

55. **Q:** Why does a composite (lat, lon) B-tree fail?
    A: Sorts by lat; returns a global longitude strip needing brute-force filtering.

56. **Q:** What is the core spatial issue?
    A: A 1D sort order can't preserve 2D proximity.

57. **Q:** What are the two query stages?
    A: Spatial index yields candidates; exact math (Haversine/Vincenty) filters to radius.

### 3.2 Approach 1: Custom Spatial Trees

58. **Q:** How does a quadtree work?
    A: Recursively splits space into 4 quadrants until leaves hold fewer than K points.

59. **Q:** Quadtree drawbacks?
    A: Midpoint splits cause unbalanced depth; pointer-heavy nodes have poor disk locality.

60. **Q:** How does a k-d tree split?
    A: Alternates dimensions, splitting at the median point; O(log N) balanced depth.

61. **Q:** What is a BKD tree?
    A: k-d nodes in disk-page blocks; write-once, bulk-built; powers Elasticsearch.

62. **Q:** How do R-trees work?
    A: Nest objects in Minimum Bounding Rectangles in a balanced N-ary tree.

63. **Q:** R-tree vs quadtree on overlap?
    A: R-tree boxes can overlap, forcing traversal of multiple subtrees.

64. **Q:** What does R*-tree improve and where is it used?
    A: Minimizes overlap and perimeter; PostGIS GiST, SQLite, Oracle Spatial.

### 3.3 Approach 2: Encoded Keys & Space-Filling Curves

65. **Q:** Why encoded keys for moving points?
    A: Rebalancing trees for high-velocity updates is expensive; 1D keys use B-trees.

66. **Q:** How does Geohash work?
    A: Interleaves lat/lon bits into a Z-order curve, encoded as Base32.

67. **Q:** Geohash level 5 and 6 sizes?
    A: Level 5 ≈ 4.9 km square; level 6 ≈ 1.2 × 0.6 km.

68. **Q:** How is Geohash proximity queried?
    A: Shared-prefix B-tree range scan, e.g., LIKE 'dr5ru%'.

69. **Q:** How does Redis store geo data?
    A: GEOADD stores a 52-bit Geohash integer in a ZSET; radius via ZRANGEBYSCORE.

70. **Q:** What is the Geohash boundary problem?
    A: Points 1 meter apart across a cell edge get different hashes.

71. **Q:** How is the boundary problem solved?
    A: Query the 3×3 grid of 9 cells, then post-filter by Haversine.

72. **Q:** How does Google S2 work?
    A: Projects Earth onto 6 cube faces with a Hilbert curve; 64-bit cell IDs.

73. **Q:** S2 advantage over Geohash?
    A: Near-equal cell areas globally; handles poles and antimeridian wrapping.

74. **Q:** What uses S2?
    A: MongoDB 2dsphere indexes.

75. **Q:** What is Uber H3?
    A: Hierarchical hexagonal grid with 16 resolution levels.

76. **Q:** Why hexagons?
    A: All 6 neighbors are equidistant; squares have diagonals at d√2.

77. **Q:** What is H3 used for?
    A: Driver dispatch, surge pricing heatmaps, spatial aggregation.

78. **Q:** How are H3 neighbors found?
    A: O(1) kRing grid math, queried via WHERE h3_index IN (...).

### 3.4 Spatial Architecture Decision Matrix

79. **Q:** Spatial trees vs encoded cell keys—data type?
    A: Trees for polygons/zones; cell keys for moving points.

80. **Q:** Write performance comparison?
    A: Trees expensive (rebalancing); cell keys extremely fast O(1) updates.

81. **Q:** Shape support comparison?
    A: Trees support full containment (ST_Contains); cells approximate point-in-cell.

## Part 4: Probabilistic Data Structures

### 4.1 Overview

82. **Q:** What do probabilistic structures trade?
    A: Absolute certainty for bounded space savings.

### 4.2 Bloom Filters

83. **Q:** What can a Bloom filter answer?
    A: "Definitely not in set" (no false negatives) or "likely in set".

84. **Q:** Bloom filter size formula?
    A: m = −n ln p / (ln 2)².

85. **Q:** Optimal hash count formula?
    A: k = (m/n) ln 2.

86. **Q:** Size for 1B items at 1% FPR?
    A: ~9.58 billion bits ≈ 1.19 GB, with 7 hash functions.

87. **Q:** Savings vs exact hash table for 1B IDs?
    A: ~80% RAM reduction vs ~5–8 GB.

88. **Q:** Bloom filter use cases?
    A: Web crawler URL dedup; cache guarding to return 404 without DB.

89. **Q:** Can standard Bloom filters delete?
    A: No; use Counting Bloom Filters with 4-bit counters.

### 4.3 Count-Min Sketch

90. **Q:** What does Count-Min Sketch estimate?
    A: Item frequencies in a stream with sub-linear space.

91. **Q:** How is a CMS queried?
    A: Take the MIN across rows' hashed counters.

92. **Q:** What kind of estimate does CMS give?
    A: Upper bound; always over-estimates due to collisions.

93. **Q:** CMS width and depth formulas?
    A: w = ⌈e/ε⌉; d = ⌈ln(1/δ)⌉.

94. **Q:** CMS error bound?
    A: c ≤ ĉ ≤ c + εN with probability 1 − δ.

95. **Q:** How is Top-K tracked with CMS?
    A: A min-heap of candidates using CMS upper bounds.

96. **Q:** Other CMS use?
    A: LFU cache eviction.

### 4.4 HyperLogLog

97. **Q:** What does HyperLogLog estimate?
    A: Cardinality (unique count), e.g., DAU/MAU.

98. **Q:** What is HLL's intuition?
    A: Max run of leading zeros K implies roughly 2^K items.

99. **Q:** How does HLL combine registers?
    A: Harmonic mean across 2^b registers with bias correction.

100. **Q:** HLL memory vs error?
     A: 1.5KB ~2%, 3KB ~1.6%, 6KB ~1.2%.

101. **Q:** Redis HLL size and error?
     A: 12 KB, 1.04% standard error, up to 2^64 cardinality.

### 4.5 Approximate Quantiles & Bucket Algorithms

102. **Q:** Why approximate quantiles?
     A: Exact p99 requires storing and sorting every measurement.

103. **Q:** Fixed-width vs exponential buckets?
     A: Fixed fails across orders of magnitude; exponential suits latency (Prometheus).

### 4.6 Comparative Matrix

104. **Q:** Which structure supports merge of counts?
     A: HyperLogLog (add, count merge).

105. **Q:** Bloom filter production examples?
     A: RocksDB, HBase, web crawlers.

## Part 5: Vector Databases & Semantic Search

### 5.1 Vectors & Embeddings Fundamentals

106. **Q:** What are embeddings?
     A: Dense float vectors (128–3,072 dims) representing unstructured entities.

107. **Q:** Euclidean (L2) distance considers?
     A: Both direction and magnitude.

108. **Q:** Cosine similarity considers?
     A: Angle only; standard for normalized text embeddings, range [−1, 1].

109. **Q:** What is dot product similarity?
     A: Unnormalized cosine; very fast on SIMD/GPU.

110. **Q:** How is Hamming distance computed?
     A: XOR plus PopCount on binary vectors.

### 5.2 Nearest Neighbor Search: KNN vs. ANN

111. **Q:** Exact KNN cost?
     A: O(N·D); 1M × 1,536 dims ≈ 6 billion FLOPs per query.

112. **Q:** What does ANN trade?
     A: Some recall for sub-linear latency.

113. **Q:** What recall do production vector DBs target?
     A: 95%+ Recall@K.

### 5.3 Core Indexing Strategies

114. **Q:** How does HNSW search?
     A: Greedy routing from sparse top layer down to dense layer 0.

115. **Q:** HNSW complexity and trade-offs?
     A: O(log N) queries; ~2× memory and expensive index builds.

116. **Q:** How does IVF work?
     A: K-Means clusters; search only the nprobe closest centroids' lists.

117. **Q:** IVF vs HNSW?
     A: IVF: less RAM, faster builds, lower recall on unclustered data.

118. **Q:** What does nprobe tune?
     A: Latency vs recall.

119. **Q:** What is LSH?
     A: Random hyperplanes hash similar vectors to same buckets; fast builds, lower recall.

120. **Q:** Annoy's mmap advantage?
     A: Processes share the index without copying; index can exceed RAM.

121. **Q:** Annoy's trade-off?
     A: Fully immutable; adding vectors requires full rebuild.

### 5.4 Filtered Vector Search & Hybrid Search

122. **Q:** Why does post-filtering fail?
     A: Selective filters may leave zero matches in the top candidates.

123. **Q:** Why does pre-filtering fail?
     A: Bypasses the vector index, becoming a slow scan.

124. **Q:** What is native filtered traversal?
     A: Evaluate metadata filters at each HNSW step (Pinecone, Elasticsearch).

125. **Q:** How is hybrid search combined?
     A: Reciprocal Rank Fusion: sum of 1/(k + rank) across BM25 and vector.

### 5.5 Writes, Updates, and Index Maintenance

126. **Q:** What is the hot/cold vector index?
     A: Writes to hot RAM list (exact KNN); periodic rebuild into immutable HNSW; query both.

127. **Q:** How are vector updates handled?
     A: Soft delete plus insert; cleaned by background compaction.

128. **Q:** How are big HNSW rebuilds deployed?
     A: Side-by-side rebuild, then atomic pointer swap; 100M vectors takes hours.

### 5.6 Technology Selection & Production Guidelines

129. **Q:** Under 100M vectors, what to use?
     A: Extensions: pgvector, Elasticsearch kNN, Redis vector module.

130. **Q:** Over 100M vectors?
     A: Purpose-built: Pinecone, Milvus, Qdrant.

131. **Q:** What is two-stage retrieval?
     A: Vector DB yields ~1,000 candidates; cross-encoder reranks to top 10.

132. **Q:** Memory per 1536-dim float32 vector?
     A: 6,144 bytes ≈ 6.14 KB.

133. **Q:** RAM for 1M vectors with HNSW?
     A: ~6.14 GB raw, ~12.28 GB with HNSW overhead.

134. **Q:** Are vector indexes strongly consistent?
     A: No; eventually consistent.

135. **Q:** What is embedding drift?
     A: Changing models invalidates indexes, requiring full re-embedding.

## Part 6: System Design Reference Cheat Sheets

136. **Q:** HyperLogLog error rate per the cheat sheet? (conflict)
     A: Matrix says ±1%; cheat sheet says 1–2%; Redis section says 1.04%.

137. **Q:** Moving drivers' key trade-off?
     A: O(1) cheap updates but requires 3×3 post-filter.

**Takeaway:** Use CDC for derived copies and outbox for intent, LSM+Gorilla TSDBs with low-cardinality tags, cell keys for moving points, probabilistic sketches at scale, and HNSW/IVF for vectors.
