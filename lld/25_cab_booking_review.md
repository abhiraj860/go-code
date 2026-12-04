# 25 · Cab Booking (scheduled) — Review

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

## Classes

7. Core classes?  
   Location, TimeWindow, RateCard, FareCalculator, Cab, CabInfo, strategy, Trip, CabService.

8. Why calendar, not busy flag?  
   Trips can be booked for later.

9. Who locks the calendar?  
   Each cab, its own.

10. CabInfo?  
   Frozen snapshot with free(start, end).

## Methods

11. clash?  
   Overlap including a buffer of 10.

12. try_reserve?  
   Clash check and append under a lock.

13. book order?  
   Free cabs by distance to pickup, then cab id.

14. Reservation refused?  
   Try the next cab.

15. Fare?  
   distance × rate, fixed at booking.

## Patterns and Principles

16. Which pattern?  
   Strategy for allocation.

17. Strategy sees?  
   Copies; reservation may refuse.

## State and Flow

18. begin?  
   BOOKED to STARTED.

19. complete?  
   STARTED to COMPLETED.

20. cancel?  
   Only from BOOKED; returns window to cab.

21. Other moves?  
   Return false.

## Extensibility

22. Extension: spread trips—how?  
   strategy.rank(free_infos, pickup) passed in.

23. LeastBusy?  
   Sort by trip count, then cab id.

24. Future trip location?  
   New strategy using previous trip's drop-off.

**Takeaway:** Cab calendars with buffer, decide on snapshots, trip runs its own stages.
