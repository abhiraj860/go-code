# Payment System - Stripe - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - Payment System</b></summary>

![Payment System design](../z_assets/designs/25_payment_system_stripe/design.jpg)

</details>
<details>
<summary><b>Solution - Payment System</b></summary>

![Payment System solution](../z_assets/designs/25_payment_system_stripe/solution.jpg)

**Diagram (full resolution):**

![Payment System solution diagram](../z_assets/designs/25_payment_system_stripe/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What are the two durability concerns in financial systems?  
   No transaction data lost (reliability) and full audit trail (compliance).

2. Which regulation requires complete payment history?  
   PCI-DSS.

### Core Entities

3. What is a PaymentIntent?  
   Central entity tracking a payment's lifecycle; source of truth for one payment.

4. What states does a PaymentIntent hold?  
   E.g., pending, processing, succeeded, failed.

5. What is a Transaction record?  
   Individual money-movement event tied to a PaymentIntent.

6. Why can one PaymentIntent have multiple Transactions?  
   Charge, partial refund, dispute-tracked without overwriting history.

7. What does the Merchant entity store?  
   Bank account details for payouts and API keys for authentication.

> **Key takeaway:** Financial systems need no data loss and a full audit trail (PCI-DSS); PaymentIntent is the source of truth for a payment's lifecycle, with multiple Transactions per intent and Merchants holding payout details and API keys.

### API

8. How should currency amounts be represented?  
   Integers in smallest unit; $12.31 becomes 1231.

9. Why avoid floats for money?  
   Floats can't precisely represent many decimals, causing rounding bugs.

10. How does card tokenization work?  
    Client sends card data to PCI-compliant tokenizer; API receives only a short-lived token.

11. What does tokenization reduce?  
    Your PCI compliance scope; card data never touches your servers.

12. Webhooks vs polling for merchant status?  
    Webhooks: push POST to merchant URL on status change; more efficient and real-time.

### High Level Design

13. How should shared-DB writes be shown on diagrams?  
    Labeled arrow from writing service to DB, annotating the table.

14. PaymentIntent vs Transaction jobs?  
    Intent tracks overall lifecycle; Transaction tracks an attempt (network, currency, timestamp).

15. Why keep them separate?  
    Retry failed transactions without losing payment context.

16. Where does customerId belong?  
    On Transaction; customer is unknown when the merchant creates the intent.

> **Key takeaway:** Represent money as integers in the smallest unit, tokenize cards client-side to shrink PCI scope, notify merchants by webhook, label DB writes on diagrams, keep intent (lifecycle) separate from transaction (attempt), and put customerId on Transaction.

### Deep Dives

17. What Kafka partition key is used? (conflict)  
    Takeaways: merchant_id; My Answers: payment_intent_id.

18. Why not partition by paymentIntent_id (Takeaways)?  
    Unique, short-lived keys create unmanageable transient partitions.

19. What do Kafka consumer offsets guarantee?  
    At-least-once, not exactly-once.

20. How is processing made effectively exactly-once?  
    Store processed event IDs; check and act in one atomic transaction.

21. Encryption vs signing?  
    Encryption gives confidentiality; signing proves authenticity without hiding data.

22. Which key encrypts card data?  
    Public key encrypts; private key in an HSM decrypts.

23. What is an HSM?  
    Tamper-resistant hardware where the private key never exists in plaintext in software.

24. What does salting a hot merchant key break?  
    Single-shard queries for that merchant; you must hit multiple shards.

25. How are salted sub-keys located? (conflict)  
    Takeaways: routing table cached in Redis; My Answers: routing service with ZooKeeper/routing cache.

> **Key takeaway:** Partition Kafka by a stable key like merchant_id, make at-least-once effectively exactly-once by recording processed event ids atomically with the action, encrypt card data with a public key decrypted only in an HSM, and remember salting hot merchants forces multi-shard queries via a routing table.

## My Answers

### High Level Design

26. How does a merchant initiate payment?  
    POST /payment-intents with amount, currency, description; status 'created'.

27. What does the Transaction Service do?  
    Creates 'pending' transaction, sends authorization, listens for network callbacks.

28. How do merchants check status?  
    GET /payment-intents/{id} returning status, errors, transaction details.

### Deep Dives

> **Key takeaway:** Merchants create a PaymentIntent (status created), the Transaction Service creates a pending transaction, sends authorization and handles network callbacks, and merchants poll GET /payment-intents/{id}.

29. How are merchants authenticated?  
    Public API key plus secret key signing requests with timestamp and nonce.

30. What attacks does request signing prevent?  
    Request tampering and replay attacks.

31. What timestamp window is accepted?  
    Typically 5–15 minutes.

32. Why check nonce reuse?  
    Prevents replaying a previously valid request.

33. How is card data protected in transit?  
    SDK encrypts with public key in browser, sent over HTTPS.

34. What does the merchant receive?  
    Only a token for future transactions.

35. What is the Card Vault Service?  
    Isolated PCI zone that alone decrypts card data and maps tokens.

36. How is the token generated?  
    Random UUID unrelated to the card number.

> **Key takeaway:** Authenticate merchants with API key + secret-signed requests carrying timestamp (5-15 min window) and nonce to stop tampering and replay; encrypt cards in the browser SDK and return only random UUID tokens from an isolated Card Vault.

37. How long is raw card data in memory?  
    Milliseconds, then explicitly zeroed out.

38. How is card data sent to the processor?  
    Direct mutual TLS from the Card Vault, never logged.

39. What controls harden the vault?  
    Hardware attestation, ephemeral compute, decryption audit logs, egress restricted to processors.

40. How is no transaction data lost?  
    DB for current state, CDC from WAL to Kafka, archived to S3.

41. What Kafka durability settings?  
    Replication across brokers and AZs; replication factor 3.

42. What API response time is claimed?  
    Sub-10ms from an optimized operational database.

43. How are offsets committed for exactly-once?  
    Manually, after processing and side effects complete.

44. How are duplicate webhooks prevented?  
    SET NX webhook_sent:{event_id}:{webhook_url} 1 EX 86400.

> **Key takeaway:** Hold raw card data for milliseconds and send it to processors over mutual TLS from a hardened vault; never lose data via DB + CDC to Kafka (RF 3) + S3; commit offsets manually after side effects and dedup webhooks with SET NX.

45. How are analytics writes made idempotent?  
    INSERT ... ON CONFLICT (event_id) DO NOTHING.

46. How is exactly-once achieved for Kafka-to-Kafka?  
    Transactional producer with read_committed isolation.

47. What does event sourcing add?  
    Every state change is an immutable event; state derived by replay.

48. What is the key reconciliation insight?  
    Record intention (network, reference ID) before calling the network.

49. What triggers reconciliation queries?  
    Timeout events consumed by the reconciliation service.

50. How is reconciliation's state update made safe?  
    Conditional UPDATE with version and status IN ('pending', 'processing').

51. What if the update affects zero rows?  
    Re-read; no-op if already succeeded, else retry with new version.

52. When use SELECT ... FOR UPDATE?  
    For critical multi-step operations needing atomicity.

> **Key takeaway:** Use ON CONFLICT DO NOTHING for analytics, Kafka transactions with read_committed for stream exactly-once, event sourcing for immutable history, record intent before calling the network, and reconcile timeouts with version-guarded conditional updates (FOR UPDATE for critical multi-step work).

53. How many Kafka partitions for 10,000 TPS?  
    3–5.

54. What DB write rate is expected?  
    Around 1,000 writes per second; Postgres with read replicas.

55. What retention policy applies?  
    Move transactions older than 3–6 months to cold storage.

56. What defines a whale merchant?  
    More than ~5% of total traffic; gets dedicated shards.

57. How are largest whales sub-sharded?  
    merchant_id + hash(payment_intent_id) % N on dedicated infrastructure.

58. When does the rebalancer migrate merchants?  
    When a shard exceeds ~70% utilization.

59. How is migration done without downtime?  
    Dual-write, background copy, switch reads, stop old writes.

60. How are aggregate analytics kept off operational shards?  
    Route through Kafka and S3 data lake.

> **Key takeaway:** 10K TPS needs only 3-5 partitions and ~1K DB writes/s on Postgres with replicas; archive old transactions, give whale merchants dedicated sub-sharded infrastructure, migrate hot shards at ~70% with dual-write, and keep analytics on a Kafka/S3 data lake.
