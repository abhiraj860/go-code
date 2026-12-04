# 15 · Library Management — Review

## Requirements

1. Books?  
   Add, update, remove; multiple copies.

2. Search?  
   Title, author, subject.

3. Borrowing?  
   Up to a limit, with due dates.

4. Late returns?  
   Late fee after due date.

5. Reservations?  
   Reserve borrowed book; notified when available.

6. Copy statuses?  
   Available, borrowed, reserved, lost.

7. Roles?  
   Librarians and members, different permissions.

## Classes

8. Core classes?  
   Book, BookCopy, Loan, User, Membership, criteria, policies, notifier, LibraryService.

9. Book vs BookCopy?  
   Book is the title; BookCopy the physical object.

10. What does Book own?  
   Its copies and the waiting list.

11. How are permissions modeled?  
   (role, action) data table, checked in one place.

## Methods

12. Permitted actions?  
   Librarian add_book and borrow; member borrow.

13. borrow None when?  
   Role not allowed or unknown title.

14. borrow picks?  
   First AVAILABLE copy; due now + 14.

15. No copy available?  
   Join waitlist once; return None.

16. Late fee?  
   10 per day after due date.

17. pick_up?  
   Takes copy reserved for member; new due date.

## Patterns and Principles

18. Which patterns?  
   Observer for reservations, Strategy for search.

## State and Flow

19. Why route returns through Book?  
   Waiting list always served.

20. Return with someone waiting?  
   Copy RESERVED for first in line; member returned.

21. Return with nobody waiting?  
   Copy AVAILABLE.

## Extensibility

22. Extension: cap late fee—how?  
   fee_policy.fee(days_late) passed in.

23. Fee policies?  
   PerDayFee(10) default; CappedFee uses min(cap, days × per_day).

## Trade-offs and Failures

24. Reserved copy never picked up?  
   Hold expiry plus sweep passes it on.

**Takeaway:** Title owns copies and waitlist; returns go through the title.
