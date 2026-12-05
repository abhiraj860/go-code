# Distributed System Design Patterns Reference Guide - Review

## 1. Dealing with Contention & Concurrency Control

### 1.1 The Race Condition & Lost Update Problem

1. What drives write contention?  
   The non-atomic read-modify-write cycle.

2. What is a lost update?  
   A write silently overwrites another without seeing the intermediate change.

3. What happens selling the last seat naively?  
   Both read 1, both charge; counter hits −1, seat double-sold.

### 1.2 Conditional Writes & Atomic Compare-and-Set

4. What is the first defense against lost updates?  
   Collapse read-modify-write into one conditional UPDATE ... WHERE predicate.

5. Why does a conditional UPDATE work?  
   DB serializes row updates; the loser's predicate fails, updating zero rows.

6. DynamoDB's conditional write?  
   ConditionExpression (e.g., attribute_exists, version = :expected).

7. Redis conditional writes?  
   SET NX, or HSET within WATCH/MULTI/EXEC.

8. Cassandra conditional writes?  
   Lightweight Transactions with IF clauses backed by Paxos.

9. HTTP conditional writes?  
   If-Match ETag header; failure returns 412 Precondition Failed.

> **Key takeaway:** Contention comes from non-atomic read-modify-write causing lost updates (double-sold last seat); the first fix is a single conditional write (UPDATE ... WHERE, DynamoDB ConditionExpression, Redis SET NX/WATCH, Cassandra LWT, HTTP If-Match/412).

### 1.3 Transactional Guards & Multi-Write Dependencies

10. Does a zero-row UPDATE abort a transaction?  
    No; it succeeds with zero rows, so an unconditional INSERT orphans a ticket.

11. How to enforce the dependency?  
    Check row count and ROLLBACK, or chain via CTE with RETURNING.

### 1.4 Resource-Level vs Counter Guards

12. Why are counter guards insufficient?  
    Counts stay correct but two buyers can get the same seat.

13. What's the fix?  
    Guard the individual resource row (seat_number AND status = 'available').

### 1.5 Pessimistic Locking

14. When is pessimistic locking needed?  
    Logic needs multi-row in-memory checks (e.g., contiguous seats) not expressible as a predicate.

15. What does FOR UPDATE do?  
    Exclusive row locks; others block until COMMIT or ROLLBACK.

> **Key takeaway:** A zero-row UPDATE doesn't abort the transaction, so check row counts or chain with RETURNING; guard the specific resource row, not just a counter; use SELECT FOR UPDATE only when the check can't be a predicate.

### 1.6 Optimistic Concurrency Control (OCC)

16. Pessimistic locking downsides?  
    Blocks throughput, deepens queues, risks deadlocks.

17. What does OCC assume?  
    Write collisions are infrequent.

18. How does OCC detect conflict?  
    UPDATE WHERE version = read; zero rows means retry.

19. Safest version token?  
    Dedicated integer counter.

20. Risk of timestamp version tokens?  
    Two writes within one clock tick collide.

21. What is the ABA problem?  
    Value changes A→B→A, so a value check passes despite changes.

22. Which values are immune to ABA?  
    Monotonic ones, like strictly increasing auction bids.

> **Key takeaway:** Pessimistic locks hurt throughput and risk deadlocks; OCC assumes rare conflicts and retries on version mismatch, using an integer version (timestamps collide) and beware ABA unless values are monotonic.

### 1.7 Isolation Levels & Write Skew

23. What is write skew?  
    Transactions modify disjoint rows, jointly violating a multi-row invariant.

24. Why don't locks or versions stop write skew?  
    No single row conflicts.

25. What does READ COMMITTED prevent and allow?  
    Prevents dirty reads; allows non-repeatable reads and write skew.

26. Default isolation in Postgres/Oracle/SQL Server vs MySQL?  
    READ COMMITTED vs REPEATABLE READ (InnoDB).

27. REPEATABLE READ vulnerabilities?  
    Phantom reads and write skew in standard implementations.

28. What does SERIALIZABLE guarantee?  
    Outcomes identical to sequential execution.

29. How does SERIALIZABLE stop write skew?  
    Tracks SIREAD dependencies; aborts one transaction for retry.

> **Key takeaway:** Write skew breaks multi-row invariants without any row conflict, so locks and versions miss it; know isolation levels (Postgres defaults to READ COMMITTED, MySQL to REPEATABLE READ) and that only SERIALIZABLE (SIREAD tracking, abort and retry) prevents it.

