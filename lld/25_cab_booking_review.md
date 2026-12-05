# 25 · Cab Booking (scheduled) - Review

## Requirements

1. Booking time?  
   Now or later.

2. Cabs?  
   Type and availability.

3. Allocation?  
   Nearest available, replaceable rule.

4. Key invariant?  
   No overlapping trips per cab.

5. Fare?  
   Distance and cab type.

6. Trip stages?  
   Booked, started, completed, cancelled.

7. Out of scope?  
   Driver app, live tracking, payments.

> **Key takeaway:** Clarify now-or-later booking, cab types, replaceable nearest-available allocation, no overlapping trips per cab, fare by distance and type, and trip stages.

## Classes

8. Core classes?  
   Location, TimeWindow, RateCard, FareCalculator, Cab, CabInfo, strategy, Trip, CabService.

9. Why calendar, not busy flag?  
   Trips can be booked for later.

10. Who locks the calendar?  
   Each cab, its own.

11. CabInfo?  
   Frozen snapshot with free(start, end).

12. Enums?  
   CabType (MINI, SEDAN, SUV), TripStatus (BOOKED, STARTED, COMPLETED, CANCELLED).

13. Key fields?  
   Cab(id, type, location, windows, lock); Trip(id, cab, rider, pickup, drop, window, fare, status).

14. Relationships?  
   CabService has many Cabs and Trips; Cab has many TimeWindows; Trip has one Cab.

> **Key takeaway:** Cabs keep a calendar of time windows (not a busy flag) because trips can be booked ahead, each locked by the cab itself; strategies see frozen CabInfo snapshots.

## Public API

15. CabService API?  
   book(rider, pickup, drop, start, end, type) -> trip_id | None; begin(id); complete(id); cancel(id).

## Methods

16. clash?  
   Overlap including a buffer of 10.

17. try_reserve?  
   Clash check and append under a lock.

18. book order?  
   Free cabs by distance to pickup, then cab id.

19. Reservation refused?  
   Try the next cab.

20. Fare?  
   distance × rate, fixed at booking.

> **Key takeaway:** Clash check includes a buffer and runs with the append under one lock; try free cabs by distance then id, moving on when refused; fare is fixed at booking.

## Patterns and Principles

21. Which pattern?  
   Strategy for allocation.

22. Strategy sees?  
   Copies; reservation may refuse.

23. SOLID shown?  
   OCP: new allocation strategy; SRP: Cab guards calendar, Trip runs stages.

## State and Flow

24. begin?  
   BOOKED to STARTED.

25. complete?  
   STARTED to COMPLETED.

26. cancel?  
   Only from BOOKED; returns window to cab.

27. Other moves?  
   Return false.

> **Key takeaway:** Strategy for allocation on snapshots (reservation may still refuse); Trip enforces BOOKED -> STARTED -> COMPLETED and cancel only from BOOKED, returning the window.

## Concurrency

28. Two bookings race one cab?  
   try_reserve does clash check + append under cab lock; loser tries next.

## Extensibility

29. Extension: spread trips-how?  
   strategy.rank(free_infos, pickup) passed in.

30. LeastBusy?  
   Sort by trip count, then cab id.

31. Future trip location?  
   New strategy using previous trip's drop-off.

## Trade-offs and Failures

32. Cancellation fee?  
   Free before cutoff; after cutoff charge fixed fee via policy.

33. Calendar scan slow?  
   Keep windows sorted; binary search neighbours.

34. Cab breaks down before trip?  
   Release its windows; rebook trips on other cabs.

## Testing

35. What to test?  
   Buffer of 10 makes near trips clash; cancel returns window.

> **Key takeaway:** Racing bookings resolve under the cab lock with the loser trying the next cab; ranking, cancellation fees and future-location logic are pluggable; keep windows sorted, rebook on breakdown, and test buffer clashes.

**Takeaway:** Cab calendars with buffer, decide on snapshots, trip runs its own stages.
