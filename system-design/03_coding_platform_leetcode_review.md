# Coding Platform - LeetCode - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - LeetCode</b></summary>

![LeetCode design](../z_assets/designs/03_coding_platform_leetcode/design.jpg)

</details>
<details>
<summary><b>Solution - LeetCode</b></summary>

![LeetCode solution](../z_assets/designs/03_coding_platform_leetcode/solution.jpg)

**Diagram (full resolution):**

![LeetCode solution diagram](../z_assets/designs/03_coding_platform_leetcode/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. When should latency be a non-functional requirement?  
   When users wait on a result, like code judges, search, or checkout.

2. What latency target suits a coding judge?  
   Under 5 seconds for submission results.

3. What goes wrong without a latency requirement here?  
   Design might treat submissions as low-priority background jobs, not near-real-time.

4. Why attach a number to latency?  
   "Low latency" is too vague; a number justifies queue limits, worker scaling, timeouts.

### Core Entities

5. What are the four core entities for LeetCode?  
   User, Problem, Submission, and Competition.

6. Which table is most write-heavy?  
   Submission; every code run and final submit generates a row.

7. Why include Competition as an entity?  
   Shows product awareness beyond bare-minimum CRUD.

> **Key takeaway:** Put a number on latency whenever users wait on a result (under 5s for judging) so it drives queues, scaling and timeouts; core entities are User, Problem, Submission (most write-heavy) and Competition.

### API

8. Should a POST create URL include the new resource's ID?  
   No; use POST /problems/:problemId/submissions and let the server generate the ID.

9. Do runtime and memory usage belong in the request body?  
   No; they're computed server-side, so they belong in the response.

10. Rule of thumb for request body fields?  
    Include only values the client could know before the server processes the request.

11. How should large list responses be wrapped?  
    In a pagination object like { items, total, page }, not a raw array.

12. What should a leaderboard entry include?  
    Rank, score, submission time, and user info, avoiding follow-up calls.

### High Level Design

13. GET vs POST usage?  
    GET to fetch a resource; POST to create or modify one.

14. How should fetching problem details look?  
    GET /problems/{id}.

15. What steps does the execution service follow on submit?  
    Fetch test cases, run each in an isolated container, write pass/fail to Submissions.

16. How is a Redis leaderboard modeled?  
    Sorted set per competition; member is user ID, score is competition score.

17. Complexity of sorted set inserts and rank lookups?  
    O(log N).

18. Why use Redis for the leaderboard?  
    Update rank every submission and serve top N without requerying the database.

> **Key takeaway:** Server generates ids (POST /problems/:id/submissions), request bodies hold only client-known fields while computed metrics go in responses, wrap lists in pagination objects, run tests in isolated containers, and use a Redis sorted set per competition (O(log N)) for the leaderboard.

### Deep Dives

19. Can static analysis detect infinite loops?  
    No; it's mathematically impossible (the Halting Problem).

20. How do you stop infinite loops then?  
    Enforce timeouts externally via a maximum container lifetime; kill after fixed duration.

21. Which Docker flags cap resources?  
    --memory caps RAM; --cpus caps CPU.

22. Why are Docker resource flags safe for untrusted code?  
    Set outside the container, so user code cannot bypass or modify them.

23. What Redis key naming is used for leaderboards? (conflict)  
    Takeaways: leaderboard:{competitionId}; My Answers: competition:{competitionId}:leaderboard.

24. How do you get the top 100 users?  
    ZREVRANGE on the competition key, 0 99.

25. How do you get a user's rank?  
    ZREVRANK on the competition key with the userId, O(log N).

26. Complexity of fetching top 100? (conflict)  
    Takeaways say O(log N); My Answers say O(log N + 100).

27. Queue depth vs CPU for auto-scaling workers?  
    Queue depth; CPU is lagging, climbing only after workers are overwhelmed.

28. Common queue-based scaling pattern?  
    One worker per N visible messages, scaling proportionally to demand.

> **Key takeaway:** Infinite loops can't be detected statically (Halting Problem) so enforce external timeouts and --memory/--cpus limits; get top N with ZREVRANGE and rank with ZREVRANK; autoscale workers on queue depth, not lagging CPU.

## My Answers

### High Level Design

29. How is a problem fetched with a code stub?  
    GET with problemId and optional language; server returns details plus language stub.

30. What happens if no language is specified?  
    A default language stub is returned.

31. Where does submitted code run?  
    Isolated Docker containers or serverless functions pre-configured with runtimes.

32. What results are collected per run?  
    Correctness, runtime, and memory usage.

33. How is the leaderboard sorted?  
    By correct submissions; ties by timestamp of last correct submission.

### Deep Dives

> **Key takeaway:** Return problem details with a language stub (default if none), run code in isolated containers or serverless runtimes collecting correctness, runtime and memory, and rank by correct count with last-correct-time tiebreak.

34. What are the main isolation and security measures?  
    Timeouts, CPU/memory bounds, read-only filesystem, disabled network, isolated containers.

35. Why limit CPU and memory?  
    Prevent resource exhaustion and potential denial-of-service attacks.

36. Why disable network access?  
    Prevents unauthorized external communications.

37. Why enforce limits outside the container?  
    Anything inside the container is reachable by user code and untrustworthy.

38. What Linux mechanism enforces CPU and memory limits?  
    cgroups, configured by the container runtime on the host before user code starts.

39. What happens on exceeding memory limit?  
    The kernel OOM-kills the process.

40. What happens on tight CPU loops?  
    The cgroup CPU controller throttles it.

41. Why can't user code raise its own limits?  
    It runs as an unprivileged user with no capability to modify cgroups.

42. How is the timeout enforced?  
    Execution Service tracks start time externally and issues docker kill/SIGKILL at deadline.

43. What does seccomp do here?  
    Restricts syscalls, blocking e.g. ptrace, mount, or container-escape calls.

> **Key takeaway:** Isolate untrusted code with timeouts, cgroup CPU/memory limits enforced from the host, read-only FS, no network, unprivileged users, external SIGKILL at the deadline, and seccomp syscall filtering.

44. What does no-new-privileges prevent?  
    Privilege escalation via setuid binaries.

45. How are fork bombs handled?  
    Set pids.max in the cgroup to cap total processes.

46. How is near real-time leaderboard delivered?  
    Redis sorted sets plus client polling every few seconds, updating the DOM.

47. Why polling instead of SSE/WebSocket?  
    Persistent connection overhead is overkill; every few seconds is real-time enough.

48. What scale is the leaderboard design sized for?  
    100k users per competition.

49. How are correct count and tiebreak encoded in one score?  
    score = correct_submissions × 10^13 − last_correct_timestamp_ms.

50. Why the 10^13 multiplier?  
    One more correct submission always outweighs any timestamp difference.

51. Why subtract the timestamp?  
    Earlier finishers get higher scores when correct counts tie.

52. How do you return a user's actual score?  
    ZSCORE alongside ZREVRANK.

53. How do you show 10 users above and below me?  
    Get rank via ZREVRANK, compute window, call ZREVRANGE on that range.

> **Key takeaway:** Add no-new-privileges and pids.max against fork bombs; poll the leaderboard every few seconds (WebSockets are overkill) and encode count + tiebreak in one score (correct × 10^13 − timestamp), using ZSCORE and ZREVRANGE windows for neighbours.

54. How is a score updated?  
    ZADD, atomically inserting or updating the member's score.

55. How is the sorted set sharded?  
    By competition (one key each), not within one; 100k members fits one node.

56. Limitations of the composite score?  
    Assumes timestamps below 10^13 ms and no third tiebreaker like runtime.

57. How are submission spikes handled without drops?  
    Buffer submissions in SQS; horizontally scaled containers pull from the queue.

58. What does queueing change about the API?  
    It's async; clients poll GET /submissions/:id every second for status.

59. What does the status endpoint return before completion?  
    A 'processing' status.

60. What SQS long-poll wait time is used?  
    20 seconds.

61. Why long polling?  
    Workers block instead of busy-polling, reducing wasted CPU and SQS request costs.

62. How many messages per receive?  
    Small batch, say 10, processed sequentially.

63. How is visibility timeout set?  
    ~2x worst-case execution time (e.g., 30s execution → 60–90s timeout).

> **Key takeaway:** ZADD updates atomically and one sorted set per competition fits a node; buffer submission spikes in SQS so the API becomes async with polling, using 20s long polling, small batches and a visibility timeout around 2x worst-case runtime.

64. What happens if a worker dies mid-processing?  
    Message becomes visible again and another worker picks it up.

65. Which metric triggers auto-scaling?  
    ApproximateNumberOfMessagesVisible CloudWatch metric.

66. Why fast scale-up but slow scale-down?  
    Scaling up is cheap and time-critical; scaling down too fast thrashes capacity.

67. Example scale-up threshold?  
    More than 100 messages per existing worker.

68. How are container hosts protected from overload?  
    Cap concurrent executions per host (typically 2–4); worker refuses messages at capacity.

69. What does a DLQ do here?  
    After 3 failed attempts, submissions go to DLQ for inspection, not retried forever.

70. How long is auto-scaling lag?  
    Typically 1–2 minutes for new hosts.

71. How is scaling lag tolerated?  
    Queue absorbs it; users see "processing" instead of failures.

72. How do you eliminate lag for scheduled contests?  
    Pre-warm the fleet before start time.

> **Key takeaway:** Visibility timeout gives automatic retry when a worker dies; scale on visible message count (fast up, slow down), cap executions per host, DLQ after 3 failures, let the queue absorb 1-2 min scaling lag, and pre-warm before contests.
