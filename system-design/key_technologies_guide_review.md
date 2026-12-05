# System Design Key Technologies Guide - Review

## 1. Architecture Overview & Selection Framework

### 1.1 Architectural Pattern Decision Tree

1. Complex relations, strict ACID, geospatial or JSON → ?  
   PostgreSQL.

2. Managed key-value, auto-scaling, single-digit ms → ?  
   DynamoDB.

3. Extreme write throughput, no single point of failure → ?  
   Apache Cassandra.

4. Stateful real-time stream processing, windowed aggregations → ?  
   Apache Flink.

5. Leader election, dynamic config, ephemeral state → ?  
   Apache ZooKeeper.

### 1.2 Technology Master Comparison Matrix

6. API Gateway key trade-off?  
   Potential single point of failure and proxy latency.

7. PostgreSQL default isolation and bottleneck?  
   Read Committed; write throughput limited by synchronous WAL flush.

8. DynamoDB default read consistency and trade-off?  
   Eventual (strong optional); high cost at scale, restricted query flexibility.

9. Cassandra bottleneck?  
   Reads slower than writes.

10. Redis consistency and bottleneck?  
    Async replication (non-ACID); memory limit and data-loss window.

11. Elasticsearch trade-off?  
    High memory footprint; update/deletion overhead.

12. Kafka delivery default and bottleneck?  
    At-least-once (exactly-once with transactions); hot partitions from poor keys.

13. Flink consistency and trade-off?  
    Internal exactly-once (Chandy-Lamport); complexity and sink idempotency needs.

14. ZooKeeper consistency and limits?  
    Sequential (ZAB); low write throughput, ZNodes under 1MB.

> **Key takeaway:** Map needs to tech (Postgres for relations/ACID/geo/JSON, DynamoDB for managed KV, Cassandra for extreme writes, Flink for stateful streams, ZooKeeper for coordination) and know each one's consistency default and bottleneck.

## 2. API Gateway Layer

### 2.1 Request Lifecycle & Core Flow

15. What is an API Gateway?  
    Single entry point for client requests in microservices, abstracting backends.

16. What are the six lifecycle stages?  
    Validation, middleware, routing, protocol translation, response transformation, response caching.

17. Why validate requests first?  
    Reject malformed traffic early to avoid wasting backend resources.

18. Name gateway middleware concerns.  
    Auth, rate limiting, IP filtering, SSL termination, tracing, compression/CORS, size limits.

19. What does SSL termination give?  
    Offloads TLS handshakes from internal services.

20. What is protocol translation?  
    Converting client HTTP/JSON into internal gRPC and back.

21. What responses should gateways cache?  
    Non-user-specific, high-frequency endpoint responses.

> **Key takeaway:** An API Gateway is the single entry point: validate first, then middleware (auth, rate limits, SSL termination, tracing), routing, protocol translation (HTTP to gRPC), response transformation and caching of non-user-specific responses.

### 2.3 Scaling Topology & Ecosystem Selection

22. How do gateways scale?  
    Stateless, horizontally behind L4/L7 load balancers.

23. External LB vs gateway load balancing?  
    LB routes to gateways; gateway client-side balances to backend instances.

24. How are gateways globally distributed?  
    Multi-region with GeoDNS routing.

25. Kong vs Tyk?  
    Kong: NGINX-based, Lua plugins; Tyk: native GraphQL, built-in analytics.

26. When to omit an API Gateway?  
    Simple monoliths or single client-server apps.

## 3. PostgreSQL

### 3.1 Relational Architecture & Normalization

27. How is many-to-many modeled?  
    Join table with composite primary key.

28. When denormalize in Postgres?  
    Selectively, e.g., like_count on posts to avoid aggregation JOINs.

> **Key takeaway:** Gateways scale statelessly behind load balancers and GeoDNS (Kong vs Tyk), and can be skipped for simple monoliths; in Postgres model many-to-many with composite-key join tables and denormalize selectively (like_count).

