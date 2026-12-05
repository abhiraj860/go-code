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

**Takeaway:** Match contention to conditional writes, locks, OCC, serializable, or leases; scale writes by engine, sharding, queues, and aggregation; scale reads by indexes, replicas, caches, and coalescing; use sagas, presigned URLs, and async jobs for multi-step, large, and long work.
