# Low Level Design: Concurrency Reference Guide - Review

## Part 1: Concurrency Fundamentals & The Primitive Toolbox

### Introduction to Concurrency in LLD

1. What is concurrency?  
   Multiple threads making progress with overlapping timeframes within a single process.

2. LLD concurrency vs distributed concurrency?  
   LLD focuses on single-process shared-memory multithreading, not multiple nodes.

3. What are the two LLD concurrency scenarios?  
   Existing LLD problems getting harder, and concurrency-centric infrastructure.

4. Give concurrency-centric infrastructure examples.  
   Thread pools, connection pools, rate limiters, task schedulers, download managers.

5. What goes wrong without synchronization?  
   Corrupted data, lost updates, starvation, memory exhaustion, and deadlocks.

### Memory Model & Interleaving Fundamentals

6. What is a process?  
   OS-isolated container with private virtual address space, file descriptors, security contexts.

7. What does a thread keep private?  
   Program Counter, CPU register set, and call stack.

8. What do threads share?  
   Heap memory, globals, static data, and open handles.

9. Why is thread execution nondeterministic?  
   OS scheduling interrupts threads at unpredictable intervals, parallel or time-sliced.

10. Why isn't `count++` atomic?  
    It expands to read into register, compute, write back to memory.

11. What causes race conditions at machine level?  
    Context switches between those machine instructions.

12. How do JavaScript/TypeScript handle concurrency?  
    Single main thread with an event loop and async I/O callbacks.

13. What does Python's GIL prevent?  
    Parallel bytecode execution of native threads on CPU-bound work.

14. Why do Python threads still need concurrency primitives?  
    Threads release the GIL during I/O, so I/O-bound work runs concurrently.

15. How do you get CPU-bound parallelism in Python?  
    Use `multiprocessing`.

> **Key takeaway:** LLD concurrency is single-process shared memory: threads share heap and globals but keep their own PC, registers and stack; scheduling is nondeterministic and count++ is read-compute-write, so context switches cause races; know JS's event loop and Python's GIL (threads for I/O, multiprocessing for CPU).

### The Concurrency Primitive Toolbox

16. What are atomics?  
    Lock-free single-variable updates via uninterruptible CPU instructions like CAS.

17. Atomics use cases?  
    Counters, state flags, hit metrics, simple statistics.

18. Limitation of atomics?  
    Can't maintain invariants spanning multiple fields or multi-step conditions.

19. What does a lock (mutex) enforce?  
    Mutual exclusion; only one thread in the critical section at a time.

20. Lock use cases?  
    Multi-field invariants, check-then-act, read-modify-write on complex objects.

21. Lock variants?  
    Coarse-grained, fine-grained, read-write (shared-exclusive).

22. How does a semaphore work?  
    Permit counter initialized to N; acquire blocks at zero until released.

23. Where must semaphore release go?  
    In a finally block.

24. Semaphore use cases?  
    Throttling concurrent operation counts and aggregate resource budgets.

25. What does a condition variable's wait() do?  
    Atomically releases the lock and sleeps until notify()/notify_all().

26. Why use condition variables?  
    Threads sleep efficiently without burning CPU waiting for a predicate.

27. What is a blocking queue?  
    Thread-safe queue plus condition variables for producer-consumer handoff.

28. When do blocking queue put/get block?  
    put blocks when full (backpressure); get blocks when empty.

> **Key takeaway:** Know the primitives: atomics (CAS, single variables only), mutexes for multi-field invariants and check-then-act, read-write locks, semaphores (release in finally) for throttling, condition variables that release the lock while waiting, and blocking queues for producer-consumer backpressure.

### Language Reference Matrix

29. Java lock vs Go lock?  
    Java: synchronized/ReentrantLock; Go: sync.Mutex.

30. Read-write lock in Go and C++?  
    Go sync.RWMutex; C++ std::shared_mutex.

31. Does Python have a built-in read-write lock?  
    No; third-party (readerwriterlock).

32. Blocking queue equivalents in Java and Go?  
    Java LinkedBlockingQueue; Go buffered channel.

33. Concurrent map in Java and Go?  
    Java ConcurrentHashMap; Go sync.Map.

34. What replaces blocking queues and condition variables in Go?  
    Channels (select + buffered channels).

35. How does C++ get a blocking queue?  
    Manual composition of std::mutex + std::condition_variable, or Intel TBB.

36. Atomic integer in Java, Go, C++?  
    AtomicInteger, sync/atomic, std::atomic.

