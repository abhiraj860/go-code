# Low Level Design: Concurrency Reference Guide — Review

## Part 1: Concurrency Fundamentals & The Primitive Toolbox

### Introduction to Concurrency in LLD

1. **Q:** What is concurrency?
   A: Multiple threads making progress with overlapping timeframes within a single process.

2. **Q:** LLD concurrency vs distributed concurrency?
   A: LLD focuses on single-process shared-memory multithreading, not multiple nodes.

3. **Q:** What are the two LLD concurrency scenarios?
   A: Existing LLD problems getting harder, and concurrency-centric infrastructure.

4. **Q:** Give concurrency-centric infrastructure examples.
   A: Thread pools, connection pools, rate limiters, task schedulers, download managers.

5. **Q:** What goes wrong without synchronization?
   A: Corrupted data, lost updates, starvation, memory exhaustion, and deadlocks.

### Memory Model & Interleaving Fundamentals

6. **Q:** What is a process?
   A: OS-isolated container with private virtual address space, file descriptors, security contexts.

7. **Q:** What does a thread keep private?
   A: Program Counter, CPU register set, and call stack.

8. **Q:** What do threads share?
   A: Heap memory, globals, static data, and open handles.

9. **Q:** Why is thread execution nondeterministic?
   A: OS scheduling interrupts threads at unpredictable intervals, parallel or time-sliced.

10. **Q:** Why isn't `count++` atomic?
    A: It expands to read into register, compute, write back to memory.

11. **Q:** What causes race conditions at machine level?
    A: Context switches between those machine instructions.

12. **Q:** How do JavaScript/TypeScript handle concurrency?
    A: Single main thread with an event loop and async I/O callbacks.

13. **Q:** What does Python's GIL prevent?
    A: Parallel bytecode execution of native threads on CPU-bound work.

14. **Q:** Why do Python threads still need concurrency primitives?
    A: Threads release the GIL during I/O, so I/O-bound work runs concurrently.

15. **Q:** How do you get CPU-bound parallelism in Python?
    A: Use `multiprocessing`.

### The Concurrency Primitive Toolbox

16. **Q:** What are atomics?
    A: Lock-free single-variable updates via uninterruptible CPU instructions like CAS.

17. **Q:** Atomics use cases?
    A: Counters, state flags, hit metrics, simple statistics.

18. **Q:** Limitation of atomics?
    A: Can't maintain invariants spanning multiple fields or multi-step conditions.

19. **Q:** What does a lock (mutex) enforce?
    A: Mutual exclusion; only one thread in the critical section at a time.

20. **Q:** Lock use cases?
    A: Multi-field invariants, check-then-act, read-modify-write on complex objects.

21. **Q:** Lock variants?
    A: Coarse-grained, fine-grained, read-write (shared-exclusive).

22. **Q:** How does a semaphore work?
    A: Permit counter initialized to N; acquire blocks at zero until released.

23. **Q:** Where must semaphore release go?
    A: In a finally block.

24. **Q:** Semaphore use cases?
    A: Throttling concurrent operation counts and aggregate resource budgets.

25. **Q:** What does a condition variable's wait() do?
    A: Atomically releases the lock and sleeps until notify()/notify_all().

26. **Q:** Why use condition variables?
    A: Threads sleep efficiently without burning CPU waiting for a predicate.

27. **Q:** What is a blocking queue?
    A: Thread-safe queue plus condition variables for producer-consumer handoff.

28. **Q:** When do blocking queue put/get block?
    A: put blocks when full (backpressure); get blocks when empty.

### Language Reference Matrix

29. **Q:** Java lock vs Go lock?
    A: Java: synchronized/ReentrantLock; Go: sync.Mutex.

30. **Q:** Read-write lock in Go and C++?
    A: Go sync.RWMutex; C++ std::shared_mutex.

31. **Q:** Does Python have a built-in read-write lock?
    A: No; third-party (readerwriterlock).

32. **Q:** Blocking queue equivalents in Java and Go?
    A: Java LinkedBlockingQueue; Go buffered channel.

33. **Q:** Concurrent map in Java and Go?
    A: Java ConcurrentHashMap; Go sync.Map.

34. **Q:** What replaces blocking queues and condition variables in Go?
    A: Channels (select + buffered channels).

