# System Design Key Technologies Guide — Review

## 1. Architecture Overview & Selection Framework

### 1.1 Architectural Pattern Decision Tree

1. **Q:** Complex relations, strict ACID, geospatial or JSON → ?
   A: PostgreSQL.

2. **Q:** Managed key-value, auto-scaling, single-digit ms → ?
   A: DynamoDB.

3. **Q:** Extreme write throughput, no single point of failure → ?
   A: Apache Cassandra.

4. **Q:** Stateful real-time stream processing, windowed aggregations → ?
   A: Apache Flink.

5. **Q:** Leader election, dynamic config, ephemeral state → ?
   A: Apache ZooKeeper.

### 1.2 Technology Master Comparison Matrix

6. **Q:** API Gateway key trade-off?
   A: Potential single point of failure and proxy latency.

7. **Q:** PostgreSQL default isolation and bottleneck?
   A: Read Committed; write throughput limited by synchronous WAL flush.

8. **Q:** DynamoDB default read consistency and trade-off?
   A: Eventual (strong optional); high cost at scale, restricted query flexibility.

9. **Q:** Cassandra bottleneck?
   A: Reads slower than writes.

10. **Q:** Redis consistency and bottleneck?
    A: Async replication (non-ACID); memory limit and data-loss window.

11. **Q:** Elasticsearch trade-off?
    A: High memory footprint; update/deletion overhead.

12. **Q:** Kafka delivery default and bottleneck?
    A: At-least-once (exactly-once with transactions); hot partitions from poor keys.

13. **Q:** Flink consistency and trade-off?
    A: Internal exactly-once (Chandy-Lamport); complexity and sink idempotency needs.

14. **Q:** ZooKeeper consistency and limits?
    A: Sequential (ZAB); low write throughput, ZNodes under 1MB.

## 2. API Gateway Layer

### 2.1 Request Lifecycle & Core Flow

15. **Q:** What is an API Gateway?
    A: Single entry point for client requests in microservices, abstracting backends.

16. **Q:** What are the six lifecycle stages?
    A: Validation, middleware, routing, protocol translation, response transformation, response caching.

17. **Q:** Why validate requests first?
    A: Reject malformed traffic early to avoid wasting backend resources.

18. **Q:** Name gateway middleware concerns.
    A: Auth, rate limiting, IP filtering, SSL termination, tracing, compression/CORS, size limits.

19. **Q:** What does SSL termination give?
    A: Offloads TLS handshakes from internal services.

20. **Q:** What is protocol translation?
    A: Converting client HTTP/JSON into internal gRPC and back.

21. **Q:** What responses should gateways cache?
    A: Non-user-specific, high-frequency endpoint responses.

### 2.3 Scaling Topology & Ecosystem Selection

22. **Q:** How do gateways scale?
    A: Stateless, horizontally behind L4/L7 load balancers.

23. **Q:** External LB vs gateway load balancing?
    A: LB routes to gateways; gateway client-side balances to backend instances.

24. **Q:** How are gateways globally distributed?
    A: Multi-region with GeoDNS routing.

25. **Q:** Kong vs Tyk?
    A: Kong: NGINX-based, Lua plugins; Tyk: native GraphQL, built-in analytics.

26. **Q:** When to omit an API Gateway?
    A: Simple monoliths or single client-server apps.

## 3. PostgreSQL

### 3.1 Relational Architecture & Normalization

27. **Q:** How is many-to-many modeled?
    A: Join table with composite primary key.

28. **Q:** When denormalize in Postgres?
    A: Selectively, e.g., like_count on posts to avoid aggregation JOINs.

### 3.2 Indexing Deep Dive

29. **Q:** What is GIN used for?
    A: Full-text search (tsvector) and JSONB containment (@>).

30. **Q:** What is GiST used for?
    A: PostGIS spatial types and distance queries (ST_DWithin).

31. **Q:** What does a covering (INCLUDE) index enable?
    A: Index-only scans bypassing heap lookups.

32. **Q:** What is a partial index?
    A: Indexes a row subset (e.g., status = 'active') to cut size and overhead.