> **Key takeaway:** Know the language equivalents: Java synchronized/ReentrantLock, LinkedBlockingQueue, ConcurrentHashMap, AtomicInteger; Go sync.Mutex/RWMutex, buffered channels with select, sync.Map, sync/atomic; C++ std::mutex, shared_mutex, condition_variable, std::atomic.

### Categorization of Concurrency Problems

37. What are the three concurrency problem categories?  
    Correctness, Coordination, and Scarcity.

38. Correctness: issue and solutions?  
    Shared mutable state corruption; locks, atomics, thread confinement.

39. Coordination: issue and solutions?  
    Sequencing/handoff; blocking queues, wait/notify, actor model.

40. Scarcity: issue and solutions?  
    Demand exceeds supply; semaphores and resource pools.

## Part 2: Concurrency Correctness

### Primary Failure Modes

41. What is a check-then-act race?  
    State changes between checking a condition and acting on it.

42. How is a check-then-act rate limiter fixed?  
    Coarse-grained lock around both check and update.

43. How does check-then-act break a singleton?  
    Two threads see instance == null and both instantiate it.

44. How does check-then-act break an LRU cache?  
    Two threads see size 999 of 1000; both add, reaching 1001.

45. What is a read-modify-write race?  
    Threads read, compute, and write back, overwriting each other-lost updates.

46. Why is `+=` unsafe?  
    It's three steps: read memory, add in register, write memory.

47. Example of read-modify-write loss?  
    Two deposits read the same balance; one write erases the other.

> **Key takeaway:** Classify problems as correctness (locks, atomics, confinement), coordination (queues, wait/notify, actors) or scarcity (semaphores, pools); spot check-then-act races (rate limiter, singleton, LRU size) and read-modify-write lost updates (+=, bank deposits).

### Five Solutions for Correctness

48. What is coarse-grained locking?  
    One unified lock guarding all shared state in a subsystem.

49. Two coarse-lock anti-patterns?  
    Releasing the lock too early; using different locks for check and update.

50. Coarse-grained locking trade-off?  
    Simple and safe, but serializes everything; bottleneck under high contention.

51. What does a read-write lock allow?  
    Unlimited concurrent readers; exclusive access for writers.

52. When do read-write locks lose to mutexes?  
    Balanced 50/50 workloads, due to lock management overhead.

53. What is fine-grained locking?  
    Per-sub-resource locks (e.g., per seat) for parallelism on non-overlapping resources.

54. What causes deadlock with fine-grained locks?  
    Multi-resource operations acquiring locks in opposite orders.

55. How is lock-order deadlock prevented?  
    Sort resource IDs to enforce a consistent acquisition order.

56. How does a CAS loop work?  
    Read, compute, attempt CAS; retry if another thread changed the value.

57. When do atomics fail for correctness?  
    When multiple fields must stay in sync; use locks.

58. What is thread confinement?  
    Each data slice owned by one thread; no synchronization needed.

59. Thread confinement examples?  
    Redis/Dragonfly key-space partitioning, Akka actors, per-thread DB connections.

