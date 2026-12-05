# System Design Core Concepts Reference Guide - Review

## Part 1: System Performance & Hardware Baseline

### 1.1 Modern Hardware Landscape & Scale Paradigms

1. Why do outdated hardware assumptions cause bad designs?  
   They lead to over-engineered architectures; single machines now handle former distributed workloads.

2. RAM on standard vs memory-optimized instances?  
   512 GiB standard (m6i.32xlarge); 4 TB to 24 TB memory-optimized.

3. Can a sub-1 TB database live in memory?  
   Yes, comfortably.

4. Local NVMe storage per instance?  
   60 TB with sub-millisecond I/O (i3en.24xlarge).

5. HDD capacity per instance and use?  
   Up to 336 TB for high-volume sequential log workloads.

6. Datacenter network bandwidth?  
   25 Gbps standard; 50–100 Gbps high-performance.

7. Same-AZ, cross-AZ, cross-region latency?  
   <1 ms; 1–2 ms; 50–150 ms.

8. Speed of light in fiber?  
   ≈200,000 km/s, about 2/3 of vacuum speed.

9. Minimum NY–London round trip latency?  
   ≈56 ms over 5,600 km.

> **Key takeaway:** Use modern hardware numbers before distributing: 512 GiB-24 TB RAM, 60 TB NVMe, 25-100 Gbps networks; latency <1ms same-AZ, 1-2ms cross-AZ, 50-150ms cross-region, bounded by light in fiber (~56ms NY-London round trip).

### 1.2 Quantitative Benchmarks & Operational Scale Triggers

10. Redis capacity and throughput per node?  
    Up to 1 TB RAM; 100k–200k+ ops/sec.

11. When to scale a cache?  
    Hit rate <80%, memory >80%, >100k ops/sec, or read latency >1 ms.

12. Single Postgres limits?  
    Up to 64 TiB (Aurora 256 TiB); 50k read TPS; 10k–20k write TPS.

13. Postgres connection range?  
    5k–20k concurrent connections.

14. Postgres latencies?  
    Cached reads 1–5 ms; disk reads 5–30 ms; commits 5–15 ms.

15. When to scale a relational DB?  
    Near 50 TiB, >10k write TPS, uncached reads >5 ms, impractical backups.

16. App server capacity?  
    100k+ concurrent connections per node; 30–60s container startup.

17. When to scale app servers?  
    CPU >70–80%, SLA breaches, or memory >80%.

18. Kafka broker throughput and latency?  
    Up to 1M msgs/sec per broker; 1–5 ms in-region.

19. When to scale Kafka?  
    Broker near 800k msgs/sec, ~200k partitions, or growing consumer lag.

> **Key takeaway:** Know single-node limits and scale triggers: Redis ~1TB / 100-200k ops/s, Postgres ~64 TiB / 50k reads / 10-20k writes per second with 1-30ms latencies, app servers 100k+ connections, Kafka ~1M msgs/s per broker.

### 1.3 Anti-Patterns

20. Why not shard 10M Yelp listings?  
    ~10 GB, ~100 GB with reviews-fits in memory on one node.

21. Size of a 100k × 100k leaderboard?  
    ~400 GB; fits a single 1 TB Redis node.

22. When is caching simple indexed lookups unnecessary?  
    NVMe indexed lookups take 1–5 ms; cache only JOINs, aggregates, or extreme reads.

23. Should 5,000 WPS use a message queue?  
    No; Postgres handles 10k–20k simple writes/sec.

24. When are message queues justified for writes?  
    Decoupling consumers, spikes over 20k WPS, or event sourcing.

## Part 2: Data Storage, Indexing & Modeling

### 2.1 Database Model Taxonomy

25. Relational strengths and limits?  
    ACID, schema validation, JOINs; scaling needs sharding, migrations need planning.

26. Document DB trade-off?  
    Schema flexibility; denormalization causes update anomalies and memory overhead.

27. Key-value strengths and limits?  
    O(1) lookups, high throughput; no range scans or attribute filtering.

28. Wide-column strengths and limits?  
    High append writes, clustering-key range scans; modeling tied to query patterns.

29. Graph DB trade-off?  
    Fast multi-hop traversal; hard to partition, unnecessary for standard queries.

