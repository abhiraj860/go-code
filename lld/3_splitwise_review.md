# 3 · Splitwise - Review

## Requirements

1. What can users do?  
   Register, create groups, add shared expenses, settle dues.

2. Split types?  
   Equal, exact amounts, percentages.

3. Adding split types?  
   Must be easy.

4. Balance views?  
   Per person and per group.

5. Debt simplification?  
   Reduce payments needed to clear group debts.

6. Out of scope?  
   Multi-currency, receipts upload, comments, recurring expenses.

7. Non-functional asks?  
   Exact money (no float), balances always consistent with history.

> **Key takeaway:** Requirements: groups, equal/exact/percent splits that are easy to extend, per-person and per-group balances, debt simplification, and exact integer money with balances always matching history.

## Classes

8. Core classes?  
   Expense, Transfer, SplitStrategy, DebtSimplifier, Group, SplitwiseService.

9. What is stored?  
   Only what happened: expenses and settlements.

10. What is computed?  
   Balances, who owes whom, fewest payments.

11. Why compute balances?  
   Two copies of one fact eventually disagree.

12. Key fields?  
   User(id, name); Group(id, name, members, expenses); Expense(id, payer, amount, shares); Transfer(from, to, amount).

13. Relationships?  
   Group has many Users and many Expenses; Expense has one payer and a share per user.

14. Enums?  
   SplitType (EQUAL, EXACT, PERCENT) only for input; behaviour lives in SplitStrategy.

15. Interfaces vs concrete?  
   SplitStrategy interface: EqualSplit, ExactSplit, PercentSplit; rest concrete.

16. Expense not in any group?  
   Belongs to a default per-pair or no-group ledger; same Expense class.

> **Key takeaway:** Store only history (expenses and settlements) and compute balances and transfers; SplitStrategy interface carries split behaviour, enums are just input.

## Public API

17. SplitwiseService API?  
   add_user, create_group(name, members), add_expense(group, payer, amount, split, users), settle(group, from, to, amount), balances(group) -> dict, simplify(group) -> [Transfer].

## Methods

18. How is money represented?  
   int paise or cents.

19. split_equal leftover?  
   One unit each to first users.

20. What does Expense validate?  
   Shares add up to amount, else ValueError.

21. How is balance computed?  
   Paid minus owed, from the expense list.

22. How does simplify work?  
   Settle biggest creditor and debtor by smaller amount.

23. simplify tie-break?  
   Alphabetically first name.

24. When does simplify stop?  
   Everyone at zero.

> **Key takeaway:** Money is integer cents with leftover units given to the first users; Expense validates shares sum to amount; balance = paid minus owed; greedy simplify settles largest creditor vs largest debtor.

## Patterns and Principles

25. Which pattern?  
   Strategy for split type.

26. SOLID shown?  
   OCP: new split type is a new class; SRP: DebtSimplifier only simplifies.

## State and Flow

27. Settle-up flow?  
   Record a settlement Transfer; balances recompute; history never edited.

28. Edit or delete an expense?  
   Add a reversing entry or mark deleted; history stays.

## Concurrency

29. Two adds to same group?  
   Lock per group around append; reads copy the list.

## Extensibility

30. Extension: split types-interface?  
   shares(amount, users) returns dict.

31. PercentSplit validation?  
   Percentages must total 100, else ValueError.

32. PercentSplit rounding?  
   Round down; leftover one unit to first users.

33. How does add_split use Expense?  
   Becomes normal add_expense; Expense still checks sum.

> **Key takeaway:** Strategy for split types (OCP), settle-ups and edits are new entries never edits to history, lock per group on append, and every new split still passes Expense's sum check.

## Trade-offs and Failures

34. Slow with many expenses?  
   Keep running balance as deliberate cached copy.

35. Is greedy simplify optimal?  
   No; minimum transfers is NP-hard. Greedy gives at most n-1 transfers.

## Testing

36. What to test?  
   Rounding (100 / 3), percents not 100, simplify ends with all zero.

> **Key takeaway:** Cache a running balance only as a deliberate optimisation; greedy simplify is not optimal (min transfers is NP-hard) but bounded to n-1; test rounding, bad percents, and all-zero after simplify.

**Takeaway:** Store history only, compute balances, integer money, greedy debt simplification.
