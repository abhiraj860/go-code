# 8 · Ride Sharing — Review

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

## Classes

10. Core classes?  
   Rider, Driver, DriverInfo, Ride, RideService, three strategies.

11. Scarce resource?  
   The driver, guarding availability with a lock.

12. DriverInfo?  
   Frozen snapshot: id, location, available.

13. Who checks who acts?  
   The Ride.

## Methods

14. estimate?  
   50 + 10 × distance, computed on demand.

15. Final fare?  
   Stored once at completion.

16. Ride ids?  
   R1, R2…, one per request call.

17. Driver order tried?  
   Available drivers by distance, then driver id.

18. Driver refuses?  
   Move to the next one.

## Patterns and Principles

19. Which patterns?  
   Strategy three times: matching, pricing, payment.

20. Matching sees what?  
   Read-only copies; real driver may refuse.

## State and Flow

21. Initial ride status?  
   Base problem: ACCEPTED; design card starts at requested.

22. start?  
   Only driver, from ACCEPTED, to STARTED.

23. complete?  
   Only driver, from STARTED, to COMPLETED.

24. cancel?  
   Only rider, from ACCEPTED, to CANCELLED.

25. What releases the driver?  
   Successful complete or cancel.

26. Reserve driver before or after ride?  
   Before building the ride.

## Concurrency

27. How is double assignment prevented?  
   Driver.try_reserve under a lock.

## Extensibility

28. Extension: surge pricing—how?  
   pricing.fare(distance) passed into RideService.

29. Default pricing?  
   StandardPricing, same as estimate.

30. SurgePricing?  
   int(estimate × multiplier).

31. Pricing change after request?  
   Ride keeps pricing active at request time.

32. Card's surge follow-up?  
   Demand parameter on PricingStrategy plus surge class.

**Takeaway:** Reserve driver first, ride owns its stages, fare stored at completion.
