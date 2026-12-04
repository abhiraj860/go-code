# 1 · Parking Lot — Review

## Requirements

1. How is the lot structured?  
   Multiple floors; spots of different sizes per vehicle type.

2. What does a ticket record?  
   Vehicle, spot, and entry time.

3. What decides the exit fee?  
   How long the vehicle was parked.

4. Payment methods?  
   Multiple, swappable.

5. Lot full?  
   Entry refused.

6. Key concurrency requirement?  
   Many gates at once; no spot given twice.

7. Spot sizes?  
   1 small, 2 medium, 3 large.

8. Which spots fit a vehicle?  
   Its own size or bigger.

## Classes

9. Core classes?  
   Spot, Floor, Ticket, Receipt, ParkingLot, pricing, payment.

10. Which object owns the lock?  
   Spot; the scarce thing guards itself.

11. Why does each spot lock itself?  
   Many gates work at once; exactly one wins each spot.

12. Where does the park/exit order of steps live?  
   ParkingLot, the single entry point.

## Methods

13. What does try_occupy do?  
   Takes spot only if free and vehicle fits.

14. What does try_occupy return?  
   A bool; refusal is false.

15. How is is_free determined?  
   Computed as vehicle is None.

16. Why not store a free flag?  
   Two copies of one fact eventually disagree.

17. Spot search order in park?  
   Smallest spots first.

18. What does park return?  
   Ticket id T1, T2…, or None.

19. Is free_count stored?  
   No, computed from spots.

20. Base fee rule?  
   10 per started hour, minimum 1 hour.

## Patterns and Principles

21. Which pattern, where?  
   Strategy twice: fee and payment.

22. Why Strategy for pricing?  
   Requirement: pricing rule easy to swap.

## State and Flow

23. Exit order?  
   Pop ticket, then call pay.

24. Payment fails at exit?  
   Put ticket back; car stays; return None.

25. Payment succeeds?  
   Free the spot; return fee.

26. Unknown ticket at exit?  
   Returns None.

27. Money rule behind exit?  
   Check first, change last, undo if later step fails.

## Concurrency

28. Where are check and change done?  
   Together, under the spot's own lock.

## Extensibility

29. Extension: pricing by vehicle size—how?  
   Pricing object passed into ParkingLot constructor.

30. Default pricing in the extension?  
   HourlyPricing, rate 10 for every size.

31. Why a default?  
   Old behaviour and old driver keep working.

32. HourlyPricing vs FlatPricing?  
   Rate per size per started hour vs fixed amount.

33. What must the ticket now remember?  
   Vehicle size.

34. What stays unchanged?  
   Lock, pop, and put-back steps.

## Trade-offs and Failures

35. Small car in a big spot?  
   try_occupy checks "spot ≥ vehicle"; search smallest first.

**Takeaway:** Lock each spot, compute free, pop-pay-putback on exit, inject pricing.