### 1.8 Distributed Locks & Lease Stores

30. Why not hold a DB transaction for a 10-minute checkout?  
    Exhausts connection pools and pins storage resources.

31. Redis lease command?  
    SET lock_key client_uuid NX PX 60000.

32. Redis lease weakness?  
    GC pause past TTL releases the lock, causing dual execution.

33. What is a DB lease column?  
    reserved_by/reserved_until with expiry in the UPDATE predicate.

34. ZooKeeper/etcd lease advantage?  
    Session expiry deletes ephemeral nodes; strict safety across partitions.

### 1.9 Contention Pattern Decision Framework

35. When to avoid OCC?  
    High write contention causing perpetual retries.

36. When to avoid SERIALIZABLE?  
    High-throughput write paths, due to high abort rates.

37. When to avoid distributed locks?  
    Short single-database operations.

38. How does Uber prevent double dispatch?  
    Driver status pending_request with 10-second expiration.

39. How are multi-resource deadlocks prevented?  
    Globally ordered locking-sort resources by key before locking.

40. How is a hot single item serialized?  
    Route updates to a single-partition queue with one dedicated worker.

> **Key takeaway:** Long holds need leases not DB transactions: Redis SET NX PX (unsafe under GC pauses), DB reserved_until columns, or ZooKeeper/etcd ephemeral nodes; avoid OCC under high contention, SERIALIZABLE on hot write paths and distributed locks for single-DB work; order locks globally and serialize hot items through one queue worker.

## 2. Scaling Writes

### 2.1 Hardware & Vertical Scaling

41. Bandwidth for 5,000 writes/sec at 2 KB?  
    10 MB/sec.

42. NVMe random write IOPS?  
    50,000 to 100,000.

### 2.2 Write-Optimized Database Engines

43. B-tree write limit on standard disks?  
    ~1,000 writes/second due to random seeks.

44. LSM write throughput per node?  
    10,000+ writes/second.

45. LSM read downside?  
    Queries merge across multiple SSTables.

46. Columnar analytics stores?  
    ClickHouse and Pinot batch and compress column-wise.

47. What does synchronous_commit = off do?  
    Batches WAL flushes, trading crash durability for throughput.

48. Bulk ingestion tuning?  
    Drop secondary indexes and FKs; rebuild afterwards.

> **Key takeaway:** Do the write math (5k × 2KB = 10MB/s), know B-tree (~1k writes/s on disks) vs LSM (10k+/node, slower reads) vs columnar stores, and tune bulk ingestion via synchronous_commit off or dropping indexes temporarily.

### 2.3 Horizontal Sharding & Partition Keys

49. Why is Country a poor partition key?  
    China/US shards saturate while others idle.

50. Optimal partition key?  
    Hash of a high-cardinality ID (UserID/UUID).

### 2.4 Vertical Partitioning

51. What is vertical partitioning?  
    Splitting columns into separate stores by access and modification pattern.

52. Why split posts table?  
    Frequent like_count updates lock rows, slowing content reads.

53. How is posts split?  
    Content (relational/S3), metrics (Redis counters), analytics (ClickHouse).

### 2.5 Write Queues & Load Shedding

54. Write queue trade-off?  
    Smooths bursts but adds eventual consistency; can't fix steady-state deficits.

55. What is load shedding?  
    Deliberately dropping low-priority writes to protect availability.

56. Location tracking shedding example?  
    Drop updates within 15 seconds of a prior one.

> **Key takeaway:** Partition by hashed high-cardinality ids not country, split columns vertically by access pattern (content, counters, analytics), use write queues for bursts (not steady deficits), and shed low-priority writes to protect availability.

### 2.6 Batching & Hierarchical Aggregation

57. How does intermediate aggregation cut writes?  
    100 likes per minute become one +100 UPDATE-99% fewer writes.

58. Redis disk flush interval? (conflict)  
    Text says every 100ms, while naming appendfsync everysec.

59. What problem does hierarchical aggregation solve?  
    All-to-all fan-out for millions of live viewers.

60. Hierarchical aggregation flow?  
    Write processors (1s windows) → root processor → broadcast nodes.

### 2.7 Edge Cases

61. Zero-downtime resharding steps?  
    Dual-write, backfill, verify, switch reads, disable old writes.

