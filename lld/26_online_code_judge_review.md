# 26 · Online Code Judge - Review

## Requirements

1. Problems?  
   Statement, difficulty, tags, test cases.

2. Submission?  
   Any supported language.

3. Execution?  
   Compile and run within time and memory limits.

4. Verdicts?  
   Accepted, wrong answer, TLE, runtime error, compile error.

5. Languages?  
   Easy to add.

6. Processing?  
   Queued; multiple background workers.

7. Isolation?  
   Each submission isolated.

8. Other?  
   Submission history; contest leaderboard by score, time.

9. Out of scope?  
   Problem authoring UI, plagiarism, discussions.

10. Non-functional asks?  
   Isolation, fair queue, fast submit response.

> **Key takeaway:** Requirements: problems with tests and limits, multi-language submissions, compile and run under time/memory limits, standard verdicts, easy language additions, queued background judging, isolation, history and leaderboard.

## Classes

11. Core classes?  
   Problem, TestCase, LanguageSpec, Sandbox, Judge, Submission, queue, Contest, JudgeService, pool.

12. How is a language modeled?  
   Data: file name, compile and run commands.

13. Enums?  
   Verdict (PENDING, AC, WA, TLE, MLE, RE, CE), Difficulty (EASY, MEDIUM, HARD).

14. Key fields?  
   Problem(id, time_limit, memory_limit, tests); Submission(id, user, problem, lang, code, verdict, time); LanguageSpec(name, file, compile, run).

15. Relationships?  
   Problem has many TestCases; Contest has many Problems and Submissions; Submission has one Verdict.

## Public API

16. JudgeService API?  
   submit(user, problem, lang, code) -> id; process(max_n); verdict(id); leaderboard(contest).

> **Key takeaway:** Languages are data (file name, compile and run commands) not classes; Submission carries its verdict; submit just enqueues and returns an id.

## Methods

17. Sandbox count?  
   Sandbox.live counts created, not yet destroyed.

18. judge sandbox rule?  
   One per submission; always destroyed in try/finally.

19. Verdict precedence?  
   CE, RE, TLE, MLE, WA; else AC.

20. submit?  
   Records PENDING, enqueues; doesn't judge.

21. process?  
   Judges up to max_n queued, in order.

22. leaderboard?  
   Computed from submissions.

23. Leaderboard order?  
   Most solved, lowest first-AC time sum, name.

24. Users without AC?  
   Still appear.

> **Key takeaway:** One sandbox per submission, always destroyed in finally; verdict precedence CE, RE, TLE, MLE, WA, else AC; leaderboard computed (solved, then first-AC time, then name) including users with no AC.

## Patterns and Principles

25. Which pattern?  
   Queue + workers.

26. Fast half vs slow half?  
   Submit records; worker judges.

27. SOLID shown?  
   OCP: new language is data; DIP: Judge depends on Sandbox interface.

## State and Flow

28. Submission states?  
   PENDING/QUEUED -> RUNNING -> final verdict; rejudge goes back to QUEUED.

## Concurrency

29. Many workers?  
   Thread-safe queue; each submission taken by one worker; leaderboard computed, no shared counters.

## Extensibility

30. Extension: weighted problems-how?  
   scoring.score(solved) passed in.

31. Scoring options?  
   SolvedCount default; Points sums per-difficulty values.

> **Key takeaway:** Queue + workers split fast submit from slow judging; adding a language is data (OCP) and Judge depends on a Sandbox interface (DIP); no shared counters so many workers stay safe; scoring is injectable.

## Trade-offs and Failures

32. Rejudge?  
   Reset to QUEUED, re-enqueue; leaderboard updates itself.

33. Time and memory limits?  
   Per test, enforced by sandbox (cgroups, timeouts); stop at first failing test.

## Testing

34. How to test?  
   Fake sandbox returns chosen results; assert verdict precedence and sandbox.live == 0.

> **Key takeaway:** Rejudge just re-enqueues and the computed leaderboard updates itself; enforce limits per test via cgroups and timeouts, stop at first failure, and test with a fake sandbox checking precedence and zero live sandboxes.

**Takeaway:** Submit enqueues, worker judges in fresh sandbox, leaderboard computed.
