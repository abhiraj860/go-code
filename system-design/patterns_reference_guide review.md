# Distributed System Design Patterns Reference Guide — Review

## 1. Dealing with Contention & Concurrency Control

### 1.1 The Race Condition & Lost Update Problem

1. **Q:** What drives write contention?
   A: The non-atomic read-modify-write cycle.

2. **Q:** What is a lost update?
   A: A write silently overwrites another without seeing the intermediate change.

3. **Q:** What happens selling the last seat naively?
   A: Both read 1, both charge; counter hits −1, seat double-sold.

### 1.2 Conditional Writes & Atomic Compare-and-Set

4. **Q:** What is the first defense against lost updates?
   A: Collapse read-modify-write into one conditional UPDATE ... WHERE predicate.

5. **Q:** Why does a conditional UPDATE work?
   A: DB serializes row updates; the loser's predicate fails, updating zero rows.

6. **Q:** DynamoDB's conditional write?
   A: ConditionExpression (e.g., attribute_exists, version = :expected).

7. **Q:** Redis conditional writes?
   A: SET NX, or HSET within WATCH/MULTI/EXEC.

8. **Q:** Cassandra conditional writes?
   A: Lightweight Transactions with IF clauses backed by Paxos.

9. **Q:** HTTP conditional writes?
   A: If-Match ETag header; failure returns 412 Precondition Failed.

### 1.3 Transactional Guards & Multi-Write Dependencies

10. **Q:** Does a zero-row UPDATE abort a transaction?
    A: No; it succeeds with zero rows, so an unconditional INSERT orphans a ticket.

11. **Q:** How to enforce the dependency?
    A: Check row count and ROLLBACK, or chain via CTE with RETURNING.

### 1.4 Resource-Level vs Counter Guards

12. **Q:** Why are counter guards insufficient?
    A: Counts stay correct but two buyers can get the same seat.

13. **Q:** What's the fix?
    A: Guard the individual resource row (seat_number AND status = 'available').

### 1.5 Pessimistic Locking

14. **Q:** When is pessimistic locking needed?
    A: Logic needs multi-row in-memory checks (e.g., contiguous seats) not expressible as a predicate.

15. **Q:** What does FOR UPDATE do?
    A: Exclusive row locks; others block until COMMIT or ROLLBACK.

### 1.6 Optimistic Concurrency Control (OCC)

16. **Q:** Pessimistic locking downsides?
    A: Blocks throughput, deepens queues, risks deadlocks.

17. **Q:** What does OCC assume?
    A: Write collisions are infrequent.

18. **Q:** How does OCC detect conflict?
    A: UPDATE WHERE version = read; zero rows means retry.

19. **Q:** Safest version token?
    A: Dedicated integer counter.

20. **Q:** Risk of timestamp version tokens?
    A: Two writes within one clock tick collide.

21. **Q:** What is the ABA problem?
    A: Value changes A→B→A, so a value check passes despite changes.

22. **Q:** Which values are immune to ABA?
    A: Monotonic ones, like strictly increasing auction bids.

### 1.7 Isolation Levels & Write Skew

23. **Q:** What is write skew?
    A: Transactions modify disjoint rows, jointly violating a multi-row invariant.

24. **Q:** Why don't locks or versions stop write skew?
    A: No single row conflicts.

25. **Q:** What does READ COMMITTED prevent and allow?
    A: Prevents dirty reads; allows non-repeatable reads and write skew.

26. **Q:** Default isolation in Postgres/Oracle/SQL Server vs MySQL?
    A: READ COMMITTED vs REPEATABLE READ (InnoDB).

27. **Q:** REPEATABLE READ vulnerabilities?
    A: Phantom reads and write skew in standard implementations.

28. **Q:** What does SERIALIZABLE guarantee?
    A: Outcomes identical to sequential execution.

29. **Q:** How does SERIALIZABLE stop write skew?
    A: Tracks SIREAD dependencies; aborts one transaction for retry.

### 1.8 Distributed Locks & Lease Stores

30. **Q:** Why not hold a DB transaction for a 10-minute checkout?
    A: Exhausts connection pools and pins storage resources.

31. **Q:** Redis lease command?
    A: SET lock_key client_uuid NX PX 60000.

32. **Q:** Redis lease weakness?
    A: GC pause past TTL releases the lock, causing dual execution.

33. **Q:** What is a DB lease column?
    A: reserved_by/reserved_until with expiry in the UPDATE predicate.

34. **Q:** ZooKeeper/etcd lease advantage?
    A: Session expiry deletes ephemeral nodes; strict safety across partitions.

### 1.9 Contention Pattern Decision Framework

35. **Q:** When to avoid OCC?
    A: High write contention causing perpetual retries.