62. What is hot-key splitting?  
    Random writes across k sub-keys; reads sum all k.

63. Hot-key splitting trade-off?  
    Read cost grows by factor k.

> **Key takeaway:** Batch writes through intermediate or hierarchical aggregation, reshard with dual-write, backfill, verify and switch, and split hot keys into k sub-keys at k-times read cost.

## 3. Scaling Reads

### 3.1 Read-to-Write Ratios

64. Typical read-to-write ratios?  
    10:1 to 100:1+.

65. Core read scaling rule?  
    Avoid disk reads or complex joins for repeated identical requests.

### 3.2 In-Database Read Optimization

66. Full scan vs B-tree complexity?  
    O(N) vs O(log N).

67. Can (status, created_at) serve created_at-only queries?  
    No.

68. What are materialized views?  
    Precomputed query results refreshed periodically in background.

### 3.3 Horizontal Database Scaling

69. When does one DB node hit capacity?  
    Around 50,000–100,000 QPS.

70. Async vs sync replicas?  
    Async: low write latency, replication lag; sync: consistent, slower writes.

71. Functional vs geographic sharding?  
    Split by domain vs route to regional clusters near users.

> **Key takeaway:** Reads are 10-100x writes: avoid repeated disk reads and joins with proper (leftmost-prefix) indexes and materialized views; a node tops out around 50-100k QPS, so add async or sync replicas and functional or geographic sharding.

### 3.4 Application Caching & Invalidation

72. TTL invalidation trade-off?  
    Simple but stale until expiry.

73. Write-through invalidation trade-off?  
    Strong consistency but added write latency.

74. Write-behind invalidation?  
    Async workers invalidate from events; brief staleness, fast writes.

75. What is cache key versioning?  
    Version in key (user:123:v42); updates bump version, old keys expire.

### 3.5 CDN & Edge Caching

76. CDN latency example?  
    Tokyo–Virginia from 200ms to <10ms.

77. What shouldn't be CDN-cached?  
    Private user-specific data like carts-near-zero hit rate.

> **Key takeaway:** Pick cache invalidation by trade-off (TTL, write-through, event-driven write-behind, versioned keys), and use CDNs for shared content (200ms to <10ms) but never for private per-user data.

### 3.6 Read Failure Modes

78. What is request coalescing?  
    Collapse concurrent same-key reads on a server into one backend request.

79. What is XFetch?  
    Probabilistic early background refresh, more likely nearer TTL.

80. Other stampede mitigation?  
    Background periodic refresh so hot keys never expire.

## 4. Real-time Updates & Event Streaming

### 4.1 The Two Hops

81. What are the two real-time hops?  
    Client↔endpoint protocol, and server-side event distribution to that endpoint.

### 4.2 Networking Foundations

82. IP delivery guarantees?  
    Best-effort; no delivery or ordering guarantee.

83. TCP handshake and teardown?  
    3-way SYN/SYN-ACK/ACK; 4-way FIN/ACK/FIN/ACK.

84. Why L4 LBs for WebSockets?  
    Preserve long-lived TCP sockets natively.

85. L7 LB WebSocket caveat?  
    Terminates TCP; needs explicit upgrade support.

> **Key takeaway:** Stop stampedes with request coalescing, XFetch early refresh or background refresh; real-time systems have two hops (client protocol and server-side distribution); know TCP handshakes and that L4 LBs suit WebSockets while L7 needs upgrade support.

### 4.3 Client-Server Protocols

86. Simple polling trade-off?  
    Stateless and simple; wastes bandwidth, latency bounded by interval.

87. How does keep-alive help polling?  
    Reuses TCP connection if longer than polling interval.

88. Long polling timeout?  
    Typically 15–30 seconds.

89. Long polling latency penalty?  
    Back-to-back updates 10ms apart over 100ms RTT delay up to 290ms.

90. How does SSE work?  
    Persistent one-way HTTP, chunked text/event-stream.

91. SSE client features?  
    EventSource auto-reconnect and Last-Event-ID backfill.

92. How does a WebSocket start?  
    HTTP handshake with Upgrade: websocket.

93. WebRTC infrastructure?  
    Signaling server, STUN for public IP, TURN relay for symmetric NAT.

