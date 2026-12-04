# 28 · Airline Management — Review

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

## Classes

11. Core classes?  
   Aircraft, Seat, FlightSeat, Flight, Booking, CrewMember, two services.

12. Why FlightSeat per flight?  
   Seat is physical; status belongs to one flight.

13. Crew members own?  
   Calendar of flight windows.

14. Why two managers?  
   Admin AirlineOperations; user BookingService.

## Methods

15. hold None when?  
   Unknown seat or not AVAILABLE.

16. When is price fixed?  
   At hold time, stored on seat.

17. set_price affects?  
   Only later holds.

18. confirm?  
   Only holding passenger; seat BOOKED.

19. set_state?  
   Sets state, returns sorted booked passengers.

## Patterns and Principles

20. Which patterns?  
   Strategy for pricing and payment, Observer for flight changes.

## Concurrency

21. FlightSeat lock?  
   One per seat.

22. Notify timing?  
   Copy passengers under lock; call listeners after release.

## Extensibility

23. Extension: demand pricing—how?  
   pricing(class, base, taken) passed in.

24. DemandPricing?  
   base × (100 + pct × taken) // 100.

## Trade-offs and Failures

25. Aircraft on two flights?  
   Give Aircraft a calendar like CrewMember.

**Takeaway:** Per-flight seat status, price fixed at hold, notify after releasing lock.
