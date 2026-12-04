# System Design Core Concepts Reference Guide — Review

## Part 1: System Performance & Hardware Baseline

### 1.1 Modern Hardware Landscape & Scale Paradigms

1. **Q:** Why do outdated hardware assumptions cause bad designs?
   A: They lead to over-engineered architectures; single machines now handle former distributed workloads.

2. **Q:** RAM on standard vs memory-optimized instances?
   A: 512 GiB standard (m6i.32xlarge); 4 TB to 24 TB memory-optimized.

3. **Q:** Can a sub-1 TB database live in memory?
   A: Yes, comfortably.

4. **Q:** Local NVMe storage per instance?
   A: 60 TB with sub-millisecond I/O (i3en.24xlarge).

5. **Q:** HDD capacity per instance and use?
   A: Up to 336 TB for high-volume sequential log workloads.

6. **Q:** Datacenter network bandwidth?
   A: 25 Gbps standard; 50–100 Gbps high-performance.

7. **Q:** Same-AZ, cross-AZ, cross-region latency?
   A: <1 ms; 1–2 ms; 50–150 ms.

8. **Q:** Speed of light in fiber?
   A: ≈200,000 km/s, about 2/3 of vacuum speed.

9. **Q:** Minimum NY–London round trip latency?
   A: ≈56 ms over 5,600 km.

### 1.2 Quantitative Benchmarks & Operational Scale Triggers

10. **Q:** Redis capacity and throughput per node?
    A: Up to 1 TB RAM; 100k–200k+ ops/sec.

11. **Q:** When to scale a cache?
    A: Hit rate <80%, memory >80%, >100k ops/sec, or read latency >1 ms.

12. **Q:** Single Postgres limits?
    A: Up to 64 TiB (Aurora 256 TiB); 50k read TPS; 10k–20k write TPS.

13. **Q:** Postgres connection range?
    A: 5k–20k concurrent connections.

14. **Q:** Postgres latencies?
    A: Cached reads 1–5 ms; disk reads 5–30 ms; commits 5–15 ms.

15. **Q:** When to scale a relational DB?
    A: Near 50 TiB, >10k write TPS, uncached reads >5 ms, impractical backups.

16. **Q:** App server capacity?
    A: 100k+ concurrent connections per node; 30–60s container startup.

17. **Q:** When to scale app servers?
    A: CPU >70–80%, SLA breaches, or memory >80%.

18. **Q:** Kafka broker throughput and latency?
    A: Up to 1M msgs/sec per broker; 1–5 ms in-region.

19. **Q:** When to scale Kafka?
    A: Broker near 800k msgs/sec, ~200k partitions, or growing consumer lag.

### 1.3 Anti-Patterns

20. **Q:** Why not shard 10M Yelp listings?
    A: ~10 GB, ~100 GB with reviews—fits in memory on one node.

21. **Q:** Size of a 100k × 100k leaderboard?
    A: ~400 GB; fits a single 1 TB Redis node.

22. **Q:** When is caching simple indexed lookups unnecessary?
    A: NVMe indexed lookups take 1–5 ms; cache only JOINs, aggregates, or extreme reads.

23. **Q:** Should 5,000 WPS use a message queue?
    A: No; Postgres handles 10k–20k simple writes/sec.

24. **Q:** When are message queues justified for writes?
    A: Decoupling consumers, spikes over 20k WPS, or event sourcing.

## Part 2: Data Storage, Indexing & Modeling

### 2.1 Database Model Taxonomy

25. **Q:** Relational strengths and limits?
    A: ACID, schema validation, JOINs; scaling needs sharding, migrations need planning.

26. **Q:** Document DB trade-off?
    A: Schema flexibility; denormalization causes update anomalies and memory overhead.

27. **Q:** Key-value strengths and limits?
    A: O(1) lookups, high throughput; no range scans or attribute filtering.

28. **Q:** Wide-column strengths and limits?
    A: High append writes, clustering-key range scans; modeling tied to query patterns.

29. **Q:** Graph DB trade-off?
    A: Fast multi-hop traversal; hard to partition, unnecessary for standard queries.

30. **Q:** Fixed schema and transaction-critical → ?
    A: Relational (Postgres, MySQL).

### 2.2 Schema Design, Normalization & Indexing

31. **Q:** What does 3NF guarantee?
    A: Each datum stored once, preventing update anomalies.

32. **Q:** When is denormalization valid?
    A: Analytics, point-in-time snapshots, read-heavy eventually consistent feeds.

33. **Q:** Best practice for denormalized views?
    A: Keep normalized SQL truth; put denormalized views in cache or search index.

34. **Q:** How is "like once" enforced?
    A: Composite primary key (user_id, post_id) on likes.

35. **Q:** What index serves GET /users/{id}/posts by time?
    A: Composite (user_id, created_at DESC).