### 3.3 Storage Engine & Write Path

33. **Q:** What is the Postgres write path?
    A: Dirty shared buffers, WAL fsync at commit, background writer flushes pages.

34. **Q:** How do indexes affect write latency?
    A: Every index adds WAL records and page updates.

35. **Q:** Postgres read and write throughput per core?
    A: ~50,000+ indexed reads/sec; ~5,000 inserts/sec (WAL-bound).

36. **Q:** When does Postgres performance drop?
    A: Working set exceeds RAM or tables exceed ~100M rows unpartitioned.

### 3.4 Concurrency Control, Isolation & Locking

37. **Q:** What does MVCC guarantee?
    A: Readers don't block writers; writers don't block readers.

38. **Q:** Read Committed allows which anomalies?
    A: Non-repeatable reads, phantoms, serialization anomalies.

39. **Q:** What does Postgres Repeatable Read prevent beyond SQL standard?
    A: Phantom reads.

40. **Q:** How does Postgres treat Read Uncommitted?
    A: Same as Read Committed due to MVCC.

41. **Q:** What does Serializable require of applications?
    A: Retries on serialization failures.

42. **Q:** When use SELECT ... FOR UPDATE?
    A: Read-modify-write races like bidding or inventory decrements.

43. **Q:** How does OCC work in Postgres?
    A: Version column; UPDATE WHERE version matches; retry if 0 rows.

### 3.5 Write Optimizations & Scaling

44. **Q:** Why batch inserts?
    A: Amortize WAL flush overhead.

45. **Q:** What is write offloading?
    A: Buffer non-critical writes in Kafka; flush in background batches.

46. **Q:** What does table partitioning give?
    A: Reduced index depth and isolated I/O (e.g., monthly ranges).

47. **Q:** What extension shards Postgres?
    A: Citus.

48. **Q:** Async vs sync replication?
    A: Async: fast, data-loss window; sync: zero loss, higher commit latency.

49. **Q:** Read replica caveat?
    A: Replication lag; must handle read-your-writes.

## 4. DynamoDB

### 4.1 Architecture & Data Model

50. **Q:** Max DynamoDB item size?
    A: 400KB.

51. **Q:** How is each partition replicated?
    A: Across 3 AZs (1 leader, 2 followers) with Multi-Paxos.

52. **Q:** When is a write acknowledged?
    A: Once a quorum (2 of 3) persists the WAL.

### 4.2 Primary Key Mechanics

53. **Q:** Partition key vs sort key?
    A: Partition key hashed for placement; sort key orders items in a B-tree.

54. **Q:** Why not use timestamps as sort keys?
    A: Collision risk under concurrency.

55. **Q:** Good monotonic sort key options?
    A: Per-partition counters, UUID v7, Snowflake IDs, ULIDs.

### 4.3 GSI vs LSI

56. **Q:** GSI vs LSI partition key?
    A: GSI can differ; LSI must match the base table.

57. **Q:** GSI vs LSI consistency?
    A: GSI eventual only; LSI eventual or strong.

58. **Q:** GSI vs LSI capacity?
    A: GSI dedicated RCU/WCU; LSI shares base table capacity.

59. **Q:** LSI size limit?
    A: 10 GB per partition key.

60. **Q:** When can GSIs vs LSIs be created?
    A: GSI anytime; LSI only at table creation.

61. **Q:** Max GSIs and LSIs per table?
    A: 20 GSIs; 5 LSIs.

### 4.4 Data Access Operations

62. **Q:** Query vs Scan?
    A: Query uses partition key efficiently; Scan reads everything—avoid in production.

63. **Q:** Does ProjectionExpression reduce RCUs?
    A: No; billing uses full item size.

### 4.5 Consistency, Capacity Units & Pricing

64. **Q:** Eventual vs strong read cost?
    A: 0.5 RCU vs 1.0 RCU per 4KB.

65. **Q:** Where are strong reads served?
    A: The partition leader; unsupported on GSIs.

66. **Q:** What is one WCU?
    A: One write per second for items up to 1KB.

