# 15 · Library Management - Review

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

8. Out of scope?  
   E-books, inter-library loans, payments online.

> **Key takeaway:** Requirements: books with multiple copies, search by title/author/subject, borrow limits and due dates, late fees, reservations with notification, copy statuses, and role-based permissions.

## Classes

9. Core classes?  
   Book, BookCopy, Loan, User, Membership, criteria, policies, notifier, LibraryService.

10. Book vs BookCopy?  
   Book is the title; BookCopy the physical object.

11. What does Book own?  
   Its copies and the waiting list.

12. How are permissions modeled?  
   (role, action) data table, checked in one place.

13. Enums?  
   CopyStatus (AVAILABLE, BORROWED, RESERVED, LOST), Role (LIBRARIAN, MEMBER).

14. Key fields?  
   Book(isbn, title, author, subject, copies, waitlist); BookCopy(id, status); Loan(copy, member, due, returned_at).

15. Relationships?  
   Book has many BookCopies and a waitlist of members; Loan joins one copy and one member.

> **Key takeaway:** Book is the title and owns its copies and waitlist, BookCopy is the physical item; permissions are a (role, action) data table checked in one place.

## Public API

16. LibraryService API?  
   search(criteria); borrow(user, isbn, now) -> loan | None; return_copy(copy, now) -> fee; pick_up(user, isbn, now); add_book(user, book).

## Methods

17. Permitted actions?  
   Librarian add_book and borrow; member borrow.

18. borrow None when?  
   Role not allowed or unknown title.

19. borrow picks?  
   First AVAILABLE copy; due now + 14.

20. No copy available?  
   Join waitlist once; return None.

21. Late fee?  
   10 per day after due date.

22. pick_up?  
   Takes copy reserved for member; new due date.

23. Member borrow limit?  
   Count active loans; refuse when at max (say 5).

24. Search index?  
   Dicts title/author/subject -> books; criteria objects combine them.

> **Key takeaway:** borrow picks the first available copy (due in 14 days) or joins the waitlist once; enforce a max active loan limit, late fee per day, and index search via dicts combined by criteria objects.

## Patterns and Principles

25. Which patterns?  
   Observer for reservations, Strategy for search.

26. SOLID shown?  
   OCP: new fee policy or search criterion; SRP: Book owns copies and waitlist.

## State and Flow

27. Why route returns through Book?  
   Waiting list always served.

28. Return with someone waiting?  
   Copy RESERVED for first in line; member returned.

29. Return with nobody waiting?  
   Copy AVAILABLE.

## Concurrency

30. Two members borrow last copy?  
   Lock per Book around pick copy + mark BORROWED.

> **Key takeaway:** Observer for reservations, Strategy for search; route returns through Book so the waitlist is always served (copy goes RESERVED or AVAILABLE), with a per-Book lock to stop races on the last copy.

## Extensibility

31. Extension: cap late fee-how?  
   fee_policy.fee(days_late) passed in.

32. Fee policies?  
   PerDayFee(10) default; CappedFee uses min(cap, days × per_day).

## Trade-offs and Failures

33. Reserved copy never picked up?  
   Hold expiry plus sweep passes it on.

## Testing

34. What to test?  
   Return with waiter -> RESERVED; late fee by days; limit reached.

> **Key takeaway:** Make the fee policy injectable (per-day default, capped option), expire unclaimed reservations with a sweep, and test return-with-waiter, late fees and borrow limits.

**Takeaway:** Title owns copies and waitlist; returns go through the title.