### 2.3 Physical Storage & Indexing Mechanics

36. **Q:** Postgres disk page size?
    A: Typically 8 KB.

37. **Q:** Without an index, how is a row found?
    A: Sequential full-table scan through every page.

38. **Q:** B-tree structure?
    A: Self-balancing m-way tree; leaves at equal depth; nodes sized to pages.

39. **Q:** What queries do B-trees support?
    A: Equality, ranges, prefix LIKE 'abc%', and ORDER BY.

40. **Q:** Why do B-trees struggle at >100k writes/sec?
    A: Write amplification and random leaf-page I/O.

41. **Q:** LSM write path?
    A: WAL append plus memtable; flush to immutable SSTables (e.g., at 64 MB).

42. **Q:** Size-tiered vs leveled compaction?
    A: Size-tiered minimizes write amplification; leveled keeps fewer files for faster reads.

43. **Q:** LSM read optimizations?
    A: Per-SSTable Bloom filters and sparse indexes.

44. **Q:** LSM trade-off?
    A: Sequential writes at the cost of read amplification and compaction complexity.

45. **Q:** Hash index characteristics?
    A: O(1) equality; unusable for ranges or sorting.

46. **Q:** Why are hash indexes rare on disk?
    A: B-trees match nearly as fast and keep range scans.

47. **Q:** Why do two 1D indexes fail for location?
    A: Each scan returns a global strip; intersection filters huge rectangles.

48. **Q:** Geohash vs quadtree vs R-tree?
    A: Geohash: prefix strings; quadtree: adaptive recursive split; R-tree: overlapping MBRs for shapes.

49. **Q:** Geohash edge case?
    A: Points near cell boundaries may require scanning adjacent cells.

50. **Q:** Why does LIKE '%pattern%' scan fully?
    A: The leading wildcard prevents index use.

51. **Q:** What is an inverted index?
    A: Maps normalized tokens to sorted document ID lists.

52. **Q:** Text processing pipeline?
    A: Tokenize, lowercase, remove stop words, stem/lemmatize.

53. **Q:** What does Lucene/Elasticsearch scoring use?
    A: BM25 relevance, plus fuzzy and phrase proximity.

### 2.4 Index Optimization Patterns

54. **Q:** What is the leftmost prefix rule?
    A: Composite index usable only when filters start from the leftmost column.

55. **Q:** Can (user_id, created_at) serve WHERE created_at > X?
    A: No; it skips user_id.

56. **Q:** How to order composite index columns?
    A: High to low selectivity; equality before range; match ORDER BY.

57. **Q:** What is a covering index?
    A: Includes all queried columns, avoiding heap lookup (e.g., INCLUDE).

58. **Q:** When is a full table scan fine?
    A: Tables under 10k rows.

## Part 3: Distributed Systems Architecture & Scaling

### 3.1 CAP, PACELC & Consistency Models

59. **Q:** Define CAP consistency.
    A: Every read gets the most recent write or an error (linearizable).

60. **Q:** Define CAP availability.
    A: Every non-failing node returns a non-error response, possibly stale.

61. **Q:** Why is CAP really C vs A?
    A: Partition tolerance is non-negotiable in real networks.

62. **Q:** CP use cases and technologies?
    A: Ledgers, seat booking, inventory; Postgres primaries, Spanner, HBase.

63. **Q:** AP use cases and technologies?
    A: Feeds, view counts, reviews; Cassandra, Couchbase, DynamoDB async.

64. **Q:** What does PACELC add?
    A: Else (no partition), trade latency vs consistency.

65. **Q:** Spanner vs Cassandra in PACELC?
    A: Spanner PC/EC; Cassandra PA/EL.

66. **Q:** Can CAP choices vary by feature?
    A: Yes; Ticketmaster booking CP, browsing AP.

67. **Q:** Order consistency models strongest to weakest.
    A: Strong, causal, read-your-own-writes, eventual.

68. **Q:** Why is strong consistency slow?
    A: Synchronous consensus (2PC, Paxos, Raft).

69. **Q:** What is causal consistency?
    A: Causally related ops appear in the same order everywhere.

70. **Q:** What is read-your-own-writes?
    A: A user always sees their own updates immediately.

71. **Q:** What is eventual consistency?
    A: Replicas converge without new writes; lowest latency, highest throughput.

### 3.2 Partitioning vs. Sharding

72. **Q:** Partitioning vs sharding?
    A: Partitioning splits within one instance; sharding spreads rows across servers.

73. **Q:** Three shard key requirements?
    A: High cardinality, uniform distribution, alignment with >90% of queries.

74. **Q:** Why is country_code a bad shard key?
    A: Uneven traffic—e.g., 90% hits the US shard.

### 3.3 Sharding Strategies & Production Challenges

