# 5 · Vending Machine - Review

## Requirements

1. Inventory?  
   Products in slots, each with price and quantity.

2. States?  
   Idle, has money, dispensing, out of service.

3. Dispense rule?  
   Once enough money; return change.

4. Cancel?  
   Refund the money.

5. Out of stock?  
   Selection refused.

6. Operator?  
   Restock and collect money.

7. Out of scope?  
   Card payment, remote telemetry, combo offers.

> **Key takeaway:** Requirements: slots with price and quantity, states (idle, has money, dispensing, out of service), dispense with change, cancel refunds, sold-out refusal, and operator restock/collect.

## Classes

8. Core classes?  
   Product, Slot, Inventory, CashBox, Session, Response, MachineState, VendingMachine.

9. What does Session hold?  
   Customer's money and choice.

10. What do states return?  
   A Response.

11. Design idea?  
   Each fact has one owner.

12. Enums?  
   Coin/Note (5, 10, 20, 50, 100), ResponseCode (OK, INSERT_MONEY, NEED, SOLD_OUT, UNKNOWN).

13. Key fields?  
   Product(code, name, price); Slot(code, product, count); CashBox(counts per denomination); Session(balance, selection).

14. Relationships?  
   Machine has one Inventory (many Slots), one CashBox, one Session, one current MachineState.

15. Interfaces vs concrete?  
   MachineState interface: Idle, HasMoney, Dispensing, OutOfService; pricing is a function.

> **Key takeaway:** Each fact has one owner: Inventory owns stock, CashBox owns coins, Session owns balance and choice; MachineState interface with one class per state returning a Response.

## Public API

16. VendingMachine API?  
   insert(amount) -> Response; select(code) -> Response; cancel() -> refund; restock(code, n); collect() -> cash.

## Methods

17. in_stock?  
   Computed: code exists and count > 0.

18. select check order?  
   No money, unknown, out of stock, not enough, dispense.

19. No money on select?  
   INSERT_MONEY.

20. Not enough money?  
   NEED with missing amount.

21. On dispense?  
   Reduce count, reset balance, return change.

22. cancel?  
   Return balance, reset to 0.

> **Key takeaway:** select checks in order (no money, unknown, sold out, not enough, dispense); in_stock is computed; dispensing reduces count, resets balance and returns change; cancel refunds the balance.

## Patterns and Principles

23. Which pattern?  
   State.

24. How does behaviour change?  
   Swap a small state object, not ifs.

25. SOLID shown?  
   OCP: new state is a new class; SRP: CashBox owns coins, Inventory owns stock.

## State and Flow

26. State flow?  
   Idle, insert, has money, select, dispensing, idle.

27. Out of service?  
   Refuses everything.

28. Why is Dispensing a state?  
   Models dispensing time; blocks actions during a sale.

29. Order rule?  
   Money first, then selection.

30. Change-making when coins are short?  
   Plan change from CashBox greedy; if impossible refuse sale (EXACT_CHANGE_ONLY) before dispensing.

31. Restock flow?  
   Only in OutOfService (maintenance) state; then back to Idle.

> **Key takeaway:** State pattern swaps a small state object instead of if-chains (OCP, SRP); money before selection, Dispensing blocks actions, refuse the sale if exact change can't be made, restock only in maintenance.

## Concurrency

32. Concurrency?  
   One customer at a time; single lock around each button press is enough.

## Extensibility

33. Extension: happy hour-how?  
   pricing(code, base_price) passed in; default returns base.

34. HappyHour formula?  
   base × (100 − pct) // 100.

35. Can a plain function be pricing?  
   Yes.

## Trade-offs and Failures

36. Dispense jam?  
   Refund, keep count, go OutOfService.

37. State pattern cost?  
   More classes; worth it once states have different rules.

## Testing

38. What to test?  
   Every button in every state; exact change; not-enough-money message.

> **Key takeaway:** A single lock per button press suffices, pricing is an injectable function for happy hour, a jam refunds and goes OutOfService, State costs extra classes, and test every button in every state.

**Takeaway:** State object drives behaviour; money before selection; stock computed; pricing injectable.
