# 8 · Ride Sharing - Review

## Requirements

1. Who registers?  
   Riders and drivers; drivers register vehicles and availability.

2. Request?  
   Pickup and drop-off locations.

3. Before confirm?  
   Show a fare estimate.

4. Matching rule?  
   Nearby available driver, replaceable rule.

5. Driver choice?  
   Accept or reject a request.

6. Ride stages?  
   Requested, accepted, in progress, completed, cancelled.

7. Fare inputs?  
   Distance, time, vehicle type; swappable rule.

8. After ride?  
   Multiple payment methods; mutual ratings.

9. Key invariant?  
   Driver never on two rides at once.

10. Out of scope?  
   Pooling, scheduled rides, driver payouts.

11. Non-functional asks?  
   Fast match, driver never double booked, location updates every few seconds.

> **Key takeaway:** Clarify register flows, fare estimate before confirm, replaceable nearby-driver matching, accept/reject, ride stages, swappable fare rule, payments and ratings, and the invariant: a driver is never on two rides.

## Classes

12. Core classes?  
   Rider, Driver, DriverInfo, Ride, RideService, three strategies.

13. Scarce resource?  
   The driver, guarding availability with a lock.

14. DriverInfo?  
   Frozen snapshot: id, location, available.

15. Who checks who acts?  
   The Ride.

16. Enums?  
   RideStatus (REQUESTED, ACCEPTED, STARTED, COMPLETED, CANCELLED), VehicleType.

17. Key fields?  
   Driver(id, vehicle, location, available, rating, lock); Ride(id, rider, driver, pickup, drop, status, fare).

18. Location?  
   Location(lat, lng) value object with distance_to.

19. Relationships?  
   RideService has many Riders, Drivers, Rides; Ride has one Rider and one Driver.

> **Key takeaway:** The driver is the scarce resource guarding availability with its own lock; matching sees frozen DriverInfo snapshots; Ride owns its stages; Location is a value object.

## Public API

20. RideService API?  
   estimate(pickup, drop) -> fare; request(rider, pickup, drop) -> ride_id | None; start/complete(driver, ride); cancel(rider, ride); rate(ride, by, stars).

## Methods

21. estimate?  
   50 + 10 × distance, computed on demand.

22. Final fare?  
   Stored once at completion.

23. Ride ids?  
   R1, R2…, one per request call.

24. Driver order tried?  
   Available drivers by distance, then driver id.

25. Driver refuses?  
   Move to the next one.

> **Key takeaway:** API covers estimate, request, start, complete, cancel, rate; estimate is computed on demand, final fare stored once at completion; try drivers by distance then id, moving on if one refuses.

## Patterns and Principles

26. Which patterns?  
   Strategy three times: matching, pricing, payment.

27. Matching sees what?  
   Read-only copies; real driver may refuse.

28. SOLID shown?  
   OCP: matching, pricing, payment injected; SRP: Ride owns its stages.

## State and Flow

29. Initial ride status?  
   Base problem: ACCEPTED; design card starts at requested.

30. start?  
   Only driver, from ACCEPTED, to STARTED.

31. complete?  
   Only driver, from STARTED, to COMPLETED.

32. cancel?  
   Only rider, from ACCEPTED, to CANCELLED.

33. What releases the driver?  
   Successful complete or cancel.

34. Reserve driver before or after ride?  
   Before building the ride.

35. Payment and rating?  
   complete -> pay with rider's method -> both can rate once.

> **Key takeaway:** Strategy for matching, pricing and payment; Ride enforces who can do which transition from which state; reserve the driver before building the ride and release on complete or cancel.

## Concurrency

36. How is double assignment prevented?  
   Driver.try_reserve under a lock.

## Extensibility

37. Extension: surge pricing-how?  
   pricing.fare(distance) passed into RideService.

38. Default pricing?  
   StandardPricing, same as estimate.

39. SurgePricing?  
   int(estimate × multiplier).

40. Pricing change after request?  
   Ride keeps pricing active at request time.

41. Card's surge follow-up?  
   Demand parameter on PricingStrategy plus surge class.

> **Key takeaway:** Driver.try_reserve under a lock prevents double assignment; surge pricing is an injected strategy and the ride keeps the pricing active at request time.

## Trade-offs and Failures

42. Nearest driver at scale?  
   Geohash or quadtree index; search nearby cells, not all drivers.

43. Driver rejects or times out?  
   Release and offer to next driver.

44. Payment fails after ride?  
   Ride stays COMPLETED; mark payment due, retry later.

## Testing

45. What to test?  
   Two riders race one driver; illegal transitions return false.

> **Key takeaway:** At scale use geohash or quadtree for nearby search, re-offer on reject or timeout, keep ride COMPLETED and retry failed payment later, and test racing riders plus illegal transitions.

**Takeaway:** Reserve driver first, ride owns its stages, fare stored at completion.