36. **Q:** When to avoid SERIALIZABLE?
    A: High-throughput write paths, due to high abort rates.

37. **Q:** When to avoid distributed locks?
    A: Short single-database operations.

38. **Q:** How does Uber prevent double dispatch?
    A: Driver status pending_request with 10-second expiration.

39. **Q:** How are multi-resource deadlocks prevented?
    A: Globally ordered locking—sort resources by key before locking.

40. **Q:** How is a hot single item serialized?
    A: Route updates to a single-partition queue with one dedicated worker.

## 2. Scaling Writes

### 2.1 Hardware & Vertical Scaling

41. **Q:** Bandwidth for 5,000 writes/sec at 2 KB?
    A: 10 MB/sec.

42. **Q:** NVMe random write IOPS?
    A: 50,000 to 100,000.

### 2.2 Write-Optimized Database Engines

43. **Q:** B-tree write limit on standard disks?
    A: ~1,000 writes/second due to random seeks.

44. **Q:** LSM write throughput per node?
    A: 10,000+ writes/second.

45. **Q:** LSM read downside?
    A: Queries merge across multiple SSTables.

46. **Q:** Columnar analytics stores?
    A: ClickHouse and Pinot batch and compress column-wise.

47. **Q:** What does synchronous_commit = off do?
    A: Batches WAL flushes, trading crash durability for throughput.

48. **Q:** Bulk ingestion tuning?
    A: Drop secondary indexes and FKs; rebuild afterwards.

### 2.3 Horizontal Sharding & Partition Keys

49. **Q:** Why is Country a poor partition key?
    A: China/US shards saturate while others idle.

50. **Q:** Optimal partition key?
    A: Hash of a high-cardinality ID (UserID/UUID).

### 2.4 Vertical Partitioning

51. **Q:** What is vertical partitioning?
    A: Splitting columns into separate stores by access and modification pattern.

52. **Q:** Why split posts table?
    A: Frequent like_count updates lock rows, slowing content reads.

53. **Q:** How is posts split?
    A: Content (relational/S3), metrics (Redis counters), analytics (ClickHouse).

### 2.5 Write Queues & Load Shedding

54. **Q:** Write queue trade-off?
    A: Smooths bursts but adds eventual consistency; can't fix steady-state deficits.

55. **Q:** What is load shedding?
    A: Deliberately dropping low-priority writes to protect availability.

56. **Q:** Location tracking shedding example?
    A: Drop updates within 15 seconds of a prior one.

### 2.6 Batching & Hierarchical Aggregation

57. **Q:** How does intermediate aggregation cut writes?
    A: 100 likes per minute become one +100 UPDATE—99% fewer writes.

58. **Q:** Redis disk flush interval? (conflict)
    A: Text says every 100ms, while naming appendfsync everysec.

59. **Q:** What problem does hierarchical aggregation solve?
    A: All-to-all fan-out for millions of live viewers.

60. **Q:** Hierarchical aggregation flow?
    A: Write processors (1s windows) → root processor → broadcast nodes.

### 2.7 Edge Cases

61. **Q:** Zero-downtime resharding steps?
    A: Dual-write, backfill, verify, switch reads, disable old writes.

62. **Q:** What is hot-key splitting?
    A: Random writes across k sub-keys; reads sum all k.

63. **Q:** Hot-key splitting trade-off?
    A: Read cost grows by factor k.

## 3. Scaling Reads

### 3.1 Read-to-Write Ratios

64. **Q:** Typical read-to-write ratios?
    A: 10:1 to 100:1+.

65. **Q:** Core read scaling rule?
    A: Avoid disk reads or complex joins for repeated identical requests.

### 3.2 In-Database Read Optimization

66. **Q:** Full scan vs B-tree complexity?
    A: O(N) vs O(log N).

67. **Q:** Can (status, created_at) serve created_at-only queries?
    A: No.

68. **Q:** What are materialized views?
    A: Precomputed query results refreshed periodically in background.

### 3.3 Horizontal Database Scaling

69. **Q:** When does one DB node hit capacity?
    A: Around 50,000–100,000 QPS.

70. **Q:** Async vs sync replicas?
    A: Async: low write latency, replication lag; sync: consistent, slower writes.

71. **Q:** Functional vs geographic sharding?
    A: Split by domain vs route to regional clusters near users.

### 3.4 Application Caching & Invalidation

72. **Q:** TTL invalidation trade-off?
    A: Simple but stale until expiry.

73. **Q:** Write-through invalidation trade-off?
    A: Strong consistency but added write latency.

74. **Q:** Write-behind invalidation?
    A: Async workers invalidate from events; brief staleness, fast writes.

75. **Q:** What is cache key versioning?
    A: Version in key (user:123:v42); updates bump version, old keys expire.

### 3.5 CDN & Edge Caching

