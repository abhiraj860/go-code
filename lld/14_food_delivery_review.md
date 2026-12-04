# 14 · Food Delivery — Review

## Requirements

1. Browsing?  
   Restaurants and menus.

2. Cart?  
   Items from one restaurant.

3. Order?  
   Delivery address and payment.

4. Restaurant actions?  
   Accept, reject, mark preparing.

5. Partner?  
   Assigned to each order.

6. Order stages?  
   Placed, accepted, preparing, picked up, delivered, cancelled.

7. Notify?  
   User at each change; tracking.

8. Other features?  
   Coupons, multiple payments, ratings.

## Classes

9. Core classes?  
   Restaurant, Cart, Order, DeliveryPartner, Coupon, discount, payment, observers, OrderService.

10. What does Cart store?  
   Only item ids and quantities.

11. Why ids only?  
   Prices read from menu at order time.

12. Who runs order stages?  
   The Order, notifying watchers.

## Methods

13. remove at zero?  
   Deletes the item.

14. place_order None when?  
   Empty cart, unknown item, or payment failure.

15. Discount?  
   total × pct // 100, stored once.

16. Payment fails?  
   Return None; cart unchanged.

17. Success?  
   Order O1, O2…; cart cleared.

18. payable?  
   Computed: total − discount.

19. try_assign?  
   Partner claims order under own lock.

20. release?  
   Only if partner is on that order.

21. assign_partner precondition?  
   Order ACCEPTED, no partner yet.

## Patterns and Principles

22. Which patterns?  
   Observer for changes, Strategy for discount and payment.

## State and Flow

23. advance order?  
   Base: PLACED, ACCEPTED, PICKED_UP, DELIVERED; no PREPARING.

24. Leave ACCEPTED without partner?  
   Refused.

25. Reaching DELIVERED?  
   Releases partner.

26. cancel allowed from?  
   PLACED or ACCEPTED; releases partner.

27. Reserve partner when?  
   Before payment, so paid orders have a rider.

28. Later failures?  
   Every one has an undo.

## Concurrency

29. Partner double-assignment?  
   try_assign under the partner's lock.

## Extensibility

30. Extension: coupon types—how?  
   Optional discount with amount(total).

31. PercentOff?  
   total × pct // 100.

32. FlatOff?  
   min(amount, total) if total ≥ min_total, else 0.

33. What stays?  
   Discount stored once on order.

## Trade-offs and Failures

34. Restaurant never accepts?  
   Timeout plus sweep rejects stale PLACED orders.

**Takeaway:** Cart stores ids, price at order time, reserve partner before paying.