67. **Q:** Per-partition throughput limits?
    A: 3,000 RCUs (12MB/s) and 1,000 WCUs (1MB/s).

68. **Q:** When do partitions split?
    A: Over 10GB or exceeding throughput limits.

69. **Q:** DynamoDB transaction limit?
    A: Up to 100 items, serializable isolation.

### 4.6 Advanced Features

70. **Q:** What is DAX?
    A: In-memory write/read-through cache with microsecond latency.

71. **Q:** DAX nuances?
    A: No strongly consistent reads cached; bypassing writes leave stale entries until TTL.

72. **Q:** What are DynamoDB Streams?
    A: Item-level CDC (INSERT, MODIFY, REMOVE) to Elasticsearch, Kinesis, Lambda.

## 5. Apache Cassandra

### 5.1 Wide-Column Data Model

73. **Q:** What is a keyspace?
    A: Top-level container defining replication strategy.

74. **Q:** How are write conflicts resolved?
    A: Last-Write-Wins by write timestamp.

### 5.2 Ring Topology, Partitioning & Gossip

75. **Q:** Why vnodes in Cassandra?
    A: Uniform distribution and heterogeneous hardware utilization.

76. **Q:** What is the gossip protocol?
    A: Peer-to-peer state exchange every second; no masters or SPOF.

77. **Q:** What are seed nodes for?
    A: Bootstrapping new nodes and preventing gossip isolation.

### 5.3 Replication & Consistency Levels

78. **Q:** NetworkTopologyStrategy vs SimpleStrategy?
    A: Rack/DC-aware replicas vs clockwise single-DC test strategy.

79. **Q:** What does QUORUM require?
    A: Majority response, N/2 + 1.

80. **Q:** When are reads strongly consistent?
    A: When R + W > N.

### 5.4 Storage Engine (LSM-Tree)

81. **Q:** Cassandra write path?
    A: Commit log, memtable, flush to immutable SSTable.

82. **Q:** Cassandra read path?
    A: Memtable, Bloom filter check, SSTable index, read SSTables.

83. **Q:** What does compaction remove?
    A: Superseded updates and purged tombstones.

### 5.5 Fault Tolerance Mechanisms

84. **Q:** What is the Phi Accrual failure detector?
    A: Probabilistic threshold distinguishing crashes from transient spikes.

85. **Q:** What is hinted handoff?
    A: Coordinator stores hints for offline replicas and replays on recovery.

86. **Q:** What is read repair?
    A: Coordinator writes newest LWW state back to stale replicas.

### 5.6 Data Modeling Case Studies

87. **Q:** Why did Discord's first schema fail?
    A: (channel_id, message_id) made busy channels' partitions grow indefinitely.

88. **Q:** How did Discord fix it?
    A: Added a 10-day bucket to the partition key.

89. **Q:** Ticketmaster seat schema?
    A: PRIMARY KEY ((event_id, section_id), seat_id) plus denormalized section summary.

## 6. Redis

### 6.1 Core Architecture & Persistence

90. **Q:** Why is Redis single-threaded?
    A: Eliminates mutex overhead; I/O multiplexing handles connections.

91. **Q:** RDB vs AOF?
    A: RDB snapshots lose data since last snapshot; AOF logs every write.

92. **Q:** AOF fsync options?
    A: always, everysec (default, ≤1s loss), or no.

93. **Q:** What is MemoryDB?
    A: AWS managed Redis alternative with full disk-backed WAL durability.

### 6.2 Topologies & Cluster Sharding

94. **Q:** How does Redis Cluster shard?
    A: 16,384 slots via CRC16(key) % 16384.

95. **Q:** What is a MOVED error?
    A: Redirect telling the client to update its slot map.

96. **Q:** What are hash tags?
    A: {…} hashes only the inner string, co-locating keys for multi-key ops.

### 6.3 Data Structures & Patterns

97. **Q:** How does allkeys-lru work?
    A: Approximates LRU via key sampling.

98. **Q:** Redis hot key mitigations?
    A: Client-side cache, key replication with random reads, replica reads.

99. **Q:** How is a Redis lock acquired?
    A: SET lock_key client_token NX EX 30.