35. **Q:** How does C++ get a blocking queue?
    A: Manual composition of std::mutex + std::condition_variable, or Intel TBB.

36. **Q:** Atomic integer in Java, Go, C++?
    A: AtomicInteger, sync/atomic, std::atomic.

### Categorization of Concurrency Problems

37. **Q:** What are the three concurrency problem categories?
    A: Correctness, Coordination, and Scarcity.

38. **Q:** Correctness: issue and solutions?
    A: Shared mutable state corruption; locks, atomics, thread confinement.

39. **Q:** Coordination: issue and solutions?
    A: Sequencing/handoff; blocking queues, wait/notify, actor model.

40. **Q:** Scarcity: issue and solutions?
    A: Demand exceeds supply; semaphores and resource pools.

## Part 2: Concurrency Correctness

### Primary Failure Modes

41. **Q:** What is a check-then-act race?
    A: State changes between checking a condition and acting on it.

42. **Q:** How is a check-then-act rate limiter fixed?
    A: Coarse-grained lock around both check and update.

43. **Q:** How does check-then-act break a singleton?
    A: Two threads see instance == null and both instantiate it.

44. **Q:** How does check-then-act break an LRU cache?
    A: Two threads see size 999 of 1000; both add, reaching 1001.

45. **Q:** What is a read-modify-write race?
    A: Threads read, compute, and write back, overwriting each other—lost updates.

46. **Q:** Why is `+=` unsafe?
    A: It's three steps: read memory, add in register, write memory.

47. **Q:** Example of read-modify-write loss?
    A: Two deposits read the same balance; one write erases the other.

### Five Solutions for Correctness

48. **Q:** What is coarse-grained locking?
    A: One unified lock guarding all shared state in a subsystem.

49. **Q:** Two coarse-lock anti-patterns?
    A: Releasing the lock too early; using different locks for check and update.

50. **Q:** Coarse-grained locking trade-off?
    A: Simple and safe, but serializes everything; bottleneck under high contention.

51. **Q:** What does a read-write lock allow?
    A: Unlimited concurrent readers; exclusive access for writers.

52. **Q:** When do read-write locks lose to mutexes?
    A: Balanced 50/50 workloads, due to lock management overhead.

53. **Q:** What is fine-grained locking?
    A: Per-sub-resource locks (e.g., per seat) for parallelism on non-overlapping resources.

54. **Q:** What causes deadlock with fine-grained locks?
    A: Multi-resource operations acquiring locks in opposite orders.

55. **Q:** How is lock-order deadlock prevented?
    A: Sort resource IDs to enforce a consistent acquisition order.

56. **Q:** How does a CAS loop work?
    A: Read, compute, attempt CAS; retry if another thread changed the value.

57. **Q:** When do atomics fail for correctness?
    A: When multiple fields must stay in sync; use locks.

58. **Q:** What is thread confinement?
    A: Each data slice owned by one thread; no synchronization needed.

59. **Q:** Thread confinement examples?
    A: Redis/Dragonfly key-space partitioning, Akka actors, per-thread DB connections.

### Correctness Decision Tree

60. **Q:** No concurrent shared mutable state—what's needed?
    A: No synchronization (thread confinement / immutable state).

61. **Q:** Single variable, no multi-field invariants?
    A: Atomic variables / lock-free CAS loops.

62. **Q:** Read-dominated workload (>90% reads)?
    A: Read-write locks.

63. **Q:** High throughput across fine-grained resources?
    A: Fine-grained locks with strict lock ordering.

64. **Q:** Otherwise?
    A: Coarse-grained mutex.

## Part 3: Thread Coordination & Asynchronous Work

### Coordination Anti-Patterns

65. **Q:** What's wrong with busy-waiting?
    A: Spinning burns 100% CPU, starving worker threads.

66. **Q:** What's wrong with sleep-polling?
    A: Adds artificial latency, e.g., up to 100ms with sleep(0.1).

### Shared State Coordination

67. **Q:** Why test predicates in a while loop?
    A: Guards against spurious wakeups and races before lock re-acquisition.

68. **Q:** Why separate "not full" and "not empty" conditions?
    A: Avoid waking the wrong thread group (thundering herd/wasted wakeups).