75. **Q:** Range-based sharding downside?
    A: Monotonic keys like created_at hot-spot the latest shard.

76. **Q:** Hash-based sharding downside?
    A: Changing shard count remaps nearly 100% of keys.

77. **Q:** Directory-based sharding trade-off?
    A: Flexible hot-key moves, but extra hop and lookup SPOF.

78. **Q:** How is the celebrity problem mitigated?
    A: Key salting, account isolation, dynamic shard splitting.

79. **Q:** What is scatter-gather's cost?
    A: Queries without shard key hit all N shards, multiplying latency and I/O.

80. **Q:** How is scatter-gather mitigated?
    A: Cache with TTL, denormalize, or precompute asynchronously.

81. **Q:** 2PC drawbacks?
    A: High latency, blocking, fragile under failures.

82. **Q:** What is the Saga pattern?
    A: Local transactions with events; failures trigger reverse compensating transactions.

### 3.4 Consistent Hashing & Virtual Nodes

83. **Q:** Why does modulo hashing fail on resize?
    A: Changing N invalidates nearly all mappings, causing massive data movement.

84. **Q:** How does consistent hashing locate a key?
    A: Hash onto ring (0 to 2^32−1); walk clockwise to first node.

85. **Q:** Data moved when adding a node?
    A: About 1/N of the dataset.

86. **Q:** Node positions in the add/remove examples? (conflict)
    A: Diagram: Node 2 at 90, Node 3 at 180; text: Node 2 at 25, Node 3 at 50.

87. **Q:** Problem with one ring point per node?
    A: Uneven ranges; a failed node dumps all load on its neighbor.

88. **Q:** How many vnodes per machine?
    A: E.g., K = 100–250.

89. **Q:** Vnode benefits?
    A: Failed node's load spreads across all nodes; new nodes take chunks from all.

90. **Q:** Do vnodes fix hot keys?
    A: No; they fix structural, not workload, imbalance.

91. **Q:** Workload imbalance fixes?
    A: Read replicas, key salting, adaptive rebalancing.

92. **Q:** Cassandra's partitioner?
    A: Murmur3Partitioner with vnodes.

93. **Q:** How does DynamoDB replicate partitions?
    A: Across 3 AZs with Raft consensus.

94. **Q:** How does Redis Cluster shard?
    A: 16,384 fixed hash slots, slot = CRC16(key) mod 16384.

## Part 4: Caching Strategies

### 4.1 Multi-Tier Caching Topology

95. **Q:** List cache tiers top to bottom.
    A: Client, CDN edge, in-process, distributed cache, persistent DB.

96. **Q:** In-process vs distributed cache latency?
    A: Sub-microsecond vs 1–2 ms network call.

97. **Q:** In-process cache downside?
    A: Per-node isolation risks stale inconsistent data; heap and GC limits.

98. **Q:** Ideal in-process cache data?
    A: Static reference data, feature flags, rate-limit counters.

### 4.2 Core Cache Read/Write Patterns

99. **Q:** Cache-aside read and write paths?
    A: Miss reads DB then caches; writes go to DB then invalidate key.

100. **Q:** Cache-aside pros and cons?
     A: Only requested data cached, survives cache failure; miss penalty and stampedes.

101. **Q:** Write-through pros and cons?
     A: Never stale; high write latency, cache pollution, dual-write inconsistency.

102. **Q:** Write-behind trade-off?
     A: Ultra-high write throughput; data loss if cache crashes before flush.

103. **Q:** What is read-through?
     A: Cache acts as proxy, fetching DB on miss; CDN architecture.

### 4.3 Eviction Policies & Failure Modes

104. **Q:** LRU vs LFU?
     A: LRU evicts least recently accessed; LFU evicts least frequent, good for trends.

105. **Q:** Is FIFO common?
     A: Rarely used in production.

106. **Q:** What is a cache stampede?
     A: Popular key expires; concurrent misses flood and collapse the DB.

107. **Q:** Stampede mitigations?
     A: Single-flight coalescing, cache warming, probabilistic early expiration (XFetch).

108. **Q:** Hot key mitigations?
     A: Suffix replication, in-process fallback cache, rate limiting abusers.

109. **Q:** Invalidation inconsistency mitigations?
     A: Delete key after DB update, short TTLs, accept eventual consistency.

### 4.4 5-Step Caching Framework

110. **Q:** What are the five caching steps?
     A: Quantify bottleneck, choose candidates, pick pattern, set eviction/TTL, add failure defenses.

111. **Q:** Default pattern per workload?
     A: Cache-aside for web, write-behind for metrics, CDN for media.

## Part 5: API Design & Communication Protocols

### 5.1 API Protocol Selection

112. **Q:** REST vs GraphQL vs gRPC use cases?
     A: REST public APIs; GraphQL variable frontends; gRPC internal low-latency calls.

