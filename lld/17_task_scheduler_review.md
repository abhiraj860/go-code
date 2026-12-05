# 17 · Task Scheduler - Review

## Requirements

1. Scheduling?  
   Once at a time, or fixed interval.

2. Changes?  
   Cancel or update scheduled tasks.

3. Run order?  
   When due, earliest first.

4. Parallelism?  
   Pool of workers.

5. Other?  
   Priorities, retries, new task kinds easy.

6. Task stages?  
   Scheduled, running, completed, failed.

7. Concurrency?  
   Correct when adding while others run.

8. Out of scope?  
   Distributed scheduling, cron syntax parsing, UI.

> **Key takeaway:** Requirements: one-off and fixed-interval tasks, cancel/update, earliest-due-first execution, worker pool, priorities and retries, task stages, and correctness when adding while others run.

## Classes

9. Core classes?  
   Schedule, Task, Clock, QueueEntry, JobQueue, ScheduledJob, Scheduler, WorkerPool.

10. What is a job?  
   What plus when.

11. JobQueue?  
   Min-heap by run_at.

12. Enums?  
   TaskStage (SCHEDULED, RUNNING, DONE, FAILED, CANCELLED).

13. Key fields?  
   Task(id, fn, priority, max_retries); ScheduledJob(task, schedule, run_at, version, stage, attempts).

14. Relationships?  
   Scheduler has one JobQueue, one Clock, one WorkerPool and many ScheduledJobs.

> **Key takeaway:** A job is what (Task) plus when (Schedule); JobQueue is a min-heap by run_at; Scheduler owns queue, clock, worker pool and jobs.

## Public API

15. Scheduler API?  
   schedule(task, at, every=None) -> id; cancel(id) -> bool; reschedule(id, at); run_due(now).

## Methods

16. schedule?  
   Push (run_at, task_id, version) on heap.

17. Rescheduling same id?  
   Bumps version; old entry ignored.

18. cancel?  
   Only while SCHEDULED; bumps version, CANCELLED.

19. run_due?  
   Pops entries due by now; skips stale versions.

20. One-off task?  
   Becomes DONE.

21. Recurring task?  
   Pushed again at planned + every.

22. Priority?  
   Heap key (run_at, -priority, seq): due first, higher priority wins ties.

23. Retry on failure?  
   attempts + 1; if under max, push at now + backoff; else FAILED.

> **Key takeaway:** Heap entries carry a version so reschedule/cancel just bump it and stale entries are skipped; recurring jobs requeue at planned + every; key (run_at, -priority, seq); retries back off up to max.

## Patterns and Principles

24. Which patterns?  
   Command for task, Strategy for schedule, queue + workers.

25. SOLID shown?  
   OCP: new Schedule rule; SRP: queue orders, workers run.

## State and Flow

26. Why version numbers?  
   Avoid deleting from the heap; skip stale entries.

27. Why planned + every?  
   No drift; missed runs caught up.

## Concurrency

28. start_run checks?  
   Version and stage atomically.

29. Lock while running task?  
   No lock held.

30. Idle workers polling?  
   Condition variable signalled by add; wait until next run_at.

> **Key takeaway:** Command for tasks, Strategy for schedules, queue + workers; version numbers avoid heap deletes, planned + every avoids drift, check version and stage atomically, never hold a lock while running, and wait on a condition variable instead of polling.

## Extensibility

31. Extension: run N times-how?  
   rule.next(planned) returns next time or None.

32. None from rule?  
   Task becomes DONE.

33. every=x still works?  
   Yes, means Every(x).

34. Times(n, period)?  
   Exactly n runs, period apart.

35. Task dependencies (DAG)?  
   Count unmet parents; push when count hits 0; topo order.

## Trade-offs and Failures

36. Long task blocks workers?  
   Per-task timeout; separate pools for long tasks.

37. Crash loses schedule?  
   Persist jobs; on start reload and push due ones.

38. Missed many runs while down?  
   Catch up all, or skip to next future run; make it a rule.

## Testing

39. How to test?  
   Fake Clock; run_due at chosen times; assert run counts and stages.

> **Key takeaway:** Schedule rules return next time or None (Times(n), Every(x)); support DAG dependencies with parent counts, timeouts and separate pools for long tasks, persistence with reload, a catch-up rule, and test with a fake clock.

**Takeaway:** Version-stamped heap entries, next run from planned time, no lock while running.