### 3.2 Indexing Deep Dive

29. What is GIN used for?  
    Full-text search (tsvector) and JSONB containment (@>).

30. What is GiST used for?  
    PostGIS spatial types and distance queries (ST_DWithin).

31. What does a covering (INCLUDE) index enable?  
    Index-only scans bypassing heap lookups.

32. What is a partial index?  
    Indexes a row subset (e.g., status = 'active') to cut size and overhead.

### 3.3 Storage Engine & Write Path

33. What is the Postgres write path?  
    Dirty shared buffers, WAL fsync at commit, background writer flushes pages.

34. How do indexes affect write latency?  
    Every index adds WAL records and page updates.

35. Postgres read and write throughput per core?  
    ~50,000+ indexed reads/sec; ~5,000 inserts/sec (WAL-bound).

36. When does Postgres performance drop?  
    Working set exceeds RAM or tables exceed ~100M rows unpartitioned.

> **Key takeaway:** Know Postgres indexes (GIN for full text/JSONB, GiST for PostGIS, covering INCLUDE, partial), the write path (WAL fsync at commit, every index adds cost), ~50k reads vs ~5k inserts per core, and the drop-off when the working set exceeds RAM or tables pass ~100M rows.

### 3.4 Concurrency Control, Isolation & Locking

37. What does MVCC guarantee?  
    Readers don't block writers; writers don't block readers.

38. Read Committed allows which anomalies?  
    Non-repeatable reads, phantoms, serialization anomalies.

39. What does Postgres Repeatable Read prevent beyond SQL standard?  
    Phantom reads.

40. How does Postgres treat Read Uncommitted?  
    Same as Read Committed due to MVCC.

41. What does Serializable require of applications?  
    Retries on serialization failures.

42. When use SELECT ... FOR UPDATE?  
    Read-modify-write races like bidding or inventory decrements.

43. How does OCC work in Postgres?  
    Version column; UPDATE WHERE version matches; retry if 0 rows.

> **Key takeaway:** MVCC keeps readers and writers from blocking; Read Committed allows non-repeatable reads and phantoms, Postgres Repeatable Read also blocks phantoms, Serializable needs app retries; use FOR UPDATE or OCC version columns for read-modify-write races.

### 3.5 Write Optimizations & Scaling

44. Why batch inserts?  
    Amortize WAL flush overhead.

45. What is write offloading?  
    Buffer non-critical writes in Kafka; flush in background batches.

46. What does table partitioning give?  
    Reduced index depth and isolated I/O (e.g., monthly ranges).

47. What extension shards Postgres?  
    Citus.

48. Async vs sync replication?  
    Async: fast, data-loss window; sync: zero loss, higher commit latency.

49. Read replica caveat?  
    Replication lag; must handle read-your-writes.

> **Key takeaway:** Scale Postgres writes with batching, Kafka write offloading, table partitioning and Citus sharding; async replicas are fast with a loss window, sync are lossless but slower, and read replicas need read-your-writes handling.

## 4. DynamoDB

### 4.1 Architecture & Data Model

50. Max DynamoDB item size?  
    400KB.

51. How is each partition replicated?  
    Across 3 AZs (1 leader, 2 followers) with Multi-Paxos.

52. When is a write acknowledged?  
    Once a quorum (2 of 3) persists the WAL.

### 4.2 Primary Key Mechanics

53. Partition key vs sort key?  
    Partition key hashed for placement; sort key orders items in a B-tree.

54. Why not use timestamps as sort keys?  
    Collision risk under concurrency.

55. Good monotonic sort key options?  
    Per-partition counters, UUID v7, Snowflake IDs, ULIDs.

> **Key takeaway:** DynamoDB: 400KB items, 3-AZ Multi-Paxos with 2-of-3 quorum acks, partition key hashed for placement and sort key ordered; avoid timestamp sort keys in favour of counters, UUIDv7, Snowflake or ULIDs.

