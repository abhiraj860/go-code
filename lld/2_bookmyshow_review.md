# 2 · BookMyShow — Review

## Requirements

1. Search scope?  
   Movies by city; theaters and shows running them.

2. Theater structure?  
   Multiple screens, each with seat layout and showtimes.

3. Seat pricing?  
   Different seat types, different prices.

4. What happens during payment?  
   Seats held temporarily; released on failure or timeout.

5. Key invariant?  
   Two users never book same seat for same show.

6. Payment methods?  
   Multiple.

7. Cancellation?  
   Cancel booking frees the seats.

## Classes

8. Core classes?  
   Seat, Screen, ShowSeat, Show, Theater, MovieCatalog, Booking, BookingService.

9. Why ShowSeat separate from Seat?  
   Seat is physical; status belongs to one show.

10. How many ShowSeats?  
   One per seat per show.

11. Who owns the lock?  
   Each ShowSeat, its own lock.

12. Who confirms, cancels, expires?  
   The Booking itself.

13. Why does Booking run its own stages?  
   Record refuses illegal moves like bad confirm.

## Methods

14. How is seat status computed?  
   BOOKED; HELD if now < expires_at; else AVAILABLE.

15. Expired hold reads as?  
   AVAILABLE.

16. hold with empty list or unknown seat?  
   Returns None immediately.

17. Booking ids?  
   B1, B2…, one per call reaching that point.

18. What does expire_stale return?  
   Count of bookings expired.

19. When does expire_stale free a seat?  
   Only if this booking still holds it.

20. Why that check?  
   Someone else may already hold the expired seat.

## Patterns and Principles

21. Which pattern?  
   Strategy for payment.

## State and Flow

22. Booking states?  
   PENDING, CONFIRMED, EXPIRED.

23. Hold of several seats?  
   All-or-nothing.

24. One seat in a hold fails?  
   Release only this call's holds; return None.

25. When does confirm succeed?  
   PENDING and now < expires_at.

26. Why check expiry inside confirm?  
   Safe even if the sweep runs late.

27. Expiry rule shape?  
   Hold, then confirm, then expire via sweep.

## Concurrency

28. Two users tap same seat?  
   Both try_hold; seat lock lets one win.

29. What does the loser do?  
   Releases its other holds; gets None.

## Extensibility

30. Extension: seat prices differ—how?  
   Pricing passed into Show; default FlatPrice(0).

31. RowPrice rule?  
   Price by row, the seat id's first character.

32. When is booking amount fixed?  
   At hold time.

**Takeaway:** Per-show seat status, per-seat locks, all-or-nothing holds, confirm checks expiry.