100. **Q:** Why release via Lua?
     A: Avoid releasing another client's lock after expiry.

101. **Q:** Redis lock caveat?
     A: Async replication can grant duplicate locks; use fencing or ZooKeeper/etcd.

102. **Q:** Leaderboard complexity?
     A: Sorted sets, O(log N).

103. **Q:** Fixed-window rate limit in Redis?
     A: INCR; EXPIRE on first; wrap in Lua for atomicity.

104. **Q:** Sliding-window rate limit in Redis?
     A: Sorted set: ZREMRANGEBYSCORE, ZCARD, ZADD.

105. **Q:** GEOSEARCH complexity?
     A: O(N + log M).

106. **Q:** How are crashed workers' Stream tasks reclaimed?
     A: XCLAIM or XAUTOCLAIM.

107. **Q:** Pub/Sub delivery guarantee?
     A: Ephemeral, at-most-once.

108. **Q:** What is sharded Pub/Sub?
     A: SPUBLISH/SSUBSCRIBE route channels to slot owner nodes (Redis 7+).

109. **Q:** Native vs homegrown pub/sub?
     A: Native: 2 hops; homegrown: 3 hops plus manual connections and heartbeats.

## 7. Elasticsearch

### 7.1 Core Abstractions & Mappings

110. **Q:** keyword vs text fields?
     A: keyword: exact match, sort, aggregate; text: analyzed for relevance search.

### 7.2 REST API & Query DSL

111. **Q:** How does Elasticsearch do OCC?
     A: _version or if_seq_no / if_primary_term.

112. **Q:** What does a bool query combine?
     A: must, filter, range, and nested scopes.

### 7.3 Relevance Scoring & Pagination

113. **Q:** What scoring does Elasticsearch use?
     A: BM25, an evolution of TF-IDF.

114. **Q:** Why does from/size fail deep?
     A: Over 10,000 docs, O(N) heap sorting across shards.

115. **Q:** What is search_after?
     A: Stateless deep pagination using last doc's sort values.

116. **Q:** What does PIT add?
     A: Frozen snapshot so pagination stays consistent during indexing.

### 7.4 Cluster Node Roles

117. **Q:** Master vs data vs coordinating nodes?
     A: Cluster management; shard storage/queries; fan-out and merge results.

118. **Q:** What does an ingest node do?
     A: Preprocessing pipelines before indexing.

### 7.5 Lucene Storage Engine

119. **Q:** What is a shard?
     A: A 1:1 Lucene index of immutable segments.

120. **Q:** Why immutable segments?
     A: Lock-free reads, efficient page caching, high compression.

121. **Q:** How are deletes and updates handled?
     A: Soft delete via .del bitset; update = soft delete + new segment insert.

122. **Q:** Inverted index vs doc values?
     A: Term → doc IDs for search; doc ID → value columnar for sort/aggregations.

## 8. Apache Kafka

### 8.1 Core Concepts

123. **Q:** What is a partition?
     A: Ordered, immutable, append-only log with sequential offsets.

124. **Q:** Kafka message structure?
     A: Key, value, timestamp, headers.

### 8.2 Partition Routing & Consumer Groups

125. **Q:** How are keyed messages routed?
     A: murmur2(key) % num_partitions, preserving per-key order.

126. **Q:** What is the sticky partitioner?
     A: Without keys, batches to one partition until full, then rotates.

127. **Q:** Consumer group rule?
     A: Each partition assigned to exactly one consumer in the group.

128. **Q:** How to scale consumer parallelism?
     A: Add partitions.

129. **Q:** Why a pull model?
     A: Consumers pace themselves; fast producers can't overwhelm them.

### 8.3 Replication & Durability

130. **Q:** What happens when a leader fails?
     A: Controller promotes an ISR follower.

131. **Q:** acks=0 vs 1 vs all?
     A: No wait (risky); leader write; all ISR confirm (max durability).

### 8.5 Production Guidelines & Failure Recovery

132. **Q:** Default max message size?
     A: 1MB (message.max.bytes).

