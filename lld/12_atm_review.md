# 12 · ATM - Review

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

9. Out of scope?  
   Bank network protocol, card chip details, cheque deposit.

10. Non-functional asks?  
   Never lose money, safe if hardware fails, works with concurrent use of one account.

> **Key takeaway:** Requirements: card + PIN auth, states, balance/withdraw/deposit, withdraw needs both account balance and machine cash, greedy note dispensing, block after repeated wrong PINs, cancel anytime, and never lose money.

## Classes

11. Core classes?  
   Account, BankService, NoteDispenser, CashDispenser, Transaction, Session, ATMState, ATM.

12. Who owns money and PIN attempts?  
   The bank.

13. Who owns the notes?  
   The dispenser.

14. What does the ATM do per button?  
   Asks its state.

15. Enums?  
   TransactionType (BALANCE, WITHDRAW, DEPOSIT), TransactionStatus (OK, FAILED), ATM state names.

16. Key fields?  
   Account(id, balance, pin_hash, wrong, lock); Transaction(id, account, type, amount, status, time).

17. Hardware abstractions?  
   CardReader, Keypad, Screen, CashDispenser, Printer as interfaces; fakes in tests.

18. Relationships?  
   ATM has one current ATMState, one CashDispenser (chain of NoteDispensers), talks to BankService.

> **Key takeaway:** Bank owns money and PIN attempts, dispenser owns notes, ATM delegates each button to its current state; hardware behind interfaces so tests use fakes.

## Public API

19. ATM API?  
   insert_card(card); enter_pin(pin); balance(); withdraw(amount); deposit(amount); cancel().

## Methods

20. is_blocked?  
   Computed: wrong ≥ 3.

21. plan(amount)?  
   Greedy largest first, limited by counts; None if inexact.

22. Does planning change anything?  
   No.

23. check_pin on blocked card?  
   Always false.

24. Wrong PIN?  
   wrong + 1.

25. Right PIN?  
   Resets wrong to 0.

> **Key takeaway:** is_blocked is computed (wrong >= 3); plan(amount) is greedy, bounded by note counts, returns None if inexact, and changes nothing; correct PIN resets the counter.

## Patterns and Principles

26. Which patterns?  
   State, plus Chain of Responsibility for notes.

27. Money rule?  
   Check first, change last, with an undo.

28. Command pattern?  
   Each operation as a Transaction command with execute and record; easy to add new ones.

29. SOLID shown?  
   DIP: ATM depends on hardware interfaces; OCP: new planner or operation without edits.

## State and Flow

30. Withdraw order?  
   Blocked, no plan, low balance, debit, dispense.

31. Dispenser fails?  
   Credit back; DISPENSE_FAILED; notes untouched.

32. Withdraw success?  
   Take notes; return plan.

33. Daily limit?  
   Bank checks sum of today's withdrawals before debit.

34. Deposit flow?  
   Count notes -> credit account -> record -> receipt.

> **Key takeaway:** State + Chain of Responsibility for notes (Command for operations); withdraw checks blocked, plan, balance, then debits and dispenses, crediting back if the dispenser fails: check first, change last, undo.

## Concurrency

35. Two ATMs, same account?  
   Lock inside Account around withdraw and deposit.

## Extensibility

36. Extension: bank chooses note make-up-how?  
   planner(amount, notes) passed into ATM.

37. Planners?  
   largest_first default, smallest_first; both greedy.

38. What stays unchanged?  
   withdraw.

## Trade-offs and Failures

39. Cash dispensed but network lost?  
   Record locally; reconcile with bank later.

40. Card stuck or timeout?  
   Timeout returns card or retains it and ends session.

## Testing

41. What to test?  
   3 wrong PINs block; dispenser failure credits back; inexact amount refused.

> **Key takeaway:** Lock inside Account for concurrent ATMs, inject the note planner, record locally and reconcile if the network drops after dispensing, handle stuck cards with timeouts, and test blocking, failed dispense credit-back and inexact amounts.

**Takeaway:** Plan first, debit, dispense, credit back on failure; state drives buttons.