30. Fixed schema and transaction-critical → ?  
    Relational (Postgres, MySQL).

> **Key takeaway:** Do the math before sharding or caching (10M listings or a 400GB leaderboard fit on one node, NVMe lookups are 1-5ms, 5k WPS needs no queue); pick relational, document, key-value, wide-column or graph by their strengths, defaulting to relational for fixed schemas and transactions.

### 2.2 Schema Design, Normalization & Indexing

31. What does 3NF guarantee?  
    Each datum stored once, preventing update anomalies.

32. When is denormalization valid?  
    Analytics, point-in-time snapshots, read-heavy eventually consistent feeds.

33. Best practice for denormalized views?  
    Keep normalized SQL truth; put denormalized views in cache or search index.

34. How is "like once" enforced?  
    Composite primary key (user_id, post_id) on likes.

35. What index serves GET /users/{id}/posts by time?  
    Composite (user_id, created_at DESC).

### 2.3 Physical Storage & Indexing Mechanics

> **Key takeaway:** 3NF stores each fact once; denormalize only for analytics, snapshots or read-heavy feeds, keeping normalized SQL as truth with denormalized views in cache or search; enforce uniqueness with composite keys and match indexes to access patterns.

36. Postgres disk page size?  
    Typically 8 KB.

37. Without an index, how is a row found?  
    Sequential full-table scan through every page.

38. B-tree structure?  
    Self-balancing m-way tree; leaves at equal depth; nodes sized to pages.

39. What queries do B-trees support?  
    Equality, ranges, prefix LIKE 'abc%', and ORDER BY.

40. Why do B-trees struggle at >100k writes/sec?  
    Write amplification and random leaf-page I/O.

41. LSM write path?  
    WAL append plus memtable; flush to immutable SSTables (e.g., at 64 MB).

42. Size-tiered vs leveled compaction?  
    Size-tiered minimizes write amplification; leveled keeps fewer files for faster reads.

43. LSM read optimizations?  
    Per-SSTable Bloom filters and sparse indexes.

44. LSM trade-off?  
    Sequential writes at the cost of read amplification and compaction complexity.

> **Key takeaway:** Without an index Postgres scans 8KB pages; B-trees serve equality, ranges, prefix LIKE and ORDER BY but struggle with very high write rates; LSM trees append to WAL + memtable then SSTables, using compaction strategies, Bloom filters and sparse indexes at the cost of read amplification.

45. Hash index characteristics?  
    O(1) equality; unusable for ranges or sorting.

46. Why are hash indexes rare on disk?  
    B-trees match nearly as fast and keep range scans.

47. Why do two 1D indexes fail for location?  
    Each scan returns a global strip; intersection filters huge rectangles.

48. Geohash vs quadtree vs R-tree?  
    Geohash: prefix strings; quadtree: adaptive recursive split; R-tree: overlapping MBRs for shapes.

49. Geohash edge case?  
    Points near cell boundaries may require scanning adjacent cells.

50. Why does LIKE '%pattern%' scan fully?  
    The leading wildcard prevents index use.

51. What is an inverted index?  
    Maps normalized tokens to sorted document ID lists.

52. Text processing pipeline?  
    Tokenize, lowercase, remove stop words, stem/lemmatize.

53. What does Lucene/Elasticsearch scoring use?  
    BM25 relevance, plus fuzzy and phrase proximity.

> **Key takeaway:** Hash indexes only do equality; location needs geohash, quadtree or R-tree (watch cell edges); leading-wildcard LIKE can't use an index, so use an inverted index with tokenize/normalize/stem pipelines and BM25 scoring.

### 2.4 Index Optimization Patterns

54. What is the leftmost prefix rule?  
    Composite index usable only when filters start from the leftmost column.

55. Can (user_id, created_at) serve WHERE created_at > X?  
    No; it skips user_id.

56. How to order composite index columns?  
    High to low selectivity; equality before range; match ORDER BY.

57. What is a covering index?  
    Includes all queried columns, avoiding heap lookup (e.g., INCLUDE).

58. When is a full table scan fine?  
    Tables under 10k rows.

## Part 3: Distributed Systems Architecture & Scaling

### 3.1 CAP, PACELC & Consistency Models

59. Define CAP consistency.  
    Every read gets the most recent write or an error (linearizable).

