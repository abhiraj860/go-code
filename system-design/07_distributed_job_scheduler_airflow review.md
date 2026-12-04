# Distributed Job Scheduler - Airflow — Review

## Key Takeaways to Remember

- **At-least-once + idempotent jobs**—losing a job is worse than running it twice.
- **Separate Task (template) from Job (scheduled instance)**.
- **SQS visibility timeout handles silent worker crashes**; extend it via heartbeat before expiry.
- **Two-path insertion**: near-term jobs straight into SQS with delay; far-future jobs wait for the DB scan.
- **Pre-materialize run times** so workers query a time window instead of evaluating cron.
- **Scale workers on SQS queue depth**: Lambda for sporadic, ECS/K8s for long/heavy jobs.

## Key Takeaways

### Requirements

1. **Q:** At-least-once or at-most-once for a job scheduler?
   A: At-least-once; losing a job is worse than running it twice.

2. **Q:** How do you make at-least-once safe?
   A: Retry failed jobs and make jobs idempotent.

3. **Q:** What consistency is acceptable for job creation?
   A: Eventual consistency; a short scheduling delay beats unavailability.

4. **Q:** What does CAP force during a partition?
   A: A trade-off between consistency and availability.

### Core Entities

5. **Q:** Task vs Job?
   A: Task is the reusable template; Job is a scheduled instance with parameters, timing, state.

6. **Q:** Why separate Task and Job?
   A: Reuse one Task definition across many runs without duplicating configuration.

7. **Q:** Why include a User entity?
   A: Owners matter for access control, audit logs, and filtering by owner.

### API

8. **Q:** Should userId be a URL query parameter?
   A: No; derive it from JWT/session; URL values let users access others' data.

9. **Q:** Noun or action-based REST paths?
   A: Noun-based (POST /jobs, GET /jobs); the HTTP verb describes the action.

10. **Q:** Why add GET /jobs/{jobId} alongside the list?
    A: Cleaner for polling a specific job's status; standard REST pattern.

### High Level Design

11. **Q:** How should you explain a design verbally?
    A: Numbered steps tied to your diagram.

12. **Q:** What does a DynamoDB partition key determine?
    A: How data is distributed and fetched.

13. **Q:** Why partition Executions by userId?
    A: Retrieve a user's executions in one request without scanning the table.

14. **Q:** How is user-job lookup indexed? (conflict)
    A: Takeaways: userId partition key on Executions; My Answers: secondary index on user_id.

15. **Q:** What does a DynamoDB sort key control?
    A: Order of items within a partition.

16. **Q:** Why use timestamp as sort key on Executions?
    A: Returns executions in reverse chronological order.

17. **Q:** Why pre-materialize scheduled run times as execution records?
    A: Workers query the next time window instead of evaluating cron for every job.

### Deep Dives

18. **Q:** What is SQS visibility timeout?
    A: Hides a picked-up message from other workers for a configurable duration.

19. **Q:** Why visibility timeout over manual re-queuing?
    A: Handles silent worker crashes; a crashed worker can't re-queue.

20. **Q:** How is exponential backoff implemented with SQS?
    A: Extend visibility timeout exponentially per retry (30s, 60s, 120s), not delete/re-queue.

21. **Q:** When should visibility timeout be extended?
    A: Before it expires, to avoid two workers picking up the same message.

22. **Q:** What is two-path insertion?
    A: Far-future jobs go to DB for scans; near-term jobs go straight into SQS with delay.

23. **Q:** What is the scan/lookahead window? (conflict)
    A: Takeaways: e.g., next 5 minutes; My Answers: scan every 5 min, 10-minute lookahead.

24. **Q:** Lambda vs ECS/Kubernetes for workers?
    A: Lambda for sporadic/variable loads; ECS/K8s for long-running or resource-heavy jobs.

25. **Q:** Which metric drives worker scaling?
    A: SQS queue depth.

## My Answers

### High Level Design

26. **Q:** What is the simple scheduling design?
    A: POST /jobs → Job Service → DynamoDB; cron Task Executor runs every few minutes.

27. **Q:** What is stored per job?
    A: Task to execute, schedule, and required parameters.

28. **Q:** How does job status get updated?
    A: Worker updates status in the Job Store on completion.

### Deep Dives

29. **Q:** How do you meet 2s execution precision?
    A: DynamoDB for storage plus SQS delay queues for precise timing.

30. **Q:** What makes SQS precise enough?
    A: Delivery delay makes messages visible precisely when needed.

31. **Q:** What problem does dual-path insertion solve?
    A: New jobs in an already-scanned window would wait up to 5 minutes.

32. **Q:** Why does dual-path avoid coordination?
    A: Job Service and Scheduler Worker don't need real-time coordination.

33. **Q:** What runs 10k concurrent steady jobs?
    A: ECS containers with auto-scaling on queue depth and pre-warming for baseline.

34. **Q:** Why ECS for this workload?
    A: Cost efficiency, operational simplicity, built-in orchestration and health monitoring.

35. **Q:** How are visible failures retried?
    A: SQS retry with exponential backoff, max 3 retries, then "FAILED".

36. **Q:** How are invisible failures (crashes) handled?
    A: Short visibility timeout (30s), extended periodically by workers.

37. **Q:** Why a short timeout with extension?
    A: Fast failure detection while supporting jobs of any duration.

38. **Q:** How does the heartbeat work?
    A: Background thread calls ChangeMessageVisibility every 15s, extending by 30s.

39. **Q:** What if the heartbeat stops?
    A: Message becomes visible again for another worker.

40. **Q:** What does the worker write before execution?
    A: "IN_PROGRESS" status with timestamp and worker ID in DynamoDB.

41. **Q:** How is duplicate execution prevented on pickup?
    A: If DynamoDB shows IN_PROGRESS with heartbeat in the last minute, delete message.
