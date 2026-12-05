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

## Classes

7. Core classes?  
   Product, Slot, Inventory, CashBox, Session, Response, MachineState, VendingMachine.

8. What does Session hold?  
   Customer's money and choice.

9. What do states return?  
   A Response.

10. Design idea?  
   Each fact has one owner.

## Methods

11. in_stock?  
   Computed: code exists and count > 0.

12. select check order?  
   No money, unknown, out of stock, not enough, dispense.

13. No money on select?  
   INSERT_MONEY.

14. Not enough money?  
   NEED with missing amount.

15. On dispense?  
   Reduce count, reset balance, return change.

16. cancel?  
   Return balance, reset to 0.

## Patterns and Principles

17. Which pattern?  
   State.

18. How does behaviour change?  
   Swap a small state object, not ifs.

## State and Flow

19. State flow?  
   Idle, insert, has money, select, dispensing, idle.

20. Out of service?  
   Refuses everything.

21. Why is Dispensing a state?  
   Models dispensing time; blocks actions during a sale.

22. Order rule?  
   Money first, then selection.

## Extensibility

23. Extension: happy hour-how?  
   pricing(code, base_price) passed in; default returns base.

24. HappyHour formula?  
   base × (100 − pct) // 100.

25. Can a plain function be pricing?  
   Yes.

**Takeaway:** State object drives behaviour; money before selection; stock computed; pricing injectable.
