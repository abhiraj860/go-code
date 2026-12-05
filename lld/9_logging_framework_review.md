# 9 · Logging Framework - Review

## Requirements

1. Levels?  
   Multiple severity levels.

2. Minimum level?  
   Messages below it ignored.

3. Destinations?  
   Console, file, database at once; easy to add.

4. Entry contents?  
   Timestamp, level, message; replaceable format.

5. Handler chain?  
   Design card: each handler deals with its own level.

6. Global access?  
   Same config reachable everywhere.

7. Threads?  
   Safe from multiple threads.

8. Out of scope?  
   Log search UI, shipping to remote stores.

9. Non-functional asks?  
   Low overhead on caller, never lose ordering per destination, thread safe.

> **Key takeaway:** Requirements: severity levels with a minimum filter, multiple pluggable destinations, replaceable format, global config access, thread safety, low caller overhead, and per-destination ordering.

## Classes

10. Core classes?  
   LogEntry, LogLevel, LogFormatter, LogDestination, LogHandler, Clock, Logger, LogManager.

11. Why one handler/destination class for all levels?  
   Level is data, not one class per level.

12. What does each destination own?  
   Its formatter and its lock.

13. Which class is a singleton?  
   Only LogManager.

14. Key fields?  
   LogEntry(time, level, message, source); LogDestination(name, min_level, formatter, lock).

15. Relationships?  
   LogManager has one Logger; Logger has many destinations (or a handler chain).

16. Interfaces vs concrete?  
   LogFormatter and LogDestination interfaces; Console, File, Database concrete.

> **Key takeaway:** Level is data, not a class per level; each destination owns its formatter and lock; only LogManager is a singleton; formatter and destination are interfaces.

## Public API

17. Logger API?  
   debug/info/warn/error(msg); log(level, msg) -> names; add_destination(dest); set_min_level(level).

## Methods

18. Level values?  
   DEBUG 10, INFO 20, WARN 30, ERROR 40.

19. log() writes where?  
   Base problem: every destination with min_level ≤ level.

20. log() returns?  
   Destination names in add order.

21. Unknown level?  
   ValueError.

22. LogManager.get?  
   Always the same Logger.

> **Key takeaway:** Levels are numeric (DEBUG 10 to ERROR 40), log writes to every destination with min_level at or below the entry's level, unknown levels raise, and LogManager.get always returns the same Logger.

## Patterns and Principles

23. Which patterns?  
   Chain of Responsibility, Strategy, Singleton.

24. Strategy where?  
   Formatter and destination.

25. SOLID shown?  
   OCP: new destination or format without edits; SRP: formatter formats, destination writes.

26. Chain vs simple loop?  
   Chain lets each handler decide to pass on; loop is simpler when all destinations get same entry.

## State and Flow

27. Log call flow?  
   Entry; drop below min; chain; handler writes destinations.

## Concurrency

28. Where are locks?  
   One per destination.

> **Key takeaway:** Chain of Responsibility, Strategy (formatter, destination) and Singleton; know when a simple loop beats a chain; flow is build entry, drop below min, dispatch, with one lock per destination.

## Extensibility

29. Extension: JSON for some destinations-how?  
   Optional formatter per destination.

30. Default formatter?  
   PlainFormatter, "[LEVEL] msg".

31. JsonFormatter?  
   json.dumps of level and msg.

32. Don't slow the app?  
   Async destination wrapper; nothing else changes.

## Trade-offs and Failures

33. Async logging cost?  
   Faster caller, but entries can be lost on crash; bounded queue needs drop or block rule.

34. File keeps growing?  
   Rotating file destination by size or day.

35. Destination fails?  
   Catch and continue to others; never crash the app.

## Testing

36. How to test?  
   Inject Clock; in-memory destination collects strings; assert filtering by level.

> **Key takeaway:** Per-destination formatters (plain default, JSON optional), async wrapper trades speed for possible loss on crash, rotate files, never let a failing destination crash the app, and test with an injected clock and in-memory destination.

**Takeaway:** Level as data, destination owns formatter and lock, only manager is singleton.