76. **Q:** CDN latency example?
    A: Tokyo–Virginia from 200ms to <10ms.

77. **Q:** What shouldn't be CDN-cached?
    A: Private user-specific data like carts—near-zero hit rate.

### 3.6 Read Failure Modes

78. **Q:** What is request coalescing?
    A: Collapse concurrent same-key reads on a server into one backend request.

79. **Q:** What is XFetch?
    A: Probabilistic early background refresh, more likely nearer TTL.

80. **Q:** Other stampede mitigation?
    A: Background periodic refresh so hot keys never expire.

## 4. Real-time Updates & Event Streaming

### 4.1 The Two Hops

81. **Q:** What are the two real-time hops?
    A: Client↔endpoint protocol, and server-side event distribution to that endpoint.

### 4.2 Networking Foundations

82. **Q:** IP delivery guarantees?
    A: Best-effort; no delivery or ordering guarantee.

83. **Q:** TCP handshake and teardown?
    A: 3-way SYN/SYN-ACK/ACK; 4-way FIN/ACK/FIN/ACK.

84. **Q:** Why L4 LBs for WebSockets?
    A: Preserve long-lived TCP sockets natively.

85. **Q:** L7 LB WebSocket caveat?
    A: Terminates TCP; needs explicit upgrade support.

### 4.3 Client-Server Protocols

86. **Q:** Simple polling trade-off?
    A: Stateless and simple; wastes bandwidth, latency bounded by interval.

87. **Q:** How does keep-alive help polling?
    A: Reuses TCP connection if longer than polling interval.

88. **Q:** Long polling timeout?
    A: Typically 15–30 seconds.

89. **Q:** Long polling latency penalty?
    A: Back-to-back updates 10ms apart over 100ms RTT delay up to 290ms.

90. **Q:** How does SSE work?
    A: Persistent one-way HTTP, chunked text/event-stream.

91. **Q:** SSE client features?
    A: EventSource auto-reconnect and Last-Event-ID backfill.

92. **Q:** How does a WebSocket start?
    A: HTTP handshake with Upgrade: websocket.

93. **Q:** WebRTC infrastructure?
    A: Signaling server, STUN for public IP, TURN relay for symmetric NAT.

### 4.4 Server-Side Propagation (Hop 2)

94. **Q:** Consistent hashing push trade-off?
    A: Predictable owner node; scaling requires rebalancing socket leases.

95. **Q:** Pub/sub push advantage?
    A: Stateless endpoints, load-balanced by least connections.

### 4.5 Edge Cases

96. **Q:** How are zombie connections detected?
    A: Ping/pong heartbeats every 10–30 seconds.

97. **Q:** How are missed messages replayed?
    A: Client sends last sequence; server replays from Redis Stream buffer.

98. **Q:** How is ordering guaranteed?
    A: Partition streams by entity ID (e.g., RoomID).

## 5. Multi-Step Processes, Sagas & Durable Execution

### 5.1 The Multi-Step Challenge

99. **Q:** Why can't a DB transaction span services?
    A: External APIs don't join local locks; long distributed locks cause queueing.

### 5.2 Primitive Approaches & Failures

100. **Q:** In-memory orchestration failure modes?
     A: Progress lost on restart; webhooks hit servers lacking context.

### 5.3 The Saga Pattern

101. **Q:** What is a saga?
     A: Local transactions T_i each paired with compensating action C_i.

102. **Q:** Choreography trade-off?
     A: Loosely coupled via events, but no single visibility point.

103. **Q:** What is orchestration?
     A: A coordinator holds state and directs forward or compensating steps.

### 5.4 Durable Execution Engines

104. **Q:** What do Temporal/Cadence do?
     A: Persist every workflow transition so execution survives crashes and deploys.

105. **Q:** Workflow code rule?
     A: Must be 100% deterministic—no network calls, randomness, or clock reads.

106. **Q:** Activity rule?
     A: Must be idempotent, since the engine may retry.

107. **Q:** How does history replay work?
     A: Re-run workflow; activities return recorded results from History DB.

### 5.5 Managed Declarative Workflows

108. **Q:** Temporal vs Step Functions?
     A: Temporal code-driven, expressive; Step Functions managed, visual, AWS-integrated.

109. **Q:** Step Functions limits?
     A: 256 KB state payload; 1-year max duration.

110. **Q:** Is Airflow suited for transaction sagas?
     A: No; it's for scheduled batch ETL.

### 5.6 Advanced Workflow Operations

111. **Q:** What does patched() do?
     A: Versions workflow logic so in-flight runs replay legacy paths.

112. **Q:** What is Continue-As-New?
     A: Restart workflow with current state to reset history depth.

113. **Q:** What is two-phase activity idempotency?
     A: Record IN_PROGRESS, call API, mark COMPLETED; skip if completed.