### 4.3 GSI vs LSI

56. GSI vs LSI partition key?  
    GSI can differ; LSI must match the base table.

57. GSI vs LSI consistency?  
    GSI eventual only; LSI eventual or strong.

58. GSI vs LSI capacity?  
    GSI dedicated RCU/WCU; LSI shares base table capacity.

59. LSI size limit?  
    10 GB per partition key.

60. When can GSIs vs LSIs be created?  
    GSI anytime; LSI only at table creation.

61. Max GSIs and LSIs per table?  
    20 GSIs; 5 LSIs.

> **Key takeaway:** GSIs can use any key, are eventual only, have their own capacity and can be added anytime (20 max); LSIs share the partition key and capacity, allow strong reads, cap at 10GB per key and must be defined at creation (5 max).

### 4.4 Data Access Operations

62. Query vs Scan?  
    Query uses partition key efficiently; Scan reads everything-avoid in production.

63. Does ProjectionExpression reduce RCUs?  
    No; billing uses full item size.

### 4.5 Consistency, Capacity Units & Pricing

64. Eventual vs strong read cost?  
    0.5 RCU vs 1.0 RCU per 4KB.

65. Where are strong reads served?  
    The partition leader; unsupported on GSIs.

66. What is one WCU?  
    One write per second for items up to 1KB.

67. Per-partition throughput limits?  
    3,000 RCUs (12MB/s) and 1,000 WCUs (1MB/s).

68. When do partitions split?  
    Over 10GB or exceeding throughput limits.

69. DynamoDB transaction limit?  
    Up to 100 items, serializable isolation.

> **Key takeaway:** Query not Scan; projections don't cut RCUs; eventual reads cost half of strong (leader-only, not on GSIs); 1 WCU = 1KB write/s; partitions cap at 3,000 RCU/1,000 WCU and split past 10GB; transactions cover up to 100 items.

### 4.6 Advanced Features

70. What is DAX?  
    In-memory write/read-through cache with microsecond latency.

71. DAX nuances?  
    No strongly consistent reads cached; bypassing writes leave stale entries until TTL.

72. What are DynamoDB Streams?  
    Item-level CDC (INSERT, MODIFY, REMOVE) to Elasticsearch, Kinesis, Lambda.

## 5. Apache Cassandra

### 5.1 Wide-Column Data Model

73. What is a keyspace?  
    Top-level container defining replication strategy.

74. How are write conflicts resolved?  
    Last-Write-Wins by write timestamp.

### 5.2 Ring Topology, Partitioning & Gossip

75. Why vnodes in Cassandra?  
    Uniform distribution and heterogeneous hardware utilization.

76. What is the gossip protocol?  
    Peer-to-peer state exchange every second; no masters or SPOF.

77. What are seed nodes for?  
    Bootstrapping new nodes and preventing gossip isolation.

> **Key takeaway:** DAX gives microsecond caching but no strong reads and staleness if writes bypass it; Streams provide item-level CDC; Cassandra uses keyspaces, last-write-wins, vnodes, gossip and seed nodes.

### 5.3 Replication & Consistency Levels

78. NetworkTopologyStrategy vs SimpleStrategy?  
    Rack/DC-aware replicas vs clockwise single-DC test strategy.

79. What does QUORUM require?  
    Majority response, N/2 + 1.

80. When are reads strongly consistent?  
    When R + W > N.

### 5.4 Storage Engine (LSM-Tree)

81. Cassandra write path?  
    Commit log, memtable, flush to immutable SSTable.

82. Cassandra read path?  
    Memtable, Bloom filter check, SSTable index, read SSTables.

83. What does compaction remove?  
    Superseded updates and purged tombstones.

> **Key takeaway:** Use NetworkTopologyStrategy in production, QUORUM = N/2+1 and R + W > N for strong reads; Cassandra writes go commit log, memtable, SSTable, reads check memtable, Bloom filters and indexes, and compaction purges old versions and tombstones.

