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

## Classes

9. Core classes?  
   Problem, TestCase, LanguageSpec, Sandbox, Judge, Submission, queue, Contest, JudgeService, pool.

10. How is a language modeled?  
   Data: file name, compile and run commands.

## Methods

11. Sandbox count?  
   Sandbox.live counts created, not yet destroyed.

12. judge sandbox rule?  
   One per submission; always destroyed in try/finally.

13. Verdict precedence?  
   CE, RE, TLE, MLE, WA; else AC.

14. submit?  
   Records PENDING, enqueues; doesn't judge.

15. process?  
   Judges up to max_n queued, in order.

16. leaderboard?  
   Computed from submissions.

17. Leaderboard order?  
   Most solved, lowest first-AC time sum, name.

18. Users without AC?  
   Still appear.

## Patterns and Principles

19. Which pattern?  
   Queue + workers.

20. Fast half vs slow half?  
   Submit records; worker judges.

## Extensibility

21. Extension: weighted problems-how?  
   scoring.score(solved) passed in.

22. Scoring options?  
   SolvedCount default; Points sums per-difficulty values.

## Trade-offs and Failures

23. Rejudge?  
   Reset to QUEUED, re-enqueue; leaderboard updates itself.

**Takeaway:** Submit enqueues, worker judges in fresh sandbox, leaderboard computed.
