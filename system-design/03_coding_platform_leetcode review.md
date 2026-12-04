# Coding Platform - LeetCode — Review

## Key Takeaways to Remember

- **Judge latency target: under 5 seconds**—always put a number on latency.
- **Halting Problem**: you can't detect infinite loops; enforce timeouts externally (kill the container).
- **Enforce limits from the host**: cgroups (--memory, --cpus), seccomp, no-new-privileges, pids.max, no network.
- **Leaderboard = Redis ZSET per competition**; composite score = correct × 10^13 − timestamp.
- **Absorb spikes with SQS**; scale on queue depth, not CPU (CPU lags).
- **Visibility timeout ≈ 2x worst-case runtime**, DLQ after 3 attempts, pre-warm for scheduled contests.

## Key Takeaways

### Requirements

1. **Q:** When should latency be a non-functional requirement?
   A: When users wait on a result, like code judges, search, or checkout.

2. **Q:** What latency target suits a coding judge?
   A: Under 5 seconds for submission results.

3. **Q:** What goes wrong without a latency requirement here?
   A: Design might treat submissions as low-priority background jobs, not near-real-time.

4. **Q:** Why attach a number to latency?
   A: "Low latency" is too vague; a number justifies queue limits, worker scaling, timeouts.

### Core Entities

5. **Q:** What are the four core entities for LeetCode?
   A: User, Problem, Submission, and Competition.

6. **Q:** Which table is most write-heavy?
   A: Submission; every code run and final submit generates a row.

7. **Q:** Why include Competition as an entity?
   A: Shows product awareness beyond bare-minimum CRUD.

### API

8. **Q:** Should a POST create URL include the new resource's ID?
   A: No; use POST /problems/:problemId/submissions and let the server generate the ID.

9. **Q:** Do runtime and memory usage belong in the request body?
   A: No; they're computed server-side, so they belong in the response.

10. **Q:** Rule of thumb for request body fields?
    A: Include only values the client could know before the server processes the request.

11. **Q:** How should large list responses be wrapped?
    A: In a pagination object like { items, total, page }, not a raw array.

12. **Q:** What should a leaderboard entry include?
    A: Rank, score, submission time, and user info, avoiding follow-up calls.

### High Level Design

13. **Q:** GET vs POST usage?
    A: GET to fetch a resource; POST to create or modify one.

14. **Q:** How should fetching problem details look?
    A: GET /problems/{id}.

15. **Q:** What steps does the execution service follow on submit?
    A: Fetch test cases, run each in an isolated container, write pass/fail to Submissions.

16. **Q:** How is a Redis leaderboard modeled?
    A: Sorted set per competition; member is user ID, score is competition score.

17. **Q:** Complexity of sorted set inserts and rank lookups?
    A: O(log N).

18. **Q:** Why use Redis for the leaderboard?
    A: Update rank every submission and serve top N without requerying the database.

### Deep Dives

19. **Q:** Can static analysis detect infinite loops?
    A: No; it's mathematically impossible (the Halting Problem).

20. **Q:** How do you stop infinite loops then?
    A: Enforce timeouts externally via a maximum container lifetime; kill after fixed duration.

21. **Q:** Which Docker flags cap resources?
    A: --memory caps RAM; --cpus caps CPU.

22. **Q:** Why are Docker resource flags safe for untrusted code?
    A: Set outside the container, so user code cannot bypass or modify them.

23. **Q:** What Redis key naming is used for leaderboards? (conflict)
    A: Takeaways: leaderboard:{competitionId}; My Answers: competition:{competitionId}:leaderboard.

24. **Q:** How do you get the top 100 users?
    A: ZREVRANGE on the competition key, 0 99.

25. **Q:** How do you get a user's rank?
    A: ZREVRANK on the competition key with the userId, O(log N).

26. **Q:** Complexity of fetching top 100? (conflict)
    A: Takeaways say O(log N); My Answers say O(log N + 100).

27. **Q:** Queue depth vs CPU for auto-scaling workers?
    A: Queue depth; CPU is lagging, climbing only after workers are overwhelmed.

28. **Q:** Common queue-based scaling pattern?
    A: One worker per N visible messages, scaling proportionally to demand.

## My Answers

### High Level Design

29. **Q:** How is a problem fetched with a code stub?
    A: GET with problemId and optional language; server returns details plus language stub.

30. **Q:** What happens if no language is specified?
    A: A default language stub is returned.

31. **Q:** Where does submitted code run?
    A: Isolated Docker containers or serverless functions pre-configured with runtimes.

32. **Q:** What results are collected per run?
    A: Correctness, runtime, and memory usage.