69. **Q:** What does a bounded blocking queue provide?
    A: Safe work transfer with backpressure at capacity.

70. **Q:** How do thread interrupts shut down workers?
    A: Raise InterruptedException in blocked threads; restore interrupt status if caught.

71. **Q:** How do poll-timeouts shut down workers?
    A: get(timeout=0.1), then check an atomic shutdown flag.

72. **Q:** What is the poison pill pattern?
    A: Sentinel object; worker re-enqueues it for peers and terminates.

### Message Passing Coordination: The Actor Model

73. **Q:** What is the Actor Model?
    A: Isolated entities with private mailboxes, processing messages sequentially via async passing.

74. **Q:** What does the Actor Model eliminate?
    A: Shared state locks inside actor logic.

75. **Q:** Blocking queue vs Actor Model?
    A: Queue for simple handoffs; actors for many independent stateful entities.

76. **Q:** Actor Model example uses?
    A: Chat sessions, game rooms, order books, distributed components.

### Common Coordination Use Cases

77. **Q:** Why offload work asynchronously?
    A: Keep API response times in milliseconds for slow tasks like email or PDFs.

78. **Q:** How are bursty spikes handled?
    A: Bounded queue absorbs spikes; workers process at a steady rate.

79. **Q:** What happens when the burst queue is full?
    A: Timed put fails; reject with HTTP 503.

### Coordination Decision Tree

80. **Q:** Simple async handoff → ?
    A: Bounded blocking queue.

81. **Q:** Absorbing bursty spikes → ?
    A: Bounded queue with timeout rejection (HTTP 503).

82. **Q:** Many independent stateful entities → ?
    A: Actor model with private mailboxes.

## Part 4: Scarcity Management & Resource Allocation

### Two Main Solution Mechanisms

83. **Q:** When use semaphores for scarcity?
    A: Limiting operations when no stateful objects are handed out.

84. **Q:** When use resource pools?
    A: Holding and reusing concrete stateful objects like DB connections or GPU contexts.

85. **Q:** How is a resource pool implemented?
    A: Blocking queue pre-filled with objects; acquire gets, release puts.

86. **Q:** Why use timeout-based acquisition?
    A: Prevent threads hanging on pool exhaustion; fail fast with HTTP 503.

### Four Scarcity Patterns

87. **Q:** Pattern 1: limiting concurrent operations?
    A: Semaphore caps parallel un-pooled work, e.g., 3 parallel downloads.

88. **Q:** Pattern 2: limiting aggregate resource consumption?
    A: Unit-based permits (e.g., MBs) via condition variable budget.

89. **Q:** Pattern 3: reusing expensive objects?
    A: Pool objects costly in CPU, memory, or OS handles.

90. **Q:** What is work stealing?
    A: Idle workers steal from the tail of busy workers' local deques.

91. **Q:** Work stealing examples?
    A: Java ForkJoinPool and the Go scheduler.

92. **Q:** What does batching achieve?
    A: Amortizes lock acquisition overhead and network roundtrips.

93. **Q:** What is adaptive pool sizing?
    A: Expand under demand, contract when idle (e.g., HikariCP, pgbouncer).

### Scarcity Decision Tree

94. **Q:** Variable resource units (MBs) → ?
    A: Semaphore/condition variable with unit permits.

95. **Q:** Uneven task durations → ?
    A: Work stealing with per-worker deques.

96. **Q:** Dynamic demand over time → ?
    A: Adaptive pool sizing.

## Part 5: Production Guidelines & Best Practices

97. **Q:** Why always bound queues?
    A: Unbounded queues risk OutOfMemoryError under heavy load.

98. **Q:** Where should locks be released?
    A: In finally blocks or context managers, guaranteeing release on exceptions.

99. **Q:** How to avoid blocking forever on request paths?
    A: Timed acquisitions returning HTTP 503 on exhaustion.

100. **Q:** Coarse or fine-grained locks by default?
     A: Simple mutexes unless contention demands fine-grained; avoids deadlocks and premature complexity.

**Takeaway:** Classify the problem—correctness (locks/atomics/confinement), coordination (queues/actors), or scarcity (semaphores/pools)—and always bound, time out, and release in finally.
