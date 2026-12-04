# 17 · Task Scheduler — Review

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

## Classes

8. Core classes?  
   Schedule, Task, Clock, QueueEntry, JobQueue, ScheduledJob, Scheduler, WorkerPool.

9. What is a job?  
   What plus when.

10. JobQueue?  
   Min-heap by run_at.

## Methods

11. schedule?  
   Push (run_at, task_id, version) on heap.

12. Rescheduling same id?  
   Bumps version; old entry ignored.

13. cancel?  
   Only while SCHEDULED; bumps version, CANCELLED.

14. run_due?  
   Pops entries due by now; skips stale versions.

15. One-off task?  
   Becomes DONE.

16. Recurring task?  
   Pushed again at planned + every.

## Patterns and Principles

17. Which patterns?  
   Command for task, Strategy for schedule, queue + workers.

## State and Flow

18. Why version numbers?  
   Avoid deleting from the heap; skip stale entries.

19. Why planned + every?  
   No drift; missed runs caught up.

## Concurrency

20. start_run checks?  
   Version and stage atomically.

21. Lock while running task?  
   No lock held.

22. Idle workers polling?  
   Condition variable signalled by add; wait until next run_at.

## Extensibility

23. Extension: run N times—how?  
   rule.next(planned) returns next time or None.

24. None from rule?  
   Task becomes DONE.

25. every=x still works?  
   Yes, means Every(x).

26. Times(n, period)?  
   Exactly n runs, period apart.

**Takeaway:** Version-stamped heap entries, next run from planned time, no lock while running.