60. Define CAP availability.  
    Every non-failing node returns a non-error response, possibly stale.

61. Why is CAP really C vs A?  
    Partition tolerance is non-negotiable in real networks.

62. CP use cases and technologies?  
    Ledgers, seat booking, inventory; Postgres primaries, Spanner, HBase.

63. AP use cases and technologies?  
    Feeds, view counts, reviews; Cassandra, Couchbase, DynamoDB async.

64. What does PACELC add?  
    Else (no partition), trade latency vs consistency.

65. Spanner vs Cassandra in PACELC?  
    Spanner PC/EC; Cassandra PA/EL.

66. Can CAP choices vary by feature?  
    Yes; Ticketmaster booking CP, browsing AP.

67. Order consistency models strongest to weakest.  
    Strong, causal, read-your-own-writes, eventual.

68. Why is strong consistency slow?  
    Synchronous consensus (2PC, Paxos, Raft).

69. What is causal consistency?  
    Causally related ops appear in the same order everywhere.

70. What is read-your-own-writes?  
    A user always sees their own updates immediately.

71. What is eventual consistency?  
    Replicas converge without new writes; lowest latency, highest throughput.

> **Key takeaway:** Composite indexes follow the leftmost prefix rule (equality before range, match ORDER BY) and covering indexes skip heap reads; CAP is really C vs A per feature (PACELC adds latency vs consistency), and know the consistency spectrum from strong (consensus, slow) to eventual.

### 3.2 Partitioning vs. Sharding

72. Partitioning vs sharding?  
    Partitioning splits within one instance; sharding spreads rows across servers.

73. Three shard key requirements?  
    High cardinality, uniform distribution, alignment with >90% of queries.

74. Why is country_code a bad shard key?  
    Uneven traffic-e.g., 90% hits the US shard.

### 3.3 Sharding Strategies & Production Challenges

75. Range-based sharding downside?  
    Monotonic keys like created_at hot-spot the latest shard.

76. Hash-based sharding downside?  
    Changing shard count remaps nearly 100% of keys.

77. Directory-based sharding trade-off?  
    Flexible hot-key moves, but extra hop and lookup SPOF.

78. How is the celebrity problem mitigated?  
    Key salting, account isolation, dynamic shard splitting.

79. What is scatter-gather's cost?  
    Queries without shard key hit all N shards, multiplying latency and I/O.

80. How is scatter-gather mitigated?  
    Cache with TTL, denormalize, or precompute asynchronously.

81. 2PC drawbacks?  
    High latency, blocking, fragile under failures.

82. What is the Saga pattern?  
    Local transactions with events; failures trigger reverse compensating transactions.

> **Key takeaway:** Shard keys need high cardinality, uniform spread and query alignment; know range, hash and directory sharding downsides, mitigate celebrities with salting or isolation, avoid scatter-gather via caching or precompute, and prefer Sagas with compensation over fragile 2PC.

### 3.4 Consistent Hashing & Virtual Nodes

83. Why does modulo hashing fail on resize?  
    Changing N invalidates nearly all mappings, causing massive data movement.

84. How does consistent hashing locate a key?  
    Hash onto ring (0 to 2^32−1); walk clockwise to first node.

85. Data moved when adding a node?  
    About 1/N of the dataset.

86. Node positions in the add/remove examples? (conflict)  
    Diagram: Node 2 at 90, Node 3 at 180; text: Node 2 at 25, Node 3 at 50.

87. Problem with one ring point per node?  
    Uneven ranges; a failed node dumps all load on its neighbor.

88. How many vnodes per machine?  
    E.g., K = 100–250.

89. Vnode benefits?  
    Failed node's load spreads across all nodes; new nodes take chunks from all.

90. Do vnodes fix hot keys?  
    No; they fix structural, not workload, imbalance.

91. Workload imbalance fixes?  
    Read replicas, key salting, adaptive rebalancing.

92. Cassandra's partitioner?  
    Murmur3Partitioner with vnodes.

93. How does DynamoDB replicate partitions?  
    Across 3 AZs with Raft consensus.

94. How does Redis Cluster shard?  
    16,384 fixed hash slots, slot = CRC16(key) mod 16384.