### 5.5 Fault Tolerance Mechanisms

84. What is the Phi Accrual failure detector?  
    Probabilistic threshold distinguishing crashes from transient spikes.

85. What is hinted handoff?  
    Coordinator stores hints for offline replicas and replays on recovery.

86. What is read repair?  
    Coordinator writes newest LWW state back to stale replicas.

### 5.6 Data Modeling Case Studies

87. Why did Discord's first schema fail?  
    (channel_id, message_id) made busy channels' partitions grow indefinitely.

88. How did Discord fix it?  
    Added a 10-day bucket to the partition key.

89. Ticketmaster seat schema?  
    PRIMARY KEY ((event_id, section_id), seat_id) plus denormalized section summary.

> **Key takeaway:** Cassandra repairs itself with Phi Accrual detection, hinted handoff and read repair; design partitions to stay bounded (Discord added time buckets; Ticketmaster keys by event and section).

## 6. Redis

### 6.1 Core Architecture & Persistence

90. Why is Redis single-threaded?  
    Eliminates mutex overhead; I/O multiplexing handles connections.

91. RDB vs AOF?  
    RDB snapshots lose data since last snapshot; AOF logs every write.

92. AOF fsync options?  
    always, everysec (default, ≤1s loss), or no.

93. What is MemoryDB?  
    AWS managed Redis alternative with full disk-backed WAL durability.

### 6.2 Topologies & Cluster Sharding

94. How does Redis Cluster shard?  
    16,384 slots via CRC16(key) % 16384.

95. What is a MOVED error?  
    Redirect telling the client to update its slot map.

96. What are hash tags?  
    {…} hashes only the inner string, co-locating keys for multi-key ops.

> **Key takeaway:** Redis is single-threaded with I/O multiplexing; RDB snapshots vs AOF logs (everysec loses at most ~1s, MemoryDB for full durability); Cluster uses 16,384 CRC16 slots with MOVED redirects and hash tags to co-locate multi-key ops.

### 6.3 Data Structures & Patterns

97. How does allkeys-lru work?  
    Approximates LRU via key sampling.

98. Redis hot key mitigations?  
    Client-side cache, key replication with random reads, replica reads.

99. How is a Redis lock acquired?  
    SET lock_key client_token NX EX 30.

100. Why release via Lua?  
     Avoid releasing another client's lock after expiry.

101. Redis lock caveat?  
     Async replication can grant duplicate locks; use fencing or ZooKeeper/etcd.

102. Leaderboard complexity?  
     Sorted sets, O(log N).

103. Fixed-window rate limit in Redis?  
     INCR; EXPIRE on first; wrap in Lua for atomicity.

104. Sliding-window rate limit in Redis?  
     Sorted set: ZREMRANGEBYSCORE, ZCARD, ZADD.

105. GEOSEARCH complexity?  
     O(N + log M).

106. How are crashed workers' Stream tasks reclaimed?  
     XCLAIM or XAUTOCLAIM.

107. Pub/Sub delivery guarantee?  
     Ephemeral, at-most-once.

108. What is sharded Pub/Sub?  
     SPUBLISH/SSUBSCRIBE route channels to slot owner nodes (Redis 7+).

109. Native vs homegrown pub/sub?  
     Native: 2 hops; homegrown: 3 hops plus manual connections and heartbeats.

> **Key takeaway:** Know Redis patterns: sampled LRU eviction, hot-key replicas, SET NX EX locks released via Lua (add fencing or etcd for safety), sorted-set leaderboards, INCR or ZSET rate limiters, GEOSEARCH, Streams with XAUTOCLAIM, and at-most-once (sharded) Pub/Sub.

## 7. Elasticsearch

### 7.1 Core Abstractions & Mappings

110. keyword vs text fields?  
     keyword: exact match, sort, aggregate; text: analyzed for relevance search.

### 7.2 REST API & Query DSL