133. **Q:** How to handle large payloads?
     A: Store blobs in S3; send URL pointers in Kafka.

134. **Q:** Hot partition mitigations?
     A: No key, random salting, compound keys, producer back-pressure.

135. **Q:** What does an idempotent producer prevent?
     A: Duplicate writes on retry.

136. **Q:** How are poison messages handled?
     A: Retry topic, then DLQ after N failures.

## 9. Apache Flink

### 9.1 Core Concepts & Operators

137. **Q:** What is a Flink dataflow graph?
     A: DAG of operators connected by streams.

### 9.2 State Backends

138. **Q:** Memory vs FS vs RocksDB backends?
     A: Heap (fast, RAM-limited); memory with checkpoints to S3/HDFS; RocksDB disk for TB-scale.

### 9.3 Watermarks & Event-Time

139. **Q:** Processing time vs event time?
     A: Machine clock vs timestamp embedded at the source.

140. **Q:** What is a watermark?
     A: Signal that all events with timestamps ≤ W have been processed.

141. **Q:** Bounded out-of-orderness vs allowed lateness?
     A: Grace before closing window vs extra grace before drop/side output.

### 9.4 Windowing Mechanisms

142. **Q:** Tumbling vs sliding windows?
     A: Fixed non-overlapping vs fixed overlapping.

143. **Q:** What is a session window?
     A: Dynamic window defined by an inactivity gap.

### 9.6 Architecture & Chandy-Lamport Checkpointing

144. **Q:** JobManager vs TaskManager?
     A: Coordinator and checkpoint manager vs workers with task slots.

145. **Q:** How does Chandy-Lamport checkpointing work?
     A: Barriers flow; operators snapshot when all inputs' barriers arrive.

146. **Q:** Flink recovery steps?
     A: Pause, load latest checkpoint, reassign tasks, restore state, rewind source offsets.

## 10. Apache ZooKeeper

### 10.1 The Coordination Challenge

147. **Q:** Why not coordinate via a DB or broadcasts?
     A: DB is SPOF/bottleneck; broadcasts cause N² connections.

### 10.2 ZNodes

148. **Q:** Persistent vs ephemeral ZNode?
     A: Persistent until deleted; ephemeral deleted when session ends.

149. **Q:** What is a sequential ZNode?
     A: Gets an auto-incremented 10-digit suffix.

### 10.3 Ensemble Roles & Quorum

150. **Q:** Typical ensemble size?
     A: 3, 5, or 7 nodes.

151. **Q:** Leader vs followers?
     A: Leader handles writes; followers serve reads and vote.

152. **Q:** Failures tolerated by 5 servers?
     A: Up to 2.

### 10.4 Watches & Sessions

153. **Q:** What are watches?
     A: One-time triggers notifying clients when ZNodes change.

154. **Q:** Typical session timeout?
     A: 10–30 seconds.

### 10.5 Coordination Patterns

155. **Q:** How does leader election work?
     A: Lowest sequential ephemeral node wins; each watches its predecessor.

156. **Q:** Why watch only the predecessor?
     A: Avoids thundering herd notifications.

157. **Q:** How does the ZooKeeper lock work?
     A: Lowest sequential node holds lock; others watch next lower node.

### 10.6 ZAB Protocol

158. **Q:** ZAB phases?
     A: Elect leader with highest zxid; atomic broadcast via two-phase commit.

159. **Q:** ZooKeeper guarantees?
     A: Sequential consistency, atomicity, single system image, durability.

### 10.7 Modern Context

160. **Q:** Why did Kafka move to KRaft?
     A: Remove ZooKeeper complexity and scale partitions beyond its memory limits.

161. **Q:** ZooKeeper alternatives?
     A: etcd (Raft, Kubernetes) and Consul.

162. **Q:** What is smart routing?
     A: Gateway routes viewers to collocated chat servers using ZooKeeper state.

**Takeaway:** Postgres by default, DynamoDB/Cassandra for scale-out keys and writes, Redis for speed, Elasticsearch for search, Kafka for logs, Flink for stateful streams, ZooKeeper for coordination—know each one's consistency model and bottleneck.
