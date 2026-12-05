# 1 · Parking Lot - Review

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

9. Out of scope to say up front?  
   Reservations, monthly passes, real payment gateway, number-plate cameras.

10. Non-functional asks?  
   Fast entry at many gates, correct under races, survives a gate crash.

> **Key takeaway:** Clarify spot sizes (vehicle fits own size or bigger), per-duration fees, swappable payment, and the hard rule that concurrent gates never hand out the same spot; state out-of-scope items up front.

## Classes

11. Core classes?  
   Spot, Floor, Ticket, Receipt, ParkingLot, pricing, payment.

12. Which object owns the lock?  
   Spot; the scarce thing guards itself.

13. Why does each spot lock itself?  
   Many gates work at once; exactly one wins each spot.

14. Where does the park/exit order of steps live?  
   ParkingLot, the single entry point.

15. Enums?  
   VehicleType (BIKE, CAR, TRUCK), SpotSize (SMALL=1, MEDIUM=2, LARGE=3), TicketStatus (ACTIVE, PAID).

16. Vehicle modelling?  
   Vehicle(plate, type); size comes from type; no subclass per vehicle unless behaviour differs.

17. Key fields of Spot, Floor, Ticket?  
   Spot(id, size, vehicle, lock); Floor(number, spots); Ticket(id, plate, spot, size, entry_time).

18. Relationships?  
   ParkingLot has many Floors; Floor has many Spots; Ticket refers to one Spot; Receipt refers to one Ticket.

19. Interfaces vs concrete?  
   PricingStrategy and PaymentMethod are interfaces; Spot, Floor, Ticket, ParkingLot are concrete.

20. Gates?  
   EntryGate calls lot.park, ExitGate calls lot.exit; thin wrappers, no own state.

21. Is ParkingLot a singleton?  
   No; pass one instance in. Singleton hides the dependency and breaks tests.

> **Key takeaway:** The scarce resource (Spot) owns its lock, ParkingLot is the single entry point that orchestrates steps, pricing and payment are interfaces, gates are thin wrappers, and avoid a singleton so tests stay easy.

## Public API

22. ParkingLot public API?  
   park(vehicle, now) -> ticket_id | None; exit(ticket_id, now, payment) -> fee | None; free_count(size) -> int.

## Methods

23. What does try_occupy do?  
   Takes spot only if free and vehicle fits.

24. What does try_occupy return?  
   A bool; refusal is false.

25. How is is_free determined?  
   Computed as vehicle is None.

26. Why not store a free flag?  
   Two copies of one fact eventually disagree.

27. Spot search order in park?  
   Smallest spots first.

28. What does park return?  
   Ticket id T1, T2…, or None.

29. Is free_count stored?  
   No, computed from spots.

30. Base fee rule?  
   10 per started hour, minimum 1 hour.

> **Key takeaway:** try_occupy atomically checks free-and-fits and returns a bool; never store derived facts like is_free or free_count, compute them; search smallest spots first and charge per started hour.

## Patterns and Principles

31. Which pattern, where?  
   Strategy twice: fee and payment.

32. Why Strategy for pricing?  
   Requirement: pricing rule easy to swap.

33. SOLID shown?  
   SRP: Spot guards itself; OCP: new pricing without edits; DIP: lot depends on PricingStrategy interface.

## State and Flow

34. Exit order?  
   Pop ticket, then call pay.

35. Payment fails at exit?  
   Put ticket back; car stays; return None.

36. Payment succeeds?  
   Free the spot; return fee.

37. Unknown ticket at exit?  
   Returns None.

38. Money rule behind exit?  
   Check first, change last, undo if later step fails.

> **Key takeaway:** Strategy pattern for both pricing and payment (SRP, OCP, DIP); on exit pop the ticket, pay, then free the spot, and put the ticket back if payment fails: check first, change last, undo on failure.

## Concurrency

39. Where are check and change done?  
   Together, under the spot's own lock.

## Extensibility

40. Extension: pricing by vehicle size-how?  
   Pricing object passed into ParkingLot constructor.

41. Default pricing in the extension?  
   HourlyPricing, rate 10 for every size.

42. Why a default?  
   Old behaviour and old driver keep working.

43. HourlyPricing vs FlatPricing?  
   Rate per size per started hour vs fixed amount.

44. What must the ticket now remember?  
   Vehicle size.

45. What stays unchanged?  
   Lock, pop, and put-back steps.

46. Display board of free spots?  
   Observer: Spot notifies board on occupy/free; or board reads computed free_count.

47. EV charging spots?  
   Spot gets a features set; search filters by required feature; pricing adds charge fee.

> **Key takeaway:** Do check-and-change under the spot's lock; extend pricing by injecting a strategy with a backward-compatible default, store vehicle size on the ticket, and handle display boards or EV spots via observer or feature filters.

## Trade-offs and Failures

48. Small car in a big spot?  
   try_occupy checks "spot ≥ vehicle"; search smallest first.

49. Lost ticket?  
   Look up active ticket by plate; charge max daily fee.

50. Gate crashes mid-park?  
   Spot taken but no ticket: sweep spots with no active ticket, or create ticket in same step.

## Testing

51. How to test fees and races?  
   Inject clock time as now; for races, many threads park into 1 spot, assert one winner.

> **Key takeaway:** Cover edge cases: smallest-fit search, lost ticket by plate with max fee, crash recovery by sweeping orphan spots, and test with an injected clock plus many threads racing for one spot.

**Takeaway:** Lock each spot, compute free, pop-pay-putback on exit, inject pricing.