113. **Q:** gRPC format and advantage?
     A: HTTP/2 binary Protobuf; up to 10× throughput, compile-time type safety.

114. **Q:** What does GraphQL eliminate?
     A: Over-fetching and under-fetching.

### 5.2 RESTful Modeling & Idempotency

115. **Q:** REST path naming rules?
     A: Plural nouns, no verbs; path params identify; query params filter/sort/paginate.

116. **Q:** Which verbs are idempotent?
     A: GET, PUT, DELETE; POST not; PATCH not unless a set operation.

117. **Q:** Which verb is safe?
     A: Only GET.

### 5.3 Advanced API Patterns

118. **Q:** Offset pagination failure modes?
     A: Inserts cause duplicates/skips; O(N) slow at high offsets.

119. **Q:** Cursor pagination benefits?
     A: O(1) index lookup and stable under concurrent writes.

120. **Q:** How do idempotency keys work?
     A: Client UUID header; gateway returns cached response if key exists.

121. **Q:** Why standard error envelopes?
     A: Consistent error bodies simplify client handling.

122. **Q:** What is GraphQL N+1?
     A: 1 query for events plus 1 per venue (101 calls).

123. **Q:** How is N+1 fixed?
     A: Batching/DataLoader into single IN (...) queries.

### 5.4 API Security, RBAC & Rate Limiting

124. **Q:** API keys vs JWT?
     A: API keys need DB lookup; JWTs verify statelessly via signature.

125. **Q:** When use API keys?
     A: Server-to-server or third-party developer access.

126. **Q:** What does a JWT carry?
     A: Signed claims like sub, role, iat, exp.

127. **Q:** What is RBAC?
     A: Roles get permissions; users get roles; checked per request.

128. **Q:** Rate limit scopes?
     A: Per-user, per-IP, or endpoint-specific.

129. **Q:** Rate limit response?
     A: 429 with Retry-After, X-RateLimit-Limit, X-RateLimit-Remaining.

## Part 6: Networking Essentials

### 6.1 Networking Stack & Request Lifecycle

130. **Q:** Layers 3, 4, 7?
     A: IP routing; TCP/UDP transport; HTTP/WebSockets/gRPC/DNS application.

131. **Q:** Request lifecycle steps?
     A: DNS resolve, TCP 3-way handshake, HTTP exchange, FIN/ACK teardown.

### 6.2 Transport Protocols Comparison

132. **Q:** TCP guarantees and header size?
     A: Ordered, error-checked delivery with flow/congestion control; 20–60 bytes.

133. **Q:** UDP guarantees and uses?
     A: None; 8-byte header; gaming, VoIP, live video, DNS.

134. **Q:** What is QUIC?
     A: Over UDP, multiplexed guaranteed streams with built-in TLS 1.3; HTTP/3 baseline.

### 6.3 Push & Streaming Protocols

135. **Q:** SSE vs WebSockets vs WebRTC?
     A: SSE server→client; WebSockets full-duplex; WebRTC peer-to-peer UDP.

136. **Q:** SSE use cases?
     A: Stock tickers, news feeds, scores, LLM streaming.

137. **Q:** WebSocket use cases?
     A: Chat, collaborative editing, multiplayer games.

138. **Q:** WebRTC STUN vs TURN?
     A: STUN finds public IP/port; TURN relays when NAT traversal fails.

### 6.4 Load Balancing Architecture

139. **Q:** L4 vs L7 load balancer routing?
     A: L4 by IP/port; L7 by headers, paths, cookies, payload.

140. **Q:** L4 vs L7 performance?
     A: L4 ultra-fast; L7 CPU-heavy from TLS termination and parsing.

141. **Q:** L4 vs L7 ideal workloads?
     A: L4 WebSocket/TCP streams; L7 web apps, REST, path routing.

142. **Q:** Which algorithm suits SSE/WebSockets?
     A: Least connections.

143. **Q:** What does IP hash provide?
     A: Session stickiness.

144. **Q:** How does Redis Cluster client-side routing work?
     A: Client hashes key to slot; wrong node replies MOVED.

### 6.5 Global Latency, CDNs & Fault Tolerance

145. **Q:** How much do CDNs cut latency?
     A: From >100 ms to <5 ms.

146. **Q:** What is regional partitioning?
     A: Co-locate servers and DBs per region, avoiding cross-ocean hops.

147. **Q:** Why strict timeouts?
     A: Prevent thread pool exhaustion.

148. **Q:** Why add jitter to backoff?
     A: Prevent synchronized retries creating a thundering herd.

149. **Q:** Circuit breaker states?
     A: Closed normal; open fails fast; half-open tests recovery.

**Takeaway:** Size with modern hardware numbers before distributing; pick C vs A per feature, shard keys by cardinality and alignment, cache-aside with stampede defenses, and design idempotent, cursor-paginated APIs.
