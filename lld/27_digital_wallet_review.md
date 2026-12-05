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

## Classes

11. Core classes?  
   Wallet, PaymentMethod, PaymentGateway, GatewayRouter, Merchant, Transaction, WalletService.

12. Who changes a balance?  
   Only the wallet, under its lock.

## Methods

13. Idempotency?  
   Claim key first; existing result returned.

14. transfer results?  
   OK, INSUFFICIENT_FUNDS, INVALID.

15. INVALID when?  
   Unknown wallet, same wallet, amount ≤ 0.

16. withdraw_to_bank order?  
   Debit first, payout, credit back on failure.

## Patterns and Principles

17. Which pattern?  
   Strategy for gateways and methods.

18. Money rule?  
   Check first, change last, undo on failure.

## Concurrency

19. Transfer lock order?  
   Both wallets in wallet_id order.

20. Why fixed order?  
   Avoids deadlock regardless of direction.

21. Key locking?  
   One lock per key.

## Extensibility

22. Extension: bank down-how?  
   FallbackPayout plugs into payout parameter.

23. What does it do?  
   Tries gateways in order; records names tried.

24. Does WalletService change?  
   No.

## Trade-offs and Failures

25. Charged but response lost?  
   Retry same key so provider dedupes.

26. Plus?  
   Daily reconciliation.

**Takeaway:** Ordered wallet locks, idempotency key first, debit-payout-creditback.
