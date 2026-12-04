# 12 · ATM — Review

## Requirements

1. Authentication?  
   Insert card, enter PIN.

2. States?  
   Idle, has card, authenticated, dispensing.

3. Operations?  
   Check balance, withdraw, deposit.

4. Withdrawal condition?  
   Enough account balance and machine cash.

5. Dispensing rule?  
   Amount through note denominations, largest first.

6. Wrong PINs?  
   Card blocked after repeated failures.

7. Cancel?  
   Any step; card returned.

8. Records?  
   Every transaction recorded; receipt provided.

## Classes

9. Core classes?  
   Account, BankService, NoteDispenser, CashDispenser, Transaction, Session, ATMState, ATM.

10. Who owns money and PIN attempts?  
   The bank.

11. Who owns the notes?  
   The dispenser.

12. What does the ATM do per button?  
   Asks its state.

## Methods

13. is_blocked?  
   Computed: wrong ≥ 3.

14. plan(amount)?  
   Greedy largest first, limited by counts; None if inexact.

15. Does planning change anything?  
   No.

16. check_pin on blocked card?  
   Always false.

17. Wrong PIN?  
   wrong + 1.

18. Right PIN?  
   Resets wrong to 0.

## Patterns and Principles

19. Which patterns?  
   State, plus Chain of Responsibility for notes.

20. Money rule?  
   Check first, change last, with an undo.

## State and Flow

21. Withdraw order?  
   Blocked, no plan, low balance, debit, dispense.

22. Dispenser fails?  
   Credit back; DISPENSE_FAILED; notes untouched.

23. Withdraw success?  
   Take notes; return plan.

## Concurrency

24. Two ATMs, same account?  
   Lock inside Account around withdraw and deposit.

## Extensibility

25. Extension: bank chooses note make-up—how?  
   planner(amount, notes) passed into ATM.

26. Planners?  
   largest_first default, smallest_first; both greedy.

27. What stays unchanged?  
   withdraw.

**Takeaway:** Plan first, debit, dispense, credit back on failure; state drives buttons.
