# GitHub Actions - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Solution - GitHub Actions</b></summary>

![GitHub Actions solution](../z_assets/designs/14_github_actions/solution.jpg)

**Diagram (full resolution):**

![GitHub Actions solution diagram](../z_assets/designs/14_github_actions/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What does tenant fairness mean in multi-tenant job execution?  
   No single user or org monopolizes shared worker capacity.

2. How is tenant fairness implemented?  
   Per-tenant job quotas or weighted fair-share scheduling.

3. At-least-once or exactly-once for job execution?  
   At-least-once; crashes are common and retrying beats losing a job.

4. When should a job be marked complete?  
   After the worker explicitly acknowledges success, not on dequeue.

5. Live log streaming vs durable log history?  
   Separate concerns: sub-second streaming vs reliable long-term storage.

6. Common pattern for logs?  
   Stream through fast pub/sub; asynchronously persist to object storage like S3.

> **Key takeaway:** Enforce tenant fairness with per-tenant quotas or weighted fair-share, use at-least-once execution completing only on explicit worker ack, and separate sub-second log streaming (pub/sub) from durable log storage (S3).

### Core Entities

7. Workflow definition vs workflow run?  
   Definition is the template; run is an execution instance tracked independently.

### API

8. SSE vs WebSockets?  
   SSE: one-way HTTP push, simpler; WebSockets: bidirectional.

9. Which suits read-only live logs?  
   SSE, the lighter choice.

10. Why include per-step status with timestamps in GET /runs/:id?  
    Shows overall state and exact execution position for debugging and monitoring.

11. When is polling acceptable?  
    When streaming adds too much complexity; trades efficiency and latency for simplicity.

### High Level Design

12. What fields does a Step row hold?  
    Step name, status (pending, running, passed, failed), and S3 log location key.

13. Where do run/step state and logs go?  
    Small structured state in Postgres; large append-heavy logs in S3.

14. How does the API get logs?  
    Read metadata and S3 key from Postgres, then fetch content from S3.

15. What is the baseline read path for status and logs?  
    Client polling a GET endpoint; upgrade to streaming later.

> **Key takeaway:** Separate workflow definition from run; SSE suits one-way live logs while polling is the simple baseline; Step rows hold status and an S3 log key, with structured state in Postgres and logs in S3.

### Deep Dives

16. Why does Temporal still need a sweeper?  
    Backstop for wedged runs past wall-clock deadline that retries never catch.

17. How is the Kafka hot / S3 cold handoff defined?  
    Store byte offset index per step/chunk on run record to pick Kafka or S3 range read.

18. What two things must cancel do? (conflict)  
    Takeaways: update orchestration AND terminate sandbox; My Answers: activities abort between steps.

19. What goes wrong if cancel stops only at orchestration?  
    Execution keeps running until the next step boundary.

## My Answers

### High Level Design

20. What does the Workflow Intake Service do on a push webhook?  
    Authenticates, fetches YAML at commit SHA, parses, writes WorkflowRun 'pending'.

21. What can be added later to intake?  
    Durable queue, dedup on delivery id, burst handling.

22. What isolates each job? (conflict)  
    HLD: fresh Docker container per job; deep dive: Firecracker microVM with cgroup caps.

23. How are secrets scoped?  
    Fetch only referenced secrets from Secrets Manager/Vault; inject as env vars at startup.

24. Why per-job sandboxes?  
    One job can't read another job's secrets or leftover files.

25. Where are step logs stored?  
    S3 under runs/{runId}/steps/{stepId}.log, pointed to by the Step row.

26. How do clients get in-progress status?  
    Poll GET /runs/:id and GET /runs/:id/logs every couple seconds.

> **Key takeaway:** Keep a sweeper even with Temporal for wedged runs, index byte offsets to choose Kafka (hot) vs S3 (cold) reads, make cancel both update orchestration and kill the sandbox, intake webhooks into pending runs, isolate each job in a fresh sandbox with only its referenced secrets injected.

### Deep Dives

27. How does Temporal model a run?  
    WorkflowRun as workflow; steps as activities.

28. What happens on worker crash with Temporal?  
    Activity lease expires; another worker resumes.

29. What per-activity config does Temporal give?  
    Its own retry policy (backoff, max attempts) and timeout.

30. Why are long builds fine?  
    The engine checkpoints progress rather than holding all in memory.

31. How to hand-roll without Temporal?  
    Postgres state table, lease column, heartbeat loop.

32. How are logs partitioned in Kafka?  
    By run id, giving each run an ordered stream.

33. How are missed lines replayed on reconnect?  
    Monotonic event ids; client sends last_event_id, replay from partition.

> **Key takeaway:** Temporal models runs as workflows and steps as activities with leases, per-activity retries/timeouts and checkpointing (or hand-roll with a Postgres lease + heartbeat); partition logs in Kafka by run id and replay from last_event_id.

34. How is per-line overhead reduced?  
    Worker collector batches lines by size or time.

35. What happens on run completion?  
    Drain job copies log from Kafka to S3 and writes a pointer.

36. How do status updates travel?  
    Same channel as a different message type, keeping order.

37. How is a retried drain prevented from producing divergent objects?  
    Stage to temp key then copy-and-delete, or If-None-Match precondition.

38. What does the drain record on the run?  
    S3 pointer and final_event_id, then flips a status flag.

39. What happens on reconnect after the flip?  
    last_event_id < final_event_id → 302 to S3 range read; else nothing to send.

40. Is the handoff literally exactly-once?  
    No; exactly-once read via atomic pointer flip and client dedup on event id.

> **Key takeaway:** Batch log lines at the worker, drain Kafka to S3 on completion idempotently (temp key or If-None-Match), record the pointer and final_event_id, and redirect late reconnects to S3: effectively exactly-once reads via the atomic flip plus client dedup.

41. When can Kafka retention expire logs?  
    Only after the pointer flip is durable.

42. How are jobs queued for fairness?  
    Kafka partitioned by tenant id with weighted fair queuing by plan tier.

43. What stops a tenant monopolizing workers?  
    Per-tenant token-bucket credits; scheduler picks highest-priority tenant with credits.

44. What backpressure applies to a flooded tenant?  
    Overflow to a tenant-scoped deferred queue; if full, return 429.

45. What handles sustained single-tenant overload?  
    Operator intervention or a capacity bump.

46. How are largest customers isolated?  
    Dedicated worker cells to contain blast radius.

47. What peak concurrency is targeted?  
    ~100K concurrent jobs.

> **Key takeaway:** Expire Kafka logs only after the pointer flip is durable; queue by tenant with weighted fair queuing and token-bucket credits, overflow floods to deferred queues then 429, and isolate the largest customers in dedicated cells for ~100K concurrent jobs.