> **Key takeaway:** Polling is simple but wasteful, long polling (15-30s) adds latency for bursts, SSE is one-way with auto-reconnect and Last-Event-ID, WebSockets upgrade from HTTP, and WebRTC needs signaling plus STUN/TURN.

### 4.4 Server-Side Propagation (Hop 2)

94. Consistent hashing push trade-off?  
    Predictable owner node; scaling requires rebalancing socket leases.

95. Pub/sub push advantage?  
    Stateless endpoints, load-balanced by least connections.

### 4.5 Edge Cases

96. How are zombie connections detected?  
    Ping/pong heartbeats every 10–30 seconds.

97. How are missed messages replayed?  
    Client sends last sequence; server replays from Redis Stream buffer.

98. How is ordering guaranteed?  
    Partition streams by entity ID (e.g., RoomID).

## 5. Multi-Step Processes, Sagas & Durable Execution

### 5.1 The Multi-Step Challenge

99. Why can't a DB transaction span services?  
    External APIs don't join local locks; long distributed locks cause queueing.

> **Key takeaway:** Route pushes by consistent hashing (predictable owner, rebalancing pain) or pub/sub (stateless endpoints); detect zombies with heartbeats, replay from a stream buffer by sequence, order by partitioning on entity id; DB transactions can't span services.

### 5.2 Primitive Approaches & Failures

100. In-memory orchestration failure modes?  
     Progress lost on restart; webhooks hit servers lacking context.

### 5.3 The Saga Pattern

101. What is a saga?  
     Local transactions T_i each paired with compensating action C_i.

102. Choreography trade-off?  
     Loosely coupled via events, but no single visibility point.

103. What is orchestration?  
     A coordinator holds state and directs forward or compensating steps.

### 5.4 Durable Execution Engines

104. What do Temporal/Cadence do?  
     Persist every workflow transition so execution survives crashes and deploys.

105. Workflow code rule?  
     Must be 100% deterministic-no network calls, randomness, or clock reads.

106. Activity rule?  
     Must be idempotent, since the engine may retry.

107. How does history replay work?  
     Re-run workflow; activities return recorded results from History DB.

> **Key takeaway:** Sagas pair each local step with a compensation, via choreography (loose, low visibility) or orchestration; durable engines like Temporal persist every transition, requiring deterministic workflow code and idempotent activities with history replay.

### 5.5 Managed Declarative Workflows

108. Temporal vs Step Functions?  
     Temporal code-driven, expressive; Step Functions managed, visual, AWS-integrated.

109. Step Functions limits?  
     256 KB state payload; 1-year max duration.

110. Is Airflow suited for transaction sagas?  
     No; it's for scheduled batch ETL.

### 5.6 Advanced Workflow Operations

111. What does patched() do?  
     Versions workflow logic so in-flight runs replay legacy paths.

112. What is Continue-As-New?  
     Restart workflow with current state to reset history depth.

113. What is two-phase activity idempotency?  
     Record IN_PROGRESS, call API, mark COMPLETED; skip if completed.

> **Key takeaway:** Temporal is code-driven vs managed Step Functions (256KB state, 1-year limit), Airflow is for batch ETL; version in-flight workflows with patched(), reset history with Continue-As-New, and make activities idempotent with IN_PROGRESS/COMPLETED records.

## 6. Handling Large Blobs & Object Storage

### 6.1 The Data Transfer Bottleneck

114. Why not proxy large uploads through app servers?  
     Wastes CPU/memory, saturates network, locks worker threads.

115. Why not store blobs in a database?  
     Degrades IOPS, inflates backups, slows replication.

116. Object storage durability?  
     11 nines (99.999999999%).

### 6.2 Presigned URLs

117. Does generating a presigned URL call the cloud?  
     No; HMAC-SHA256 signing in server memory.

118. What constraints can presigned policies enforce?  
     content-length-range and content-type.

119. S3 presigned vs CDN signed URLs?  
     S3 uses shared secrets at storage; CloudFront validates via public key at edges.

> **Key takeaway:** Never proxy large uploads or store blobs in a DB; object storage gives 11 nines; presigned URLs are signed locally with HMAC and can enforce size and type, while CDN signed URLs validate at the edge with public keys.

### 6.3 Resumable & Chunked Upload/Download

120. Multipart upload flow?  
     Get UploadID, parallel 5MB+ chunks with ETags, CompleteMultipartUpload.

121. How are abandoned multipart uploads handled?  
     Lifecycle rules purge after 24–48 hours.

