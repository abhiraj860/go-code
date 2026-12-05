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

## Classes

8. Core classes?  
   Package, Compartment, CodeGenerator, CustomerNotifier, Assignment, LockerStation.

9. What does Assignment join?  
   Code, package, compartment.

10. Why one Assignment?  
   Decides once: collected or expired.

## Methods

11. Compartment status?  
   Computed: AVAILABLE if no package, else OCCUPIED.

12. try_put?  
   Takes compartment under a lock.

13. deposit order?  
   Pick compartment, then claim a code.

14. Code in use?  
   Call code generator again.

15. Nothing fits?  
   Return None without using a code.

16. collect works when?  
   Assignment active and now < expires_at.

17. expire_stale?  
   Expires the rest; frees compartments.

## Patterns and Principles

18. Which pattern?  
   None named; per-object lock plus hold-and-expire.

## Concurrency

19. Unique codes?  
   Put-if-absent with retry.

20. Compartment collisions?  
   Each compartment locks itself.

## Extensibility

21. Extension: notify customer-when?  
   After deposit, collect, and sweep.

22. Notify timing rule?  
   Only after the assignment has decided.

## Trade-offs and Failures

23. Brute-forcing codes?  
   Wrong-attempt counter at start of collect; lock out.

**Takeaway:** Per-compartment locks, put-if-absent codes, one record decides collect or expire.
