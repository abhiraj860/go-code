# GitHub Actions — Review

## Key Takeaways to Remember

- **At-least-once execution**: mark complete only after an explicit ack.
- **Separate workflow definition from run**; Step rows point to S3 logs.
- **Durable engine (Temporal) + a sweeper** for wedged runs.
- **Logs: Kafka hot (event IDs for replay), S3 cold**, with an atomic pointer-flip handoff.
- **Cancel must also kill the sandbox**, not just orchestration state.
- **Tenant fairness**: weighted fair queuing, per-tenant token buckets, isolated cells.

## Key Takeaways

### Requirements

1. **Q:** What does tenant fairness mean in multi-tenant job execution?
   A: No single user or org monopolizes shared worker capacity.

2. **Q:** How is tenant fairness implemented?
   A: Per-tenant job quotas or weighted fair-share scheduling.

3. **Q:** At-least-once or exactly-once for job execution?
   A: At-least-once; crashes are common and retrying beats losing a job.

4. **Q:** When should a job be marked complete?
   A: After the worker explicitly acknowledges success, not on dequeue.

5. **Q:** Live log streaming vs durable log history?
   A: Separate concerns: sub-second streaming vs reliable long-term storage.

6. **Q:** Common pattern for logs?
   A: Stream through fast pub/sub; asynchronously persist to object storage like S3.

### Core Entities

7. **Q:** Workflow definition vs workflow run?
   A: Definition is the template; run is an execution instance tracked independently.

### API

8. **Q:** SSE vs WebSockets?
   A: SSE: one-way HTTP push, simpler; WebSockets: bidirectional.

9. **Q:** Which suits read-only live logs?
   A: SSE, the lighter choice.

10. **Q:** Why include per-step status with timestamps in GET /runs/:id?
    A: Shows overall state and exact execution position for debugging and monitoring.

11. **Q:** When is polling acceptable?
    A: When streaming adds too much complexity; trades efficiency and latency for simplicity.

### High Level Design

12. **Q:** What fields does a Step row hold?
    A: Step name, status (pending, running, passed, failed), and S3 log location key.

13. **Q:** Where do run/step state and logs go?
    A: Small structured state in Postgres; large append-heavy logs in S3.

14. **Q:** How does the API get logs?
    A: Read metadata and S3 key from Postgres, then fetch content from S3.

15. **Q:** What is the baseline read path for status and logs?
    A: Client polling a GET endpoint; upgrade to streaming later.

### Deep Dives

16. **Q:** Why does Temporal still need a sweeper?
    A: Backstop for wedged runs past wall-clock deadline that retries never catch.

17. **Q:** How is the Kafka hot / S3 cold handoff defined?
    A: Store byte offset index per step/chunk on run record to pick Kafka or S3 range read.

18. **Q:** What two things must cancel do? (conflict)
    A: Takeaways: update orchestration AND terminate sandbox; My Answers: activities abort between steps.

19. **Q:** What goes wrong if cancel stops only at orchestration?
    A: Execution keeps running until the next step boundary.

## My Answers

### High Level Design

20. **Q:** What does the Workflow Intake Service do on a push webhook?
    A: Authenticates, fetches YAML at commit SHA, parses, writes WorkflowRun 'pending'.

21. **Q:** What can be added later to intake?
    A: Durable queue, dedup on delivery id, burst handling.

22. **Q:** What isolates each job? (conflict)
    A: HLD: fresh Docker container per job; deep dive: Firecracker microVM with cgroup caps.

23. **Q:** How are secrets scoped?
    A: Fetch only referenced secrets from Secrets Manager/Vault; inject as env vars at startup.

24. **Q:** Why per-job sandboxes?
    A: One job can't read another job's secrets or leftover files.

25. **Q:** Where are step logs stored?
    A: S3 under runs/{runId}/steps/{stepId}.log, pointed to by the Step row.

26. **Q:** How do clients get in-progress status?
    A: Poll GET /runs/:id and GET /runs/:id/logs every couple seconds.

### Deep Dives

27. **Q:** How does Temporal model a run?
    A: WorkflowRun as workflow; steps as activities.

28. **Q:** What happens on worker crash with Temporal?
    A: Activity lease expires; another worker resumes.

29. **Q:** What per-activity config does Temporal give?
    A: Its own retry policy (backoff, max attempts) and timeout.

30. **Q:** Why are long builds fine?
    A: The engine checkpoints progress rather than holding all in memory.

31. **Q:** How to hand-roll without Temporal?
    A: Postgres state table, lease column, heartbeat loop.

32. **Q:** How are logs partitioned in Kafka?
    A: By run id, giving each run an ordered stream.

33. **Q:** How are missed lines replayed on reconnect?
    A: Monotonic event ids; client sends last_event_id, replay from partition.

34. **Q:** How is per-line overhead reduced?
    A: Worker collector batches lines by size or time.

35. **Q:** What happens on run completion?
    A: Drain job copies log from Kafka to S3 and writes a pointer.

36. **Q:** How do status updates travel?
    A: Same channel as a different message type, keeping order.

37. **Q:** How is a retried drain prevented from producing divergent objects?
    A: Stage to temp key then copy-and-delete, or If-None-Match precondition.

38. **Q:** What does the drain record on the run?
    A: S3 pointer and final_event_id, then flips a status flag.

39. **Q:** What happens on reconnect after the flip?
    A: last_event_id < final_event_id → 302 to S3 range read; else nothing to send.

40. **Q:** Is the handoff literally exactly-once?
    A: No; exactly-once read via atomic pointer flip and client dedup on event id.

41. **Q:** When can Kafka retention expire logs?
    A: Only after the pointer flip is durable.

42. **Q:** How are jobs queued for fairness?
    A: Kafka partitioned by tenant id with weighted fair queuing by plan tier.

43. **Q:** What stops a tenant monopolizing workers?
    A: Per-tenant token-bucket credits; scheduler picks highest-priority tenant with credits.

44. **Q:** What backpressure applies to a flooded tenant?
    A: Overflow to a tenant-scoped deferred queue; if full, return 429.

45. **Q:** What handles sustained single-tenant overload?
    A: Operator intervention or a capacity bump.

46. **Q:** How are largest customers isolated?
    A: Dedicated worker cells to contain blast radius.

47. **Q:** What peak concurrency is targeted?
    A: ~100K concurrent jobs.