122. How do resumable downloads work?  
     HTTP Range headers; 206 Partial Content.

### 6.4 State Synchronization

123. How does metadata sync with S3?  
     Pending row, S3 event to SQS, worker marks completed.

124. How are missed events caught?  
     Cron reconciles records pending over 1 hour against S3.

### 6.5 Security & Quarantine

125. What is a quarantine bucket?  
     Isolated upload target scanned (clamAV) before copying to production.

126. Why server-generated storage keys?  
     Prevent path traversal and overwrite exploits.

> **Key takeaway:** Multipart uploads use upload ids and ETags with lifecycle cleanup of abandoned parts, Range requests resume downloads, S3 events update pending metadata with a reconciliation cron, uploads pass through a quarantine scan, and storage keys are server-generated.

## 7. Managing Long-Running Tasks

### 7.1 Two-Phase Async Request Flow

127. Why not run long tasks synchronously?  
     LB timeouts (30–60s) and poor UX.

128. Two-phase flow?  
     Create pending job, return 202 with JobID; workers process asynchronously.

### 7.2 Infrastructure Selection

129. Kafka for jobs?  
     Replayable, ordered partitions, high throughput; high-scale default.

130. SQS payload limit and workaround?  
     256 KB; pass only job_id.

131. BullMQ risk?  
     Memory-first; job loss on crash without persistence.

132. Dedicated workers vs Lambda?  
     Dedicated for >15 min or GPU; Lambda scales to zero with 15-min limit and cold starts.

> **Key takeaway:** Long tasks go async: create a pending job and return 202 with a JobID; Kafka is the high-scale default, SQS needs only job_id (256KB limit), BullMQ risks loss, and choose dedicated workers vs Lambda by duration and GPU needs.

### 7.3 Decision Triggers

133. When go async?  
     When operations take more than ~5 seconds.

### 7.4 Failure Modes & Operations

134. How are worker crashes detected?  
     Heartbeats every 10–30s or SQS visibility timeout.

135. What is a redrive policy?  
     After 3–5 failures, route poison messages to a DLQ.

136. How are duplicate job submissions prevented?  
     Idempotency key returning existing job ID.

137. How is queue overload handled?  
     Depth thresholds trigger 503 with Retry-After.

138. What causes head-of-line blocking?  
     Mixing short and long jobs; use separate fast/slow queues and pools.

> **Key takeaway:** Go async above ~5 seconds, detect crashed workers with heartbeats or visibility timeouts, redrive poison messages to a DLQ, dedupe submissions with idempotency keys, return 503 when queues overflow, and split fast vs slow queues against head-of-line blocking.

## 8. Decision Frameworks

### 8.1 Master Trade-Off Matrix

139. Conditional write failure mode?  
     Unchecked 0-row writes creating orphaned child rows.

140. Distributed lock failure modes?  
     Lease expiry overlap and stale lock overwrites.

141. SSE weaknesses?  
     One-way only; per-domain connection limits; proxy buffering.

142. Presigned URL weakness?  
     Eventual consistency between DB and S3; orphaned files.

### 8.2 Decision Trees

143. Multi-row read-decide-write, high contention → ?  
     Pessimistic locking.

144. Same, low contention → ?  
     OCC with version column.

145. Invariant across disjoint rows → ?  
     SERIALIZABLE, or materialize invariant onto a shared row.

146. Disk seek bottleneck → ?  
     Write-optimized LSM engine.

147. Bidirectional high-frequency client → ?  
     WebSockets with L4 LB and pub/sub endpoints.

148. Files over 50 MB → ?  
     Add multipart chunked upload.

149. Shared frequently accessed downloads → ?  
     CDN signed URLs plus range requests.

> **Key takeaway:** Know each pattern's failure modes and the decision map: pessimistic locks for hot multi-row decisions, OCC for low contention, SERIALIZABLE or a shared row for cross-row invariants, LSM for seek-bound writes, WebSockets with L4 + pub/sub for bidirectional, multipart above 50MB, CDN signed URLs with ranges for shared downloads.

**Takeaway:** Match contention to conditional writes, locks, OCC, serializable, or leases; scale writes by engine, sharding, queues, and aggregation; scale reads by indexes, replicas, caches, and coalescing; use sagas, presigned URLs, and async jobs for multi-step, large, and long work.
