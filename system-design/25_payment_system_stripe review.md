# Payment System - Stripe — Review

## Key Takeaways to Remember

- **Money as integers in smallest unit**—never floats.
- **PaymentIntent (lifecycle) vs Transaction (money movement)**.
- **Tokenize cards; decrypt only in an isolated vault with HSM keys**.
- **Offsets = at-least-once**; get exactly-once via idempotency keys.
- **CDC + immutable event log** for durability and PCI-DSS audit.
- **Reconcile with conditional state updates**; dedicated shards for whale merchants.

## Key Takeaways

### Requirements

1. **Q:** What are the two durability concerns in financial systems?
   A: No transaction data lost (reliability) and full audit trail (compliance).

2. **Q:** Which regulation requires complete payment history?
   A: PCI-DSS.

### Core Entities

3. **Q:** What is a PaymentIntent?
   A: Central entity tracking a payment's lifecycle; source of truth for one payment.

4. **Q:** What states does a PaymentIntent hold?
   A: E.g., pending, processing, succeeded, failed.

5. **Q:** What is a Transaction record?
   A: Individual money-movement event tied to a PaymentIntent.

6. **Q:** Why can one PaymentIntent have multiple Transactions?
   A: Charge, partial refund, dispute—tracked without overwriting history.

7. **Q:** What does the Merchant entity store?
   A: Bank account details for payouts and API keys for authentication.

### API

8. **Q:** How should currency amounts be represented?
   A: Integers in smallest unit; $12.31 becomes 1231.

9. **Q:** Why avoid floats for money?
   A: Floats can't precisely represent many decimals, causing rounding bugs.

10. **Q:** How does card tokenization work?
    A: Client sends card data to PCI-compliant tokenizer; API receives only a short-lived token.

11. **Q:** What does tokenization reduce?
    A: Your PCI compliance scope; card data never touches your servers.

12. **Q:** Webhooks vs polling for merchant status?
    A: Webhooks: push POST to merchant URL on status change; more efficient and real-time.

### High Level Design

13. **Q:** How should shared-DB writes be shown on diagrams?
    A: Labeled arrow from writing service to DB, annotating the table.

14. **Q:** PaymentIntent vs Transaction jobs?
    A: Intent tracks overall lifecycle; Transaction tracks an attempt (network, currency, timestamp).

15. **Q:** Why keep them separate?
    A: Retry failed transactions without losing payment context.

16. **Q:** Where does customerId belong?
    A: On Transaction; customer is unknown when the merchant creates the intent.

### Deep Dives

17. **Q:** What Kafka partition key is used? (conflict)
    A: Takeaways: merchant_id; My Answers: payment_intent_id.

18. **Q:** Why not partition by paymentIntent_id (Takeaways)?
    A: Unique, short-lived keys create unmanageable transient partitions.

19. **Q:** What do Kafka consumer offsets guarantee?
    A: At-least-once, not exactly-once.

20. **Q:** How is processing made effectively exactly-once?
    A: Store processed event IDs; check and act in one atomic transaction.

21. **Q:** Encryption vs signing?
    A: Encryption gives confidentiality; signing proves authenticity without hiding data.

22. **Q:** Which key encrypts card data?
    A: Public key encrypts; private key in an HSM decrypts.

23. **Q:** What is an HSM?
    A: Tamper-resistant hardware where the private key never exists in plaintext in software.

24. **Q:** What does salting a hot merchant key break?
    A: Single-shard queries for that merchant; you must hit multiple shards.

25. **Q:** How are salted sub-keys located? (conflict)
    A: Takeaways: routing table cached in Redis; My Answers: routing service with ZooKeeper/routing cache.

## My Answers

### High Level Design

26. **Q:** How does a merchant initiate payment?
    A: POST /payment-intents with amount, currency, description; status 'created'.

27. **Q:** What does the Transaction Service do?
    A: Creates 'pending' transaction, sends authorization, listens for network callbacks.

28. **Q:** How do merchants check status?
    A: GET /payment-intents/{id} returning status, errors, transaction details.

### Deep Dives

29. **Q:** How are merchants authenticated?
    A: Public API key plus secret key signing requests with timestamp and nonce.

30. **Q:** What attacks does request signing prevent?
    A: Request tampering and replay attacks.

31. **Q:** What timestamp window is accepted?
    A: Typically 5–15 minutes.

32. **Q:** Why check nonce reuse?
    A: Prevents replaying a previously valid request.

33. **Q:** How is card data protected in transit?
    A: SDK encrypts with public key in browser, sent over HTTPS.

34. **Q:** What does the merchant receive?
    A: Only a token for future transactions.

35. **Q:** What is the Card Vault Service?
    A: Isolated PCI zone that alone decrypts card data and maps tokens.

36. **Q:** How is the token generated?
    A: Random UUID unrelated to the card number.

37. **Q:** How long is raw card data in memory?
    A: Milliseconds, then explicitly zeroed out.

38. **Q:** How is card data sent to the processor?
    A: Direct mutual TLS from the Card Vault, never logged.

39. **Q:** What controls harden the vault?
    A: Hardware attestation, ephemeral compute, decryption audit logs, egress restricted to processors.

40. **Q:** How is no transaction data lost?
    A: DB for current state, CDC from WAL to Kafka, archived to S3.

41. **Q:** What Kafka durability settings?
    A: Replication across brokers and AZs; replication factor 3.

42. **Q:** What API response time is claimed?
    A: Sub-10ms from an optimized operational database.

43. **Q:** How are offsets committed for exactly-once?
    A: Manually, after processing and side effects complete.

44. **Q:** How are duplicate webhooks prevented?
    A: SET NX webhook_sent:{event_id}:{webhook_url} 1 EX 86400.

45. **Q:** How are analytics writes made idempotent?
    A: INSERT ... ON CONFLICT (event_id) DO NOTHING.

46. **Q:** How is exactly-once achieved for Kafka-to-Kafka?
    A: Transactional producer with read_committed isolation.

47. **Q:** What does event sourcing add?
    A: Every state change is an immutable event; state derived by replay.

48. **Q:** What is the key reconciliation insight?
    A: Record intention (network, reference ID) before calling the network.

49. **Q:** What triggers reconciliation queries?
    A: Timeout events consumed by the reconciliation service.

50. **Q:** How is reconciliation's state update made safe?
    A: Conditional UPDATE with version and status IN ('pending', 'processing').

51. **Q:** What if the update affects zero rows?
    A: Re-read; no-op if already succeeded, else retry with new version.

52. **Q:** When use SELECT ... FOR UPDATE?
    A: For critical multi-step operations needing atomicity.

53. **Q:** How many Kafka partitions for 10,000 TPS?
    A: 3–5.

54. **Q:** What DB write rate is expected?
    A: Around 1,000 writes per second; Postgres with read replicas.

55. **Q:** What retention policy applies?
    A: Move transactions older than 3–6 months to cold storage.

56. **Q:** What defines a whale merchant?
    A: More than ~5% of total traffic; gets dedicated shards.

57. **Q:** How are largest whales sub-sharded?
    A: merchant_id + hash(payment_intent_id) % N on dedicated infrastructure.

58. **Q:** When does the rebalancer migrate merchants?
    A: When a shard exceeds ~70% utilization.

59. **Q:** How is migration done without downtime?
    A: Dual-write, background copy, switch reads, stop old writes.

60. **Q:** How are aggregate analytics kept off operational shards?
    A: Route through Kafka and S3 data lake.
