# 18 · Amazon Locker - Review

## Requirements

1. Compartments?  
   Different sizes.

2. Deposit?  
   Smallest free compartment that fits.

3. Code?  
   Unique access code sent to customer.

4. Collect?  
   Customer enters code.

5. Expiry?  
   Code expires; package removed; compartment freed.

6. Compartment statuses?  
   Available, occupied, out of service.

7. Key invariant?  
   Two packages never share a compartment.

8. Out of scope?  
   Courier app, payment, locker hardware.

> **Key takeaway:** Requirements: sized compartments, deposit to smallest fitting free one, unique expiring access code, collect by code, compartment statuses, and the invariant that two packages never share a compartment.

## Classes

9. Core classes?  
   Package, Compartment, CodeGenerator, CustomerNotifier, Assignment, LockerStation.

10. What does Assignment join?  
   Code, package, compartment.

11. Why one Assignment?  
   Decides once: collected or expired.

12. Enums?  
   Size (SMALL, MEDIUM, LARGE), CompartmentStatus (AVAILABLE, OCCUPIED, OUT_OF_SERVICE), AssignmentStatus (ACTIVE, COLLECTED, EXPIRED).

13. Key fields?  
   Compartment(id, size, package, lock); Package(id, size, customer); Assignment(code, package, compartment, expires_at, status).

14. Relationships?  
   LockerStation has many Compartments and Assignments; Assignment joins one code, package, compartment.

> **Key takeaway:** Assignment joins code, package and compartment and decides exactly once: collected or expired; compartments hold their own lock.

## Public API

15. LockerStation API?  
   deposit(package, now) -> code | None; collect(code, now) -> package | None; expire_stale(now) -> int.

## Methods

16. Compartment status?  
   Computed: AVAILABLE if no package, else OCCUPIED.

17. try_put?  
   Takes compartment under a lock.

18. deposit order?  
   Pick compartment, then claim a code.

19. Code in use?  
   Call code generator again.

20. Nothing fits?  
   Return None without using a code.

21. collect works when?  
   Assignment active and now < expires_at.

22. expire_stale?  
   Expires the rest; frees compartments.

> **Key takeaway:** Compartment status is computed; deposit claims a compartment under its lock first, then a unique code (regenerate on collision), returning None without using a code if nothing fits; collect requires active and unexpired.

## Patterns and Principles

23. Which pattern?  
   None named; per-object lock plus hold-and-expire.

24. SOLID shown?  
   SRP: Compartment guards itself; DIP: code generator and notifier injected.

## State and Flow

25. Assignment flow?  
   ACTIVE -> COLLECTED by code, or ACTIVE -> EXPIRED by sweep -> package returned.

26. Out of service compartment?  
   Skipped by deposit; can't be collected into.

## Concurrency

27. Unique codes?  
   Put-if-absent with retry.

28. Compartment collisions?  
   Each compartment locks itself.

> **Key takeaway:** Per-object lock plus hold-and-expire (SRP, injected generator and notifier); out-of-service compartments are skipped, codes use put-if-absent with retry.

## Extensibility

29. Extension: notify customer-when?  
   After deposit, collect, and sweep.

30. Notify timing rule?  
   Only after the assignment has decided.

31. Choose locker by location?  
   Strategy over stations: nearest with a fitting free compartment.

## Trade-offs and Failures

32. Brute-forcing codes?  
   Wrong-attempt counter at start of collect; lock out.

33. Return flow (customer sends back)?  
   Same deposit with a return code; courier collects.

## Testing

34. What to test?  
   Smallest fit; code collision retry; expired code refused.

> **Key takeaway:** Notify only after the assignment has decided, choose stations with a nearest-fit strategy, lock out code brute-forcing, reuse deposit for returns, and test smallest fit, code collisions and expired codes.

**Takeaway:** Per-compartment locks, put-if-absent codes, one record decides collect or expire.