33. **Q:** How is the leaderboard sorted?
    A: By correct submissions; ties by timestamp of last correct submission.

### Deep Dives

34. **Q:** What are the main isolation and security measures?
    A: Timeouts, CPU/memory bounds, read-only filesystem, disabled network, isolated containers.

35. **Q:** Why limit CPU and memory?
    A: Prevent resource exhaustion and potential denial-of-service attacks.

36. **Q:** Why disable network access?
    A: Prevents unauthorized external communications.

37. **Q:** Why enforce limits outside the container?
    A: Anything inside the container is reachable by user code and untrustworthy.

38. **Q:** What Linux mechanism enforces CPU and memory limits?
    A: cgroups, configured by the container runtime on the host before user code starts.

39. **Q:** What happens on exceeding memory limit?
    A: The kernel OOM-kills the process.

40. **Q:** What happens on tight CPU loops?
    A: The cgroup CPU controller throttles it.

41. **Q:** Why can't user code raise its own limits?
    A: It runs as an unprivileged user with no capability to modify cgroups.

42. **Q:** How is the timeout enforced?
    A: Execution Service tracks start time externally and issues docker kill/SIGKILL at deadline.

43. **Q:** What does seccomp do here?
    A: Restricts syscalls, blocking e.g. ptrace, mount, or container-escape calls.

44. **Q:** What does no-new-privileges prevent?
    A: Privilege escalation via setuid binaries.

45. **Q:** How are fork bombs handled?
    A: Set pids.max in the cgroup to cap total processes.

46. **Q:** How is near real-time leaderboard delivered?
    A: Redis sorted sets plus client polling every few seconds, updating the DOM.

47. **Q:** Why polling instead of SSE/WebSocket?
    A: Persistent connection overhead is overkill; every few seconds is real-time enough.

48. **Q:** What scale is the leaderboard design sized for?
    A: 100k users per competition.

49. **Q:** How are correct count and tiebreak encoded in one score?
    A: score = correct_submissions × 10^13 − last_correct_timestamp_ms.

50. **Q:** Why the 10^13 multiplier?
    A: One more correct submission always outweighs any timestamp difference.

51. **Q:** Why subtract the timestamp?
    A: Earlier finishers get higher scores when correct counts tie.

52. **Q:** How do you return a user's actual score?
    A: ZSCORE alongside ZREVRANK.

53. **Q:** How do you show 10 users above and below me?
    A: Get rank via ZREVRANK, compute window, call ZREVRANGE on that range.

54. **Q:** How is a score updated?
    A: ZADD, atomically inserting or updating the member's score.

55. **Q:** How is the sorted set sharded?
    A: By competition (one key each), not within one; 100k members fits one node.

56. **Q:** Limitations of the composite score?
    A: Assumes timestamps below 10^13 ms and no third tiebreaker like runtime.

57. **Q:** How are submission spikes handled without drops?
    A: Buffer submissions in SQS; horizontally scaled containers pull from the queue.

58. **Q:** What does queueing change about the API?
    A: It's async; clients poll GET /submissions/:id every second for status.

59. **Q:** What does the status endpoint return before completion?
    A: A 'processing' status.

60. **Q:** What SQS long-poll wait time is used?
    A: 20 seconds.

61. **Q:** Why long polling?
    A: Workers block instead of busy-polling, reducing wasted CPU and SQS request costs.

62. **Q:** How many messages per receive?
    A: Small batch, say 10, processed sequentially.

63. **Q:** How is visibility timeout set?
    A: ~2x worst-case execution time (e.g., 30s execution → 60–90s timeout).

64. **Q:** What happens if a worker dies mid-processing?
    A: Message becomes visible again and another worker picks it up.

65. **Q:** Which metric triggers auto-scaling?
    A: ApproximateNumberOfMessagesVisible CloudWatch metric.

66. **Q:** Why fast scale-up but slow scale-down?
    A: Scaling up is cheap and time-critical; scaling down too fast thrashes capacity.

67. **Q:** Example scale-up threshold?
    A: More than 100 messages per existing worker.

68. **Q:** How are container hosts protected from overload?
    A: Cap concurrent executions per host (typically 2–4); worker refuses messages at capacity.

69. **Q:** What does a DLQ do here?
    A: After 3 failed attempts, submissions go to DLQ for inspection, not retried forever.

70. **Q:** How long is auto-scaling lag?
    A: Typically 1–2 minutes for new hosts.

71. **Q:** How is scaling lag tolerated?
    A: Queue absorbs it; users see "processing" instead of failures.

72. **Q:** How do you eliminate lag for scheduled contests?
    A: Pre-warm the fleet before start time.
