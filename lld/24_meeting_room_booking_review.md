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

9. Out of scope?  
   Calendar sync with external tools, video links, catering.

## Classes

10. Core classes?  
   TimeSlot, Room, RoomInfo, Booking, BookingStatus, MeetingNotifier, MeetingService.

11. What does a room own?  
   Calendar of reserved slots, guarded by a lock.

12. How does Booking touch rooms?  
   In a fixed order.

13. Key fields?  
   TimeSlot(start, end); Room(id, capacity, facilities, slots, lock); Booking(id, room, slot, organizer, attendees, status).

14. Enums?  
   BookingStatus (ACTIVE, CANCELLED); Facility (PROJECTOR, VC, WHITEBOARD).

15. Relationships?  
   MeetingService has many Rooms and Bookings; Booking has one Room and many attendees.

## Public API

16. MeetingService API?  
   search(slot, people, facilities); book(organizer, attendees, slot) -> id | None; cancel(id); reschedule(id, slot); room_schedule(room); person_schedule(person).

## Methods

17. overlaps?  
   a_start < b_end and b_start < a_end.

18. Back-to-back meetings?  
   Don't overlap.

19. try_book, try_move?  
   Overlap check and change under one lock.

20. person_schedule?  
   Computed from all rooms' bookings.

21. book None when?  
   start ≥ end or a person is busy.

22. No room accepts?  
   Id still used up.

## Patterns and Principles

23. Which patterns?  
   Strategy for room choice, Observer for invites.

24. SOLID shown?  
   SRP: Room guards its calendar; OCP: new choose rule.

## State and Flow

25. reschedule people check?  
   Must be free, ignoring this meeting.

26. reschedule first tries?  
   try_move in the same room.

27. Cross-room order?  
   Book new room first, then cancel old.

## Concurrency

28. Check-then-reserve?  
   One step under the room lock.

## Extensibility

29. Extension: smallest fitting room-how?  
   choose(rooms, people) passed in.

30. Default choose?  
   Given order, capacity ≥ people.

31. smallest_fit?  
   Sorted by capacity, then room id.

32. Who uses choose?  
   book and cross-room reschedule.

33. Recurring meetings?  
   RecurrenceRule expands into slots; book all or none; cancel one or series.

34. Free slot for several people?  
   Merge their busy slots sorted; gaps of required length are answers.

## Trade-offs and Failures

35. Slow overlap check?  
   Sorted slots or interval tree; check neighbours.

## Testing

36. What to test?  
   Back-to-back allowed; overlap refused; concurrent book same slot one winner.

**Takeaway:** Room locks its calendar, reserve new before releasing old, computed schedules.