> **Key takeaway:** Coarse locks are simple but serialize everything (don't release early or split check and update across locks); read-write locks help read-heavy loads; fine-grained locks need sorted acquisition order to avoid deadlock; CAS loops only fit single variables; thread confinement removes synchronization entirely.

### Correctness Decision Tree

60. No concurrent shared mutable state-what's needed?  
    No synchronization (thread confinement / immutable state).

61. Single variable, no multi-field invariants?  
    Atomic variables / lock-free CAS loops.

62. Read-dominated workload (>90% reads)?  
    Read-write locks.

63. High throughput across fine-grained resources?  
    Fine-grained locks with strict lock ordering.

64. Otherwise?  
    Coarse-grained mutex.

## Part 3: Thread Coordination & Asynchronous Work

### Coordination Anti-Patterns

65. What's wrong with busy-waiting?  
    Spinning burns 100% CPU, starving worker threads.

66. What's wrong with sleep-polling?  
    Adds artificial latency, e.g., up to 100ms with sleep(0.1).

> **Key takeaway:** Decision ladder: no shared mutable state needs nothing, single variable uses atomics, >90% reads use RW locks, many independent resources use fine-grained ordered locks, otherwise a coarse mutex; never busy-wait or sleep-poll.

### Shared State Coordination

67. Why test predicates in a while loop?  
    Guards against spurious wakeups and races before lock re-acquisition.

68. Why separate "not full" and "not empty" conditions?  
    Avoid waking the wrong thread group (thundering herd/wasted wakeups).

69. What does a bounded blocking queue provide?  
    Safe work transfer with backpressure at capacity.

70. How do thread interrupts shut down workers?  
    Raise InterruptedException in blocked threads; restore interrupt status if caught.

71. How do poll-timeouts shut down workers?  
    get(timeout=0.1), then check an atomic shutdown flag.

72. What is the poison pill pattern?  
    Sentinel object; worker re-enqueues it for peers and terminates.

> **Key takeaway:** Always wait in a while loop (spurious wakeups), use separate not_full/not_empty conditions, bound queues for backpressure, and shut workers down via interrupts, poll timeouts with a shutdown flag, or poison pills.

### Message Passing Coordination: The Actor Model

73. What is the Actor Model?  
    Isolated entities with private mailboxes, processing messages sequentially via async passing.

74. What does the Actor Model eliminate?  
    Shared state locks inside actor logic.

75. Blocking queue vs Actor Model?  
    Queue for simple handoffs; actors for many independent stateful entities.

76. Actor Model example uses?  
    Chat sessions, game rooms, order books, distributed components.

### Common Coordination Use Cases

77. Why offload work asynchronously?  
    Keep API response times in milliseconds for slow tasks like email or PDFs.

78. How are bursty spikes handled?  
    Bounded queue absorbs spikes; workers process at a steady rate.

79. What happens when the burst queue is full?  
    Timed put fails; reject with HTTP 503.

> **Key takeaway:** Actors give each entity a private mailbox processed sequentially, removing locks (chat rooms, game rooms, order books); offload slow work asynchronously and let a bounded queue absorb bursts, rejecting with 503 when full.

### Coordination Decision Tree

80. Simple async handoff → ?  
    Bounded blocking queue.

81. Absorbing bursty spikes → ?  
    Bounded queue with timeout rejection (HTTP 503).

82. Many independent stateful entities → ?  
    Actor model with private mailboxes.

## Part 4: Scarcity Management & Resource Allocation

### Two Main Solution Mechanisms

83. When use semaphores for scarcity?  
    Limiting operations when no stateful objects are handed out.

84. When use resource pools?  
    Holding and reusing concrete stateful objects like DB connections or GPU contexts.

85. How is a resource pool implemented?  
    Blocking queue pre-filled with objects; acquire gets, release puts.

86. Why use timeout-based acquisition?  
    Prevent threads hanging on pool exhaustion; fail fast with HTTP 503.

> **Key takeaway:** Use bounded queues for handoffs and bursts, actors for many stateful entities, semaphores when limiting operations without handing out objects, and resource pools (pre-filled blocking queues with timed acquire) for reusable objects like DB connections.

### Four Scarcity Patterns

87. Pattern 1: limiting concurrent operations?  
    Semaphore caps parallel un-pooled work, e.g., 3 parallel downloads.

88. Pattern 2: limiting aggregate resource consumption?  
    Unit-based permits (e.g., MBs) via condition variable budget.

89. Pattern 3: reusing expensive objects?  
    Pool objects costly in CPU, memory, or OS handles.

90. What is work stealing?  
    Idle workers steal from the tail of busy workers' local deques.

91. Work stealing examples?  
    Java ForkJoinPool and the Go scheduler.

92. What does batching achieve?  
    Amortizes lock acquisition overhead and network roundtrips.

93. What is adaptive pool sizing?  
    Expand under demand, contract when idle (e.g., HikariCP, pgbouncer).

> **Key takeaway:** Scarcity patterns: semaphores cap concurrent operations, unit-based permits cap aggregate budgets, pools reuse expensive objects; work stealing balances uneven tasks (ForkJoinPool, Go scheduler), batching amortizes lock and network cost, and adaptive pools resize with demand.

### Scarcity Decision Tree

94. Variable resource units (MBs) → ?  
    Semaphore/condition variable with unit permits.

95. Uneven task durations → ?  
    Work stealing with per-worker deques.

96. Dynamic demand over time → ?  
    Adaptive pool sizing.

## Part 5: Production Guidelines & Best Practices

97. Why always bound queues?  
    Unbounded queues risk OutOfMemoryError under heavy load.

98. Where should locks be released?  
    In finally blocks or context managers, guaranteeing release on exceptions.

99. How to avoid blocking forever on request paths?  
    Timed acquisitions returning HTTP 503 on exhaustion.

100. Coarse or fine-grained locks by default?  
     Simple mutexes unless contention demands fine-grained; avoids deadlocks and premature complexity.

> **Key takeaway:** Match tools to needs (unit permits, work stealing, adaptive pools), always bound queues, release locks in finally or context managers, use timed acquisition returning 503 on request paths, and default to simple mutexes until contention proves otherwise.

**Takeaway:** Classify the problem-correctness (locks/atomics/confinement), coordination (queues/actors), or scarcity (semaphores/pools)-and always bound, time out, and release in finally.