111. How does Elasticsearch do OCC?  
     _version or if_seq_no / if_primary_term.

112. What does a bool query combine?  
     must, filter, range, and nested scopes.

### 7.3 Relevance Scoring & Pagination

113. What scoring does Elasticsearch use?  
     BM25, an evolution of TF-IDF.

114. Why does from/size fail deep?  
     Over 10,000 docs, O(N) heap sorting across shards.

115. What is search_after?  
     Stateless deep pagination using last doc's sort values.

116. What does PIT add?  
     Frozen snapshot so pagination stays consistent during indexing.

> **Key takeaway:** Elasticsearch keyword fields match exactly while text fields are analyzed; it supports OCC via seq_no/primary_term, bool queries and BM25 scoring; avoid deep from/size and paginate with search_after plus PIT.

### 7.4 Cluster Node Roles

117. Master vs data vs coordinating nodes?  
     Cluster management; shard storage/queries; fan-out and merge results.

118. What does an ingest node do?  
     Preprocessing pipelines before indexing.

### 7.5 Lucene Storage Engine

119. What is a shard?  
     A 1:1 Lucene index of immutable segments.

120. Why immutable segments?  
     Lock-free reads, efficient page caching, high compression.

121. How are deletes and updates handled?  
     Soft delete via .del bitset; update = soft delete + new segment insert.

122. Inverted index vs doc values?  
     Term → doc IDs for search; doc ID → value columnar for sort/aggregations.

> **Key takeaway:** Know node roles (master, data, coordinating, ingest); each shard is a Lucene index of immutable segments (lock-free, compressible) where updates are soft delete + insert; inverted indexes serve search and doc values serve sorts and aggregations.

## 8. Apache Kafka

### 8.1 Core Concepts

123. What is a partition?  
     Ordered, immutable, append-only log with sequential offsets.

124. Kafka message structure?  
     Key, value, timestamp, headers.

### 8.2 Partition Routing & Consumer Groups

125. How are keyed messages routed?  
     murmur2(key) % num_partitions, preserving per-key order.

126. What is the sticky partitioner?  
     Without keys, batches to one partition until full, then rotates.

127. Consumer group rule?  
     Each partition assigned to exactly one consumer in the group.

128. How to scale consumer parallelism?  
     Add partitions.

129. Why a pull model?  
     Consumers pace themselves; fast producers can't overwhelm them.

> **Key takeaway:** Kafka partitions are ordered append-only logs; keyed messages hash to a partition to keep per-key order, keyless ones use the sticky partitioner; one consumer per partition per group, so parallelism scales with partitions, and pull lets consumers set their pace.

### 8.3 Replication & Durability

130. What happens when a leader fails?  
     Controller promotes an ISR follower.

131. acks=0 vs 1 vs all?  
     No wait (risky); leader write; all ISR confirm (max durability).

### 8.5 Production Guidelines & Failure Recovery

132. Default max message size?  
     1MB (message.max.bytes).

133. How to handle large payloads?  
     Store blobs in S3; send URL pointers in Kafka.

134. Hot partition mitigations?  
     No key, random salting, compound keys, producer back-pressure.

135. What does an idempotent producer prevent?  
     Duplicate writes on retry.

136. How are poison messages handled?  
     Retry topic, then DLQ after N failures.

> **Key takeaway:** Leader failure promotes an in-sync follower; choose acks 0/1/all by durability need; keep messages under ~1MB by pointing to S3; fix hot partitions with salting or compound keys; use idempotent producers and retry topics then DLQs.

## 9. Apache Flink

### 9.1 Core Concepts & Operators

137. What is a Flink dataflow graph?  
     DAG of operators connected by streams.

### 9.2 State Backends

138. Memory vs FS vs RocksDB backends?  
     Heap (fast, RAM-limited); memory with checkpoints to S3/HDFS; RocksDB disk for TB-scale.

### 9.3 Watermarks & Event-Time