## 6. Handling Large Blobs & Object Storage

### 6.1 The Data Transfer Bottleneck

114. **Q:** Why not proxy large uploads through app servers?
     A: Wastes CPU/memory, saturates network, locks worker threads.

115. **Q:** Why not store blobs in a database?
     A: Degrades IOPS, inflates backups, slows replication.

116. **Q:** Object storage durability?
     A: 11 nines (99.999999999%).

### 6.2 Presigned URLs

117. **Q:** Does generating a presigned URL call the cloud?
     A: No; HMAC-SHA256 signing in server memory.

118. **Q:** What constraints can presigned policies enforce?
     A: content-length-range and content-type.

119. **Q:** S3 presigned vs CDN signed URLs?
     A: S3 uses shared secrets at storage; CloudFront validates via public key at edges.

### 6.3 Resumable & Chunked Upload/Download

120. **Q:** Multipart upload flow?
     A: Get UploadID, parallel 5MB+ chunks with ETags, CompleteMultipartUpload.

121. **Q:** How are abandoned multipart uploads handled?
     A: Lifecycle rules purge after 24–48 hours.

122. **Q:** How do resumable downloads work?
     A: HTTP Range headers; 206 Partial Content.

### 6.4 State Synchronization

123. **Q:** How does metadata sync with S3?
     A: Pending row, S3 event to SQS, worker marks completed.

124. **Q:** How are missed events caught?
     A: Cron reconciles records pending over 1 hour against S3.

### 6.5 Security & Quarantine

125. **Q:** What is a quarantine bucket?
     A: Isolated upload target scanned (clamAV) before copying to production.

126. **Q:** Why server-generated storage keys?
     A: Prevent path traversal and overwrite exploits.

## 7. Managing Long-Running Tasks

### 7.1 Two-Phase Async Request Flow

127. **Q:** Why not run long tasks synchronously?
     A: LB timeouts (30–60s) and poor UX.

128. **Q:** Two-phase flow?
     A: Create pending job, return 202 with JobID; workers process asynchronously.

### 7.2 Infrastructure Selection

129. **Q:** Kafka for jobs?
     A: Replayable, ordered partitions, high throughput; high-scale default.

130. **Q:** SQS payload limit and workaround?
     A: 256 KB; pass only job_id.

131. **Q:** BullMQ risk?
     A: Memory-first; job loss on crash without persistence.

132. **Q:** Dedicated workers vs Lambda?
     A: Dedicated for >15 min or GPU; Lambda scales to zero with 15-min limit and cold starts.

### 7.3 Decision Triggers

133. **Q:** When go async?
     A: When operations take more than ~5 seconds.

### 7.4 Failure Modes & Operations

134. **Q:** How are worker crashes detected?
     A: Heartbeats every 10–30s or SQS visibility timeout.

135. **Q:** What is a redrive policy?
     A: After 3–5 failures, route poison messages to a DLQ.

136. **Q:** How are duplicate job submissions prevented?
     A: Idempotency key returning existing job ID.

137. **Q:** How is queue overload handled?
     A: Depth thresholds trigger 503 with Retry-After.

138. **Q:** What causes head-of-line blocking?
     A: Mixing short and long jobs; use separate fast/slow queues and pools.

## 8. Decision Frameworks

### 8.1 Master Trade-Off Matrix

139. **Q:** Conditional write failure mode?
     A: Unchecked 0-row writes creating orphaned child rows.

140. **Q:** Distributed lock failure modes?
     A: Lease expiry overlap and stale lock overwrites.

141. **Q:** SSE weaknesses?
     A: One-way only; per-domain connection limits; proxy buffering.

142. **Q:** Presigned URL weakness?
     A: Eventual consistency between DB and S3; orphaned files.

### 8.2 Decision Trees

143. **Q:** Multi-row read-decide-write, high contention → ?
     A: Pessimistic locking.

144. **Q:** Same, low contention → ?
     A: OCC with version column.

145. **Q:** Invariant across disjoint rows → ?
     A: SERIALIZABLE, or materialize invariant onto a shared row.

146. **Q:** Disk seek bottleneck → ?
     A: Write-optimized LSM engine.

147. **Q:** Bidirectional high-frequency client → ?
     A: WebSockets with L4 LB and pub/sub endpoints.

148. **Q:** Files over 50 MB → ?
     A: Add multipart chunked upload.

149. **Q:** Shared frequently accessed downloads → ?
     A: CDN signed URLs plus range requests.

**Takeaway:** Match contention to conditional writes, locks, OCC, serializable, or leases; scale writes by engine, sharding, queues, and aggregation; scale reads by indexes, replicas, caches, and coalescing; use sagas, presigned URLs, and async jobs for multi-step, large, and long work.
