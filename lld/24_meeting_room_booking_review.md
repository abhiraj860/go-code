# 24 · Meeting Room Booking - Review

## Requirements

1. Rooms?  
   Multiple, with capacity and facilities.

2. Search?  
   By time slot, capacity, facilities.

3. Booking?  
   Room for a time interval.

4. Key invariant?  
   Same-room bookings never overlap.

5. Changes?  
   Cancel or change bookings.

6. Notify?  
   Invite attendees.

7. Views?  
   Room schedule and person schedule.

8. Same slot simultaneously?  
   Only one succeeds.

## Classes

9. Core classes?  
   TimeSlot, Room, RoomInfo, Booking, BookingStatus, MeetingNotifier, MeetingService.

10. What does a room own?  
   Calendar of reserved slots, guarded by a lock.

11. How does Booking touch rooms?  
   In a fixed order.

## Methods

12. overlaps?  
   a_start < b_end and b_start < a_end.

13. Back-to-back meetings?  
   Don't overlap.

14. try_book, try_move?  
   Overlap check and change under one lock.

15. person_schedule?  
   Computed from all rooms' bookings.

16. book None when?  
   start ≥ end or a person is busy.

17. No room accepts?  
   Id still used up.

## State and Flow

18. reschedule people check?  
   Must be free, ignoring this meeting.

19. reschedule first tries?  
   try_move in the same room.

20. Cross-room order?  
   Book new room first, then cancel old.

## Concurrency

21. Check-then-reserve?  
   One step under the room lock.

## Extensibility

22. Extension: smallest fitting room-how?  
   choose(rooms, people) passed in.

23. Default choose?  
   Given order, capacity ≥ people.

24. smallest_fit?  
   Sorted by capacity, then room id.

25. Who uses choose?  
   book and cross-room reschedule.

## Trade-offs and Failures

26. Slow overlap check?  
   Sorted slots or interval tree; check neighbours.

**Takeaway:** Room locks its calendar, reserve new before releasing old, computed schedules.
