# 4 · Elevator — Review

## Requirements

1. Building setup?  
   Multiple elevators, multiple floors.

2. How do users request?  
   Call with direction; choose destination inside.

3. Movement rule?  
   Stop at requests along direction, then reverse.

4. Assignment rule?  
   Replaceable scheduling rule.

5. States?  
   Idle, moving up, moving down, out of service.

6. Doors?  
   Open and close at every stop.

7. Overweight?  
   Elevator must not move.

8. Concurrent requests?  
   Handled without conflicts.

## Classes

9. Core classes?  
   ElevatorInfo, Car, ElevatorState, Elevator, SchedulingStrategy, ElevatorController.

10. What does Car own?  
   Floor, door, load, stops.

11. What does ElevatorState do?  
   Stateless; only decides where to head next.

12. What is ElevatorInfo?  
   Frozen read-only snapshot for the scheduler.

## Methods

13. is_overloaded?  
   Computed: load > capacity.

14. info()?  
   Returns frozen ElevatorInfo(eid, floor, idle).

15. try_reserve refuses when?  
   Already busy or overloaded.

16. What does try_reserve set?  
   The target floor, under a lock.

17. What does step do?  
   One tick: move one floor toward target.

18. On arrival?  
   Target becomes None.

19. Dispatcher.request order?  
   Idle elevators sorted by distance, then eid.

## Patterns and Principles

20. Which patterns?  
   State and Strategy.

21. Scheduler sees what?  
   Read-only copies, then reserves the real elevator.

## State and Flow

22. State transitions?  
   Idle to moving, stops, reverses, back to idle.

23. Out of service reachable from?  
   Any state.

24. Overloaded elevator on step?  
   Doesn't move.

## Concurrency

25. Lock granularity?  
   One lock per elevator.

26. Chosen elevator refuses?  
   Try the next one.

27. None accepts?  
   Return None.

## Extensibility

28. Extension: zones—how?  
   Strategy rank(idle_infos, floor) orders candidates.

29. Default strategy?  
   NearestFirst by distance, then eid.

30. ZonedStrategy order?  
   Zone owners first, then distance, then eid.

31. What stays unchanged?  
   Try, refused, next loop.

32. Smarter scheduling later?  
   New SchedulingStrategy; nothing else changes.

## Trade-offs and Failures

33. One tick does?  
   One action: door, or move one floor.

**Takeaway:** Car owns facts, state decides direction, schedule on snapshots, reserve may refuse.