139. Processing time vs event time?  
     Machine clock vs timestamp embedded at the source.

140. What is a watermark?  
     Signal that all events with timestamps ≤ W have been processed.

141. Bounded out-of-orderness vs allowed lateness?  
     Grace before closing window vs extra grace before drop/side output.

### 9.4 Windowing Mechanisms

142. Tumbling vs sliding windows?  
     Fixed non-overlapping vs fixed overlapping.

143. What is a session window?  
     Dynamic window defined by an inactivity gap.

> **Key takeaway:** Flink runs operator DAGs with heap or RocksDB state; prefer event time with watermarks, bounded out-of-orderness and allowed lateness, and know tumbling, sliding and session windows.

### 9.6 Architecture & Chandy-Lamport Checkpointing

144. JobManager vs TaskManager?  
     Coordinator and checkpoint manager vs workers with task slots.

145. How does Chandy-Lamport checkpointing work?  
     Barriers flow; operators snapshot when all inputs' barriers arrive.

146. Flink recovery steps?  
     Pause, load latest checkpoint, reassign tasks, restore state, rewind source offsets.

## 10. Apache ZooKeeper

### 10.1 The Coordination Challenge

147. Why not coordinate via a DB or broadcasts?  
     DB is SPOF/bottleneck; broadcasts cause N² connections.

### 10.2 ZNodes

148. Persistent vs ephemeral ZNode?  
     Persistent until deleted; ephemeral deleted when session ends.

149. What is a sequential ZNode?  
     Gets an auto-incremented 10-digit suffix.

> **Key takeaway:** JobManager coordinates and TaskManagers work; Chandy-Lamport barrier checkpoints enable recovery by restoring state and rewinding offsets; ZooKeeper avoids DB or broadcast coordination, using persistent, ephemeral and sequential ZNodes.

### 10.3 Ensemble Roles & Quorum

150. Typical ensemble size?  
     3, 5, or 7 nodes.

151. Leader vs followers?  
     Leader handles writes; followers serve reads and vote.

152. Failures tolerated by 5 servers?  
     Up to 2.

### 10.4 Watches & Sessions

153. What are watches?  
     One-time triggers notifying clients when ZNodes change.

154. Typical session timeout?  
     10–30 seconds.

### 10.5 Coordination Patterns

155. How does leader election work?  
     Lowest sequential ephemeral node wins; each watches its predecessor.

156. Why watch only the predecessor?  
     Avoids thundering herd notifications.

157. How does the ZooKeeper lock work?  
     Lowest sequential node holds lock; others watch next lower node.

> **Key takeaway:** ZooKeeper ensembles of 3/5/7 tolerate minority failures (5 survives 2); a leader takes writes, watches are one-time, sessions time out in 10-30s, and election and locks use the lowest sequential ephemeral node with each watching only its predecessor.

### 10.6 ZAB Protocol

158. ZAB phases?  
     Elect leader with highest zxid; atomic broadcast via two-phase commit.

159. ZooKeeper guarantees?  
     Sequential consistency, atomicity, single system image, durability.

### 10.7 Modern Context

160. Why did Kafka move to KRaft?  
     Remove ZooKeeper complexity and scale partitions beyond its memory limits.

161. ZooKeeper alternatives?  
     etcd (Raft, Kubernetes) and Consul.

162. What is smart routing?  
     Gateway routes viewers to collocated chat servers using ZooKeeper state.

> **Key takeaway:** ZAB elects the highest-zxid leader and broadcasts atomically, guaranteeing sequential consistency; Kafka moved to KRaft to drop ZooKeeper's limits; etcd and Consul are alternatives; ZooKeeper state enables smart routing to co-located servers.

**Takeaway:** Postgres by default, DynamoDB/Cassandra for scale-out keys and writes, Redis for speed, Elasticsearch for search, Kafka for logs, Flink for stateful streams, ZooKeeper for coordination-know each one's consistency model and bottleneck.