> **Key takeaway:** Consistent hashing moves only ~1/N keys on resize; vnodes (100-250 per machine) fix structural imbalance but not hot keys (use replicas or salting); know Cassandra Murmur3, DynamoDB 3-AZ Raft and Redis Cluster's 16,384 CRC16 slots.

## Part 4: Caching Strategies

### 4.1 Multi-Tier Caching Topology

95. List cache tiers top to bottom.  
    Client, CDN edge, in-process, distributed cache, persistent DB.

96. In-process vs distributed cache latency?  
    Sub-microsecond vs 1–2 ms network call.

97. In-process cache downside?  
    Per-node isolation risks stale inconsistent data; heap and GC limits.

98. Ideal in-process cache data?  
    Static reference data, feature flags, rate-limit counters.

### 4.2 Core Cache Read/Write Patterns

99. Cache-aside read and write paths?  
    Miss reads DB then caches; writes go to DB then invalidate key.

100. Cache-aside pros and cons?  
     Only requested data cached, survives cache failure; miss penalty and stampedes.

101. Write-through pros and cons?  
     Never stale; high write latency, cache pollution, dual-write inconsistency.

102. Write-behind trade-off?  
     Ultra-high write throughput; data loss if cache crashes before flush.

103. What is read-through?  
     Cache acts as proxy, fetching DB on miss; CDN architecture.

> **Key takeaway:** Cache tiers run client, CDN, in-process (sub-µs but inconsistent), distributed (1-2ms) and DB; know cache-aside, write-through, write-behind and read-through trade-offs.

### 4.3 Eviction Policies & Failure Modes

104. LRU vs LFU?  
     LRU evicts least recently accessed; LFU evicts least frequent, good for trends.

105. Is FIFO common?  
     Rarely used in production.

106. What is a cache stampede?  
     Popular key expires; concurrent misses flood and collapse the DB.

107. Stampede mitigations?  
     Single-flight coalescing, cache warming, probabilistic early expiration (XFetch).

108. Hot key mitigations?  
     Suffix replication, in-process fallback cache, rate limiting abusers.

109. Invalidation inconsistency mitigations?  
     Delete key after DB update, short TTLs, accept eventual consistency.

> **Key takeaway:** LRU vs LFU eviction (FIFO is rare); prevent stampedes with single-flight, warming or probabilistic early expiry, spread hot keys with suffix replicas or local fallback, and handle invalidation by delete-after-write with short TTLs.

### 4.4 5-Step Caching Framework

110. What are the five caching steps?  
     Quantify bottleneck, choose candidates, pick pattern, set eviction/TTL, add failure defenses.

111. Default pattern per workload?  
     Cache-aside for web, write-behind for metrics, CDN for media.

## Part 5: API Design & Communication Protocols

### 5.1 API Protocol Selection

112. REST vs GraphQL vs gRPC use cases?  
     REST public APIs; GraphQL variable frontends; gRPC internal low-latency calls.

113. gRPC format and advantage?  
     HTTP/2 binary Protobuf; up to 10× throughput, compile-time type safety.

114. What does GraphQL eliminate?  
     Over-fetching and under-fetching.

### 5.2 RESTful Modeling & Idempotency

115. REST path naming rules?  
     Plural nouns, no verbs; path params identify; query params filter/sort/paginate.

116. Which verbs are idempotent?  
     GET, PUT, DELETE; POST not; PATCH not unless a set operation.

117. Which verb is safe?  
     Only GET.

> **Key takeaway:** Cache only after quantifying the bottleneck (cache-aside for web, write-behind for metrics, CDN for media); choose REST for public, GraphQL for flexible frontends, gRPC for internal speed; use plural noun paths and know which verbs are idempotent (GET, PUT, DELETE) and safe (GET).

### 5.3 Advanced API Patterns

118. Offset pagination failure modes?  
     Inserts cause duplicates/skips; O(N) slow at high offsets.

119. Cursor pagination benefits?  
     O(1) index lookup and stable under concurrent writes.

120. How do idempotency keys work?  
     Client UUID header; gateway returns cached response if key exists.

121. Why standard error envelopes?  
     Consistent error bodies simplify client handling.

122. What is GraphQL N+1?  
     1 query for events plus 1 per venue (101 calls).

123. How is N+1 fixed?  
     Batching/DataLoader into single IN (...) queries.

