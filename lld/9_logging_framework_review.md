# 9 · Logging Framework — Review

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

## Classes

8. Core classes?  
   LogEntry, LogLevel, LogFormatter, LogDestination, LogHandler, Clock, Logger, LogManager.

9. Why one handler/destination class for all levels?  
   Level is data, not one class per level.

10. What does each destination own?  
   Its formatter and its lock.

11. Which class is a singleton?  
   Only LogManager.

## Methods

12. Level values?  
   DEBUG 10, INFO 20, WARN 30, ERROR 40.

13. log() writes where?  
   Base problem: every destination with min_level ≤ level.

14. log() returns?  
   Destination names in add order.

15. Unknown level?  
   ValueError.

16. LogManager.get?  
   Always the same Logger.

## Patterns and Principles

17. Which patterns?  
   Chain of Responsibility, Strategy, Singleton.

18. Strategy where?  
   Formatter and destination.

## State and Flow

19. Log call flow?  
   Entry; drop below min; chain; handler writes destinations.

## Concurrency

20. Where are locks?  
   One per destination.

## Extensibility

21. Extension: JSON for some destinations—how?  
   Optional formatter per destination.

22. Default formatter?  
   PlainFormatter, "[LEVEL] msg".

23. JsonFormatter?  
   json.dumps of level and msg.

24. Don't slow the app?  
   Async destination wrapper; nothing else changes.

**Takeaway:** Level as data, destination owns formatter and lock, only manager is singleton.
