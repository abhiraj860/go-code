# 2 · BookMyShow - Review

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

8. Out of scope?  
   Reviews, food add-ons, dynamic pricing, real payment provider.

9. Non-functional asks?  
   Read-heavy search, strict no double booking, hold timeout (say 5-10 min).

> **Key takeaway:** Scope search by city, seat types with prices, temporary holds released on failure or timeout, and the core invariant: no seat is ever double-booked for a show.

## Classes

10. Core classes?  
   Seat, Screen, ShowSeat, Show, Theater, MovieCatalog, Booking, BookingService.

11. Why ShowSeat separate from Seat?  
   Seat is physical; status belongs to one show.

12. How many ShowSeats?  
   One per seat per show.

13. Who owns the lock?  
   Each ShowSeat, its own lock.

14. Who confirms, cancels, expires?  
   The Booking itself.

15. Why does Booking run its own stages?  
   Record refuses illegal moves like bad confirm.

16. Enums?  
   SeatType (REGULAR, PREMIUM, RECLINER), BookingStatus (PENDING, CONFIRMED, EXPIRED, CANCELLED).

17. Key fields?  
   Show(id, movie, screen, start, show_seats); ShowSeat(seat, booking_id, expires_at, lock); Booking(id, user, show, seats, amount, status, expires_at).

18. Relationships?  
   Theater has many Screens; Screen has many Seats; Show = Movie + Screen + time; Show has one ShowSeat per Seat.

19. User, Payment, Notification?  
   User(id, name); PaymentMethod interface; notifier observer told on confirm/cancel.

20. Search classes?  
   MovieCatalog indexes city -> movies -> shows by date.

> **Key takeaway:** Separate physical Seat from per-show ShowSeat (which holds status and its own lock); Booking runs its own lifecycle and refuses illegal transitions; catalog indexes city to movies to shows.

## Public API

21. BookingService API?  
   search(city, date) -> shows; hold(show, seat_ids, user, now) -> booking_id | None; confirm(booking_id, payment, now) -> bool; cancel(booking_id) -> bool; expire_stale(now) -> int.

## Methods

22. How is seat status computed?  
   BOOKED; HELD if now < expires_at; else AVAILABLE.

23. Expired hold reads as?  
   AVAILABLE.

24. hold with empty list or unknown seat?  
   Returns None immediately.

25. Booking ids?  
   B1, B2…, one per call reaching that point.

26. What does expire_stale return?  
   Count of bookings expired.

27. When does expire_stale free a seat?  
   Only if this booking still holds it.

28. Why that check?  
   Someone else may already hold the expired seat.

> **Key takeaway:** Seat status is computed (BOOKED, HELD while now < expires_at, else AVAILABLE), so expired holds free themselves; the expiry sweep only frees seats this booking still holds.

## Patterns and Principles

29. Which pattern?  
   Strategy for payment.

30. SOLID shown?  
   SRP: ShowSeat status vs Seat layout; OCP: pricing and payment injected; LSP: any PaymentMethod works.

## State and Flow

31. Booking states?  
   PENDING, CONFIRMED, EXPIRED.

32. Hold of several seats?  
   All-or-nothing.

33. One seat in a hold fails?  
   Release only this call's holds; return None.

34. When does confirm succeed?  
   PENDING and now < expires_at.

35. Why check expiry inside confirm?  
   Safe even if the sweep runs late.

36. Expiry rule shape?  
   Hold, then confirm, then expire via sweep.

37. cancel transitions?  
   CONFIRMED -> CANCELLED frees seats and refunds; others refused.

> **Key takeaway:** Holds are all-or-nothing (release only your own holds on failure); confirm requires PENDING and unexpired so it stays safe even if the sweep is late; payment is a Strategy.

## Concurrency

38. Two users tap same seat?  
   Both try_hold; seat lock lets one win.

39. What does the loser do?  
   Releases its other holds; gets None.

40. Why lock each seat, not the show?  
   Different seats book in parallel; show lock serializes everyone.

41. Deadlock with multi-seat holds?  
   Lock seats in sorted id order, or try each and release on failure.

## Extensibility

42. Extension: seat prices differ-how?  
   Pricing passed into Show; default FlatPrice(0).

43. RowPrice rule?  
   Price by row, the seat id's first character.

44. When is booking amount fixed?  
   At hold time.

> **Key takeaway:** Per-seat locks let different seats book in parallel and pick one winner per seat; avoid deadlock with sorted lock order or try-and-release; fix the price at hold time via injected pricing.

## Trade-offs and Failures

45. Payment succeeds after hold expired?  
   confirm refuses; refund the payment.

46. Why not block seats in DB with locks?  
   Holds outlive a request; use status + expires_at, not long locks.

47. At scale?  
   Per-show seat map in one DB row/partition; conditional update for hold.

## Testing

48. How to test expiry?  
   Pass now; hold at t, confirm at t + timeout + 1 -> refused, seat AVAILABLE.

> **Key takeaway:** Refund if payment lands after expiry, model holds as status + expires_at not long DB locks, use conditional updates at scale, and test expiry with an injected clock.

**Takeaway:** Per-show seat status, per-seat locks, all-or-nothing holds, confirm checks expiry.