> **Key takeaway:** Prefer cursor over offset pagination, use idempotency keys and standard error envelopes, and fix GraphQL N+1 with DataLoader batching.

### 5.4 API Security, RBAC & Rate Limiting

124. API keys vs JWT?  
     API keys need DB lookup; JWTs verify statelessly via signature.

125. When use API keys?  
     Server-to-server or third-party developer access.

126. What does a JWT carry?  
     Signed claims like sub, role, iat, exp.

127. What is RBAC?  
     Roles get permissions; users get roles; checked per request.

128. Rate limit scopes?  
     Per-user, per-IP, or endpoint-specific.

129. Rate limit response?  
     429 with Retry-After, X-RateLimit-Limit, X-RateLimit-Remaining.

> **Key takeaway:** API keys need lookups and suit server-to-server; JWTs verify statelessly with signed claims; use RBAC; rate limit per user, IP or endpoint and return 429 with Retry-After and limit headers.

## Part 6: Networking Essentials

### 6.1 Networking Stack & Request Lifecycle

130. Layers 3, 4, 7?  
     IP routing; TCP/UDP transport; HTTP/WebSockets/gRPC/DNS application.

131. Request lifecycle steps?  
     DNS resolve, TCP 3-way handshake, HTTP exchange, FIN/ACK teardown.

### 6.2 Transport Protocols Comparison

132. TCP guarantees and header size?  
     Ordered, error-checked delivery with flow/congestion control; 20–60 bytes.

133. UDP guarantees and uses?  
     None; 8-byte header; gaming, VoIP, live video, DNS.

134. What is QUIC?  
     Over UDP, multiplexed guaranteed streams with built-in TLS 1.3; HTTP/3 baseline.

### 6.3 Push & Streaming Protocols

135. SSE vs WebSockets vs WebRTC?  
     SSE server→client; WebSockets full-duplex; WebRTC peer-to-peer UDP.

136. SSE use cases?  
     Stock tickers, news feeds, scores, LLM streaming.

137. WebSocket use cases?  
     Chat, collaborative editing, multiplayer games.

138. WebRTC STUN vs TURN?  
     STUN finds public IP/port; TURN relays when NAT traversal fails.

> **Key takeaway:** Know the network layers and request lifecycle, TCP (ordered, reliable) vs UDP (none, fast) vs QUIC (HTTP/3, built-in TLS), and pick SSE for one-way, WebSockets for full duplex, WebRTC for peer-to-peer with STUN/TURN.

### 6.4 Load Balancing Architecture

139. L4 vs L7 load balancer routing?  
     L4 by IP/port; L7 by headers, paths, cookies, payload.

140. L4 vs L7 performance?  
     L4 ultra-fast; L7 CPU-heavy from TLS termination and parsing.

141. L4 vs L7 ideal workloads?  
     L4 WebSocket/TCP streams; L7 web apps, REST, path routing.

142. Which algorithm suits SSE/WebSockets?  
     Least connections.

143. What does IP hash provide?  
     Session stickiness.

144. How does Redis Cluster client-side routing work?  
     Client hashes key to slot; wrong node replies MOVED.

> **Key takeaway:** L4 balancers route fast by IP/port (good for long-lived connections) while L7 route by content at higher CPU cost; use least connections for SSE/WebSockets, IP hash for stickiness, and know Redis Cluster MOVED redirects.

### 6.5 Global Latency, CDNs & Fault Tolerance

145. How much do CDNs cut latency?  
     From >100 ms to <5 ms.

146. What is regional partitioning?  
     Co-locate servers and DBs per region, avoiding cross-ocean hops.

147. Why strict timeouts?  
     Prevent thread pool exhaustion.

148. Why add jitter to backoff?  
     Prevent synchronized retries creating a thundering herd.

149. Circuit breaker states?  
     Closed normal; open fails fast; half-open tests recovery.

> **Key takeaway:** CDNs cut latency to under 5ms and regional partitioning avoids cross-ocean hops; use strict timeouts, jittered backoff and circuit breakers (closed, open, half-open) to contain failures.

**Takeaway:** Size with modern hardware numbers before distributing; pick C vs A per feature, shard keys by cardinality and alignment, cache-aside with stampede defenses, and design idempotent, cursor-paginated APIs.
