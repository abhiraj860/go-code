# 14 · Food Delivery - Review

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

9. Out of scope?  
   Restaurant onboarding, payouts, live map UI.

10. Non-functional asks?  
   Correct order state, no partner double assignment, fast search.

> **Key takeaway:** Clarify browse, single-restaurant cart, order with address and payment, restaurant accept/reject, partner assignment, order stages with notifications, and the invariant of no partner double assignment.

## Classes

11. Core classes?  
   Restaurant, Cart, Order, DeliveryPartner, Coupon, discount, payment, observers, OrderService.

12. What does Cart store?  
   Only item ids and quantities.

13. Why ids only?  
   Prices read from menu at order time.

14. Who runs order stages?  
   The Order, notifying watchers.

15. Enums?  
   OrderStatus (PLACED, ACCEPTED, PREPARING, PICKED_UP, DELIVERED, CANCELLED).

16. Key fields?  
   Restaurant(id, menu, location); MenuItem(id, price); Order(id, user, restaurant, items, total, discount, partner, status).

17. Relationships?  
   Restaurant has many MenuItems; Order has one Restaurant, one partner, many line items.

> **Key takeaway:** Cart stores only item ids and quantities so prices are read from the menu at order time; Order runs its own stages and notifies observers.

## Public API

18. OrderService API?  
   search(location, query); add_to_cart(user, item, qty); place_order(user, address, payment, coupon); advance(order); cancel(order); assign_partner(order).

## Methods

19. remove at zero?  
   Deletes the item.

20. place_order None when?  
   Empty cart, unknown item, or payment failure.

21. Discount?  
   total × pct // 100, stored once.

22. Payment fails?  
   Return None; cart unchanged.

23. Success?  
   Order O1, O2…; cart cleared.

24. payable?  
   Computed: total − discount.

25. try_assign?  
   Partner claims order under own lock.

26. release?  
   Only if partner is on that order.

27. assign_partner precondition?  
   Order ACCEPTED, no partner yet.

> **Key takeaway:** place_order fails cleanly (empty cart, unknown item, payment failure) leaving the cart unchanged; discount stored once, payable computed; partner try_assign/release under the partner's own lock.

## Patterns and Principles

28. Which patterns?  
   Observer for changes, Strategy for discount and payment.

29. SOLID shown?  
   OCP: new coupon or payment class; SRP: Cart holds ids, Order runs stages.

## State and Flow

30. advance order?  
   Base: PLACED, ACCEPTED, PICKED_UP, DELIVERED; no PREPARING.

31. Leave ACCEPTED without partner?  
   Refused.

32. Reaching DELIVERED?  
   Releases partner.

33. cancel allowed from?  
   PLACED or ACCEPTED; releases partner.

34. Reserve partner when?  
   Before payment, so paid orders have a rider.

35. Later failures?  
   Every one has an undo.

36. Partner matching?  
   Nearest free partner to restaurant via strategy; try_assign; next on refusal.

> **Key takeaway:** Observer for status changes, Strategy for discount and payment; Order refuses illegal advances, releases the partner on delivery or cancel; reserve the partner before payment and keep an undo for every later failure.

## Concurrency

37. Partner double-assignment?  
   try_assign under the partner's lock.

## Extensibility

38. Extension: coupon types-how?  
   Optional discount with amount(total).

39. PercentOff?  
   total × pct // 100.

40. FlatOff?  
   min(amount, total) if total ≥ min_total, else 0.

41. What stays?  
   Discount stored once on order.

42. Ratings?  
   Rating(order, target, stars) after DELIVERED; one per target per order.

> **Key takeaway:** try_assign under the partner lock prevents double assignment; coupons are injectable discount strategies (percent, flat with minimum) and ratings are one per target per order after delivery.

## Trade-offs and Failures

43. Restaurant never accepts?  
   Timeout plus sweep rejects stale PLACED orders.

44. ETA?  
   Prep time + partner travel; recompute on each status change.

## Testing

45. What to test?  
   Payment failure leaves cart; cancel releases partner; illegal advance refused.

> **Key takeaway:** Sweep stale PLACED orders on restaurant timeout, recompute ETA on each status change, and test that payment failure keeps the cart, cancel releases the partner and illegal advances are refused.

**Takeaway:** Cart stores ids, price at order time, reserve partner before paying.
