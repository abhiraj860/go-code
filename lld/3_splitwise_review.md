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

## Classes

6. Core classes?  
   Expense, Transfer, SplitStrategy, DebtSimplifier, Group, SplitwiseService.

7. What is stored?  
   Only what happened: expenses and settlements.

8. What is computed?  
   Balances, who owes whom, fewest payments.

9. Why compute balances?  
   Two copies of one fact eventually disagree.

## Methods

10. How is money represented?  
   int paise or cents.

11. split_equal leftover?  
   One unit each to first users.

12. What does Expense validate?  
   Shares add up to amount, else ValueError.

13. How is balance computed?  
   Paid minus owed, from the expense list.

14. How does simplify work?  
   Settle biggest creditor and debtor by smaller amount.

15. simplify tie-break?  
   Alphabetically first name.

16. When does simplify stop?  
   Everyone at zero.

## Patterns and Principles

17. Which pattern?  
   Strategy for split type.

## Extensibility

18. Extension: split types-interface?  
   shares(amount, users) returns dict.

19. PercentSplit validation?  
   Percentages must total 100, else ValueError.

20. PercentSplit rounding?  
   Round down; leftover one unit to first users.

21. How does add_split use Expense?  
   Becomes normal add_expense; Expense still checks sum.

## Trade-offs and Failures

22. Slow with many expenses?  
   Keep running balance as deliberate cached copy.

**Takeaway:** Store history only, compute balances, integer money, greedy debt simplification.
