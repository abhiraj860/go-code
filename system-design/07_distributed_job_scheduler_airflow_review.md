# Distributed Job Scheduler - Airflow - Review

## Key Takeaways to Remember

- **At-least-once + idempotent jobs**-losing a job is worse than running it twice.
- **Separate Task (template) from Job (scheduled instance)**.
- **SQS visibility timeout handles silent worker crashes**; extend it via heartbeat before expiry.
- **Two-path insertion**: near-term jobs straight into SQS with delay; far-future jobs wait for the DB scan.
- **Pre-materialize run times** so workers query a time window instead of evaluating cron.
- **Scale workers on SQS queue depth**: Lambda for sporadic, ECS/K8s for long/heavy jobs.

## Key Takeaways

### Requirements

1. At-least-once or at-most-once for a job scheduler?  
   At-least-once; losing a job is worse than running it twice.

2. How do you make at-least-once safe?  
   Retry failed jobs and make jobs idempotent.

3. What consistency is acceptable for job creation?  
   Eventual consistency; a short scheduling delay beats unavailability.

4. What does CAP force during a partition?  
   A trade-off between consistency and availability.

### Core Entities

5. Task vs Job?  
   Task is the reusable template; Job is a scheduled instance with parameters, timing, state.

6. Why separate Task and Job?  
   Reuse one Task definition across many runs without duplicating configuration.

7. Why include a User entity?  
   Owners matter for access control, audit logs, and filtering by owner.

### API

8. Should userId be a URL query parameter?  
   No; derive it from JWT/session; URL values let users access others' data.

9. Noun or action-based REST paths?  
   Noun-based (POST /jobs, GET /jobs); the HTTP verb describes the action.

10. Why add GET /jobs/{jobId} alongside the list?  
    Cleaner for polling a specific job's status; standard REST pattern.

### High Level Design

11. How should you explain a design verbally?  
    Numbered steps tied to your diagram.

12. What does a DynamoDB partition key determine?  
    How data is distributed and fetched.

13. Why partition Executions by userId?  
    Retrieve a user's executions in one request without scanning the table.

14. How is user-job lookup indexed? (conflict)  
    Takeaways: userId partition key on Executions; My Answers: secondary index on user_id.

15. What does a DynamoDB sort key control?  
    Order of items within a partition.

16. Why use timestamp as sort key on Executions?  
    Returns executions in reverse chronological order.

17. Why pre-materialize scheduled run times as execution records?  
    Workers query the next time window instead of evaluating cron for every job.

### Deep Dives

18. What is SQS visibility timeout?  
    Hides a picked-up message from other workers for a configurable duration.

19. Why visibility timeout over manual re-queuing?  
    Handles silent worker crashes; a crashed worker can't re-queue.

20. How is exponential backoff implemented with SQS?  
    Extend visibility timeout exponentially per retry (30s, 60s, 120s), not delete/re-queue.

21. When should visibility timeout be extended?  
    Before it expires, to avoid two workers picking up the same message.

22. What is two-path insertion?  
    Far-future jobs go to DB for scans; near-term jobs go straight into SQS with delay.

23. What is the scan/lookahead window? (conflict)  
    Takeaways: e.g., next 5 minutes; My Answers: scan every 5 min, 10-minute lookahead.

24. Lambda vs ECS/Kubernetes for workers?  
    Lambda for sporadic/variable loads; ECS/K8s for long-running or resource-heavy jobs.

25. Which metric drives worker scaling?  
    SQS queue depth.

## My Answers

### High Level Design

26. What is the simple scheduling design?  
    POST /jobs → Job Service → DynamoDB; cron Task Executor runs every few minutes.

27. What is stored per job?  
    Task to execute, schedule, and required parameters.

28. How does job status get updated?  
    Worker updates status in the Job Store on completion.

### Deep Dives

29. How do you meet 2s execution precision?  
    DynamoDB for storage plus SQS delay queues for precise timing.

30. What makes SQS precise enough?  
    Delivery delay makes messages visible precisely when needed.

31. What problem does dual-path insertion solve?  
    New jobs in an already-scanned window would wait up to 5 minutes.

32. Why does dual-path avoid coordination?  
    Job Service and Scheduler Worker don't need real-time coordination.

33. What runs 10k concurrent steady jobs?  
    ECS containers with auto-scaling on queue depth and pre-warming for baseline.

34. Why ECS for this workload?  
    Cost efficiency, operational simplicity, built-in orchestration and health monitoring.

35. How are visible failures retried?  
    SQS retry with exponential backoff, max 3 retries, then "FAILED".

36. How are invisible failures (crashes) handled?  
    Short visibility timeout (30s), extended periodically by workers.

37. Why a short timeout with extension?  
    Fast failure detection while supporting jobs of any duration.

38. How does the heartbeat work?  
    Background thread calls ChangeMessageVisibility every 15s, extending by 30s.

39. What if the heartbeat stops?  
    Message becomes visible again for another worker.

40. What does the worker write before execution?  
    "IN_PROGRESS" status with timestamp and worker ID in DynamoDB.

41. How is duplicate execution prevented on pickup?  
    If DynamoDB shows IN_PROGRESS with heartbeat in the last minute, delete message.
