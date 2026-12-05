# 28 · Airline Management - Review

## Requirements

1. Flights?  
   Source, destination, times, aircraft; admin managed.

2. Aircraft?  
   Seat layout with classes.

3. Search?  
   Source, destination, date.

4. Booking?  
   Choose seats, passenger details.

5. Pricing?  
   Differs by class; swappable.

6. Seat invariant?  
   Never booked twice; held during payment.

7. Booking stages?  
   Pending, confirmed, cancelled with refund.

8. Flight stages?  
   Scheduled, delayed, departed, landed, cancelled; notify passengers.

9. Crew?  
   Never on overlapping flights.

10. Check-in?  
   Boarding pass.

11. Out of scope?  
   Loyalty miles, baggage, real GDS integration.

> **Key takeaway:** Clarify admin-managed flights, seat classes, search, seat selection, swappable class pricing, holds during payment so seats are never double-booked, booking and flight stages, crew overlap rules, and check-in.

## Classes

12. Core classes?  
   Aircraft, Seat, FlightSeat, Flight, Booking, CrewMember, two services.

13. Why FlightSeat per flight?  
   Seat is physical; status belongs to one flight.

14. Crew members own?  
   Calendar of flight windows.

15. Why two managers?  
   Admin AirlineOperations; user BookingService.

16. Enums?  
   SeatClass (ECONOMY, BUSINESS, FIRST), FlightState, BookingStatus (PENDING, CONFIRMED, CANCELLED).

17. Key fields?  
   Flight(id, src, dst, dep, arr, aircraft, seats, state); FlightSeat(seat, passenger, price, status, lock); Booking(id, passenger, flight, seats, amount, status).

18. Relationships?  
   Aircraft has many Seats; Flight uses one Aircraft and has one FlightSeat per Seat; Flight has many CrewMembers.

> **Key takeaway:** Per-flight FlightSeat separates status from the physical Seat; crew own a calendar of flight windows; split admin AirlineOperations from user BookingService.

## Public API

19. Two service APIs?  
   AirlineOperations: add_flight, assign_crew, set_state, set_price. BookingService: search, hold, confirm, cancel, check_in.

## Methods

20. hold None when?  
   Unknown seat or not AVAILABLE.

21. When is price fixed?  
   At hold time, stored on seat.

22. set_price affects?  
   Only later holds.

23. confirm?  
   Only holding passenger; seat BOOKED.

24. set_state?  
   Sets state, returns sorted booked passengers.

> **Key takeaway:** hold refuses unknown or unavailable seats and fixes the price on the seat at hold time (later set_price affects only new holds); confirm only by the holder; set_state returns passengers to notify.

## Patterns and Principles

25. Which patterns?  
   Strategy for pricing and payment, Observer for flight changes.

26. SOLID shown?  
   ISP: admin and user APIs split; OCP: pricing injected.

## State and Flow

27. Booking states?  
   PENDING (hold) -> CONFIRMED (paid) -> CANCELLED (refund by policy); PENDING -> CANCELLED on timeout.

28. Flight states?  
   SCHEDULED -> DELAYED -> DEPARTED -> LANDED; CANCELLED from SCHEDULED or DELAYED; each change notifies.

## Concurrency

29. FlightSeat lock?  
   One per seat.

30. Notify timing?  
   Copy passengers under lock; call listeners after release.

> **Key takeaway:** Strategy for pricing/payment, Observer for flight changes, ISP split APIs; know the booking and flight state machines; one lock per seat and notify listeners only after releasing it.

## Extensibility

31. Extension: demand pricing-how?  
   pricing(class, base, taken) passed in.

32. DemandPricing?  
   base × (100 + pct × taken) // 100.

33. Multi-leg trip?  
   Itinerary holds several Bookings; hold all legs or none.

## Trade-offs and Failures

34. Aircraft on two flights?  
   Give Aircraft a calendar like CrewMember.

35. Overbooking?  
   Allow N extra confirmed beyond seats; bump at check-in with compensation.

36. Refund policy?  
   Strategy by time before departure and fare class.

## Testing

37. What to test?  
   Two holds same seat; price fixed at hold after set_price.

> **Key takeaway:** Demand pricing is an injected function, multi-leg trips hold all legs or none, aircraft can get calendars too, overbooking and refund policy are strategies, and test racing holds plus price fixed at hold.

**Takeaway:** Per-flight seat status, price fixed at hold, notify after releasing lock.
