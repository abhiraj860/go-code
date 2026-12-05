# 4 · Elevator - Review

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

9. Out of scope?  
   Weight sensors detail, VIP mode, destination dispatch panels.

10. Non-functional asks?  
   Low wait time, never move overloaded, safe under concurrent calls.

> **Key takeaway:** Clarify hall calls with direction vs car calls, LOOK-style movement, a replaceable assignment rule, states including out of service, door handling, and no movement when overloaded.

## Classes

11. Core classes?  
   ElevatorInfo, Car, ElevatorState, Elevator, SchedulingStrategy, ElevatorController.

12. What does Car own?  
   Floor, door, load, stops.

13. What does ElevatorState do?  
   Stateless; only decides where to head next.

14. What is ElevatorInfo?  
   Frozen read-only snapshot for the scheduler.

15. Enums?  
   Direction (UP, DOWN, IDLE), DoorState (OPEN, CLOSED), Status (ACTIVE, OUT_OF_SERVICE).

16. Request class?  
   Request(floor, direction) for hall calls; car calls only floor.

17. Buttons?  
   HallButton(floor, direction) -> controller.request; CarButton(floor) -> elevator.add_stop.

18. Relationships?  
   Controller has many Elevators and one SchedulingStrategy; Elevator has one Car and one ElevatorState.

> **Key takeaway:** Car owns physical facts (floor, door, load, stops), ElevatorState only decides direction, the scheduler sees a frozen ElevatorInfo snapshot, and the controller owns elevators plus one strategy.

## Public API

19. ElevatorController API?  
   request(floor, direction) -> eid | None; select(eid, floor); step(); set_out_of_service(eid).

## Methods

20. is_overloaded?  
   Computed: load > capacity.

21. info()?  
   Returns frozen ElevatorInfo(eid, floor, idle).

22. try_reserve refuses when?  
   Already busy or overloaded.

23. What does try_reserve set?  
   The target floor, under a lock.

24. What does step do?  
   One tick: move one floor toward target.

25. On arrival?  
   Target becomes None.

26. Dispatcher.request order?  
   Idle elevators sorted by distance, then eid.

> **Key takeaway:** Controller API is request/select/step/set_out_of_service; overload is computed; try_reserve sets the target under a lock and refuses if busy or overloaded; step is one tick of movement.

## Patterns and Principles

27. Which patterns?  
   State and Strategy.

28. Scheduler sees what?  
   Read-only copies, then reserves the real elevator.

29. SOLID shown?  
   OCP: new scheduling strategy; ISP: scheduler sees ElevatorInfo, not full Car.

30. SCAN vs LOOK?  
   SCAN goes to building end then reverses; LOOK reverses after last request. Movement rule here is LOOK.

## State and Flow

31. State transitions?  
   Idle to moving, stops, reverses, back to idle.

32. Out of service reachable from?  
   Any state.

33. Overloaded elevator on step?  
   Doesn't move.

34. Emergency or fire mode?  
   Every elevator goes to ground, opens doors, refuses requests.

> **Key takeaway:** State + Strategy patterns; schedule on read-only snapshots then reserve the real car; know SCAN vs LOOK; out of service and fire mode are reachable from any state.

## Concurrency

35. Lock granularity?  
   One lock per elevator.

36. Chosen elevator refuses?  
   Try the next one.

37. None accepts?  
   Return None.

## Extensibility

38. Extension: zones-how?  
   Strategy rank(idle_infos, floor) orders candidates.

39. Default strategy?  
   NearestFirst by distance, then eid.

40. ZonedStrategy order?  
   Zone owners first, then distance, then eid.

41. What stays unchanged?  
   Try, refused, next loop.

42. Smarter scheduling later?  
   New SchedulingStrategy; nothing else changes.

> **Key takeaway:** One lock per elevator; if the chosen car refuses try the next, else return None; zones or smarter scheduling are just a new rank strategy with the try-next loop unchanged.

## Trade-offs and Failures

43. One tick does?  
   One action: door, or move one floor.

44. Starvation of far floors?  
   LOOK serves both directions; add max wait aging if needed.

## Testing

45. How to test?  
   Drive step() tick by tick; assert floor, door, target after each.

> **Key takeaway:** Model time as discrete ticks (one action per tick), prevent starvation with LOOK plus aging, and test by stepping tick by tick and asserting floor, door, and target.

**Takeaway:** Car owns facts, state decides direction, schedule on snapshots, reserve may refuse.
