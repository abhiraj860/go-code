# 27 · Digital Wallet - Review

## Requirements

1. Wallet?  
   Balance per user.

2. Add money?  
   From bank account or card.

3. Payments?  
   Transfer to wallets; pay merchants.

4. History?  
   Transactions with status.

5. Gateways?  
   Swappable without other changes.

6. Transfer atomicity?  
   Debit and credit both, or neither.

7. Low balance?  
   Payment rejected.

8. Concurrency?  
   Balances correct under many transactions.

9. Failed payments?  
   Refunded or retried.

10. Repeated request?  
   Not processed twice.

11. Out of scope?  
   KYC flow detail, credit, currency exchange.

## Classes

12. Core classes?  
   Wallet, PaymentMethod, PaymentGateway, GatewayRouter, Merchant, Transaction, WalletService.

13. Who changes a balance?  
   Only the wallet, under its lock.

14. Enums?  
   TxnType (TOPUP, TRANSFER, PAYMENT, WITHDRAW, REFUND), TxnStatus (PENDING, SUCCESS, FAILED).

15. Key fields?  
   Wallet(id, user, balance, currency, lock); Transaction(id, key, type, from, to, amount, status, time).

16. Relationships?  
   User has one Wallet; Wallet has many Transactions; GatewayRouter has many PaymentGateways.

## Public API

17. WalletService API?  
   top_up(wallet, amount, method, key); transfer(from, to, amount, key); pay(wallet, merchant, amount, key); withdraw_to_bank(wallet, amount, key); history(wallet).

## Methods

18. Idempotency?  
   Claim key first; existing result returned.

19. transfer results?  
   OK, INSUFFICIENT_FUNDS, INVALID.

20. INVALID when?  
   Unknown wallet, same wallet, amount ≤ 0.

21. withdraw_to_bank order?  
   Debit first, payout, credit back on failure.

## Patterns and Principles

22. Which pattern?  
   Strategy for gateways and methods.

23. Money rule?  
   Check first, change last, undo on failure.

24. SOLID shown?  
   OCP: new gateway; DIP: service depends on PaymentGateway interface.

## State and Flow

25. Transaction states?  
   PENDING -> SUCCESS, or PENDING -> FAILED with refund; never back.

## Concurrency

26. Transfer lock order?  
   Both wallets in wallet_id order.

27. Why fixed order?  
   Avoids deadlock regardless of direction.

28. Key locking?  
   One lock per key.

## Extensibility

29. Extension: bank down-how?  
   FallbackPayout plugs into payout parameter.

30. What does it do?  
   Tries gateways in order; records names tried.

31. Does WalletService change?  
   No.

## Trade-offs and Failures

32. Charged but response lost?  
   Retry same key so provider dedupes.

33. Plus?  
   Daily reconciliation.

34. Double-entry ledger?  
   Each move writes debit and credit rows summing to zero; balance = sum of rows.

35. Limits and KYC?  
   Check daily and per-txn limits by KYC level before debit.

## Testing

36. What to test?  
   Same key twice returns first result; opposite transfers in parallel don't deadlock.

**Takeaway:** Ordered wallet locks, idempotency key first, debit-payout-creditback.
