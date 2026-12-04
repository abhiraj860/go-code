# Donations Website — Review

## Key Takeaways to Remember

- **Idempotency keys prevent double charges**; store them with a unique constraint.
- **Separate Donation (intent) from Payment (attempt lifecycle)**.
- **Totals: only SUM status = SUCCESS**; staleness bound (<5s) beats strict consistency.
- **Fan out to 100k viewers with SSE + pub/sub**, coalescing to one update per second.
- **Guard every state transition with a conditional UPDATE**; whoever commits first wins.
- **Reconcile against settlement files** with idempotency at every pipeline stage.

## Key Takeaways

### Requirements

1. **Q:** How should NFRs for a financial system be stated?
   A: Anchored to measurable targets: TPS, max staleness seconds, zero duplicates or dropped events.

2. **Q:** What metric suits live donation totals?
   A: A staleness threshold (e.g., under 5 seconds), not strict real-time consistency.

3. **Q:** What does a staleness threshold let you choose?
   A: Eventually consistent, HA designs like read replicas or cached counters, not distributed transactions.

### Core Entities

4. **Q:** Donation vs Payment entity?
   A: Donation is intent to give; Payment tracks an attempt's lifecycle (pending, succeeded, failed).

5. **Q:** Why separate Donation and Payment?
   A: Handle retries, provider failover, and reconciliation without corrupting the donation record.

### API

6. **Q:** Why paginate GET /charities?
   A: Otherwise thousands of records could slow or crash the service under load.

7. **Q:** What pagination forms are mentioned?
   A: ?page=1&limit=20 or a cursor like ?cursor=abc123.

8. **Q:** What is an idempotency key?
   A: Unique client key in a header; repeated key returns the original response, not a duplicate charge.

9. **Q:** What does an idempotency key protect against?
   A: Network retries or double-clicks causing double billing.

### High Level Design

10. **Q:** What minimum fields does a donation record need?
    A: donation_id, charity_id, amount, status, payment_provider_reference, idempotency_key.

11. **Q:** Why is the status field central?
    A: Drives lifecycle and allows safe webhook updates without double counting.

12. **Q:** How must totals be aggregated on read?
    A: Filter status = SUCCESS; exclude PENDING and FAILED.

13. **Q:** Why store the idempotency key on your donation record?
    A: To deduplicate on your own backend too.

14. **Q:** What is the minimum payment flow diagram?
    A: Client, donation service, payment provider, webhook handler, database, with labeled arrows.

### Deep Dives

15. **Q:** How should reconciliation discrepancies be categorized?
    A: E.g., 'missing internally', 'missing at provider', 'amount mismatch'.

16. **Q:** Why categorize discrepancies?
    A: Each has a different resolution path—auto-repair or human review.

17. **Q:** Where must idempotency be enforced in a multi-stage pipeline?
    A: At every stage, not just the entry point.

18. **Q:** What idempotency mechanism per settlement pipeline stage?
    A: File content hash, deterministic per-row key at ingestion, fingerprint per discrepancy.

19. **Q:** How are reconciliation vs late webhook races resolved? (conflict)
    A: Takeaways: CAS on a version counter; My Answers: conditional UPDATE WHERE status IN expected states.

20. **Q:** What happens to the CAS loser?
    A: Discards silently; the winner owns the state transition.

21. **Q:** What tiers must a realtime counter diagram show?
    A: SSE push tier, pub/sub bus, cache-backed snapshot endpoint, and arrows.

## My Answers

### High Level Design

22. **Q:** How do card details avoid your servers?
    A: Provider SDK (e.g., Stripe Elements) renders a secure iFrame and returns a token.

23. **Q:** What does POST /donations carry?
    A: Charity ID, amount, payment token, and idempotency key.

24. **Q:** How are duplicate charges prevented in Postgres?
    A: Unique constraint on idempotency key on a PENDING donation record.

25. **Q:** How is the final status set?
    A: Provider webhook; service validates signature then sets SUCCESS or FAILED.

26. **Q:** Simplest way to serve totals for 10 charities?
    A: SUM(amount) grouped by charityId in Postgres; cheap at that size.

27. **Q:** Alternative to aggregating per read?
    A: totalRaised column incremented in the webhook's SUCCESS transaction.

### Deep Dives

28. **Q:** Which side of the totals problem is hard?
    A: Fanning out to 100k viewers, not 500 TPS writes across 10 rows.

29. **Q:** What read load would polling cause?
    A: 50k+ RPS of duplicate read traffic.

30. **Q:** What replaces polling?
    A: Persistent SSE connections to a dedicated push tier.

31. **Q:** How many connections per push server?
    A: Roughly 10–20k.

32. **Q:** How do updates reach every push server?
    A: Pub/sub channel (Redis Pub/Sub or NATS) published by the webhook handler.

33. **Q:** How often is the DB touched per donation?
    A: Exactly once, regardless of viewer count.

34. **Q:** How are bursts smoothed?
    A: Coalesce per charity to at most one broadcast per second.

35. **Q:** What does a client do on connect/reconnect?
    A: Fetch snapshot from GET /charities (short-TTL cache) before resuming the stream.

36. **Q:** Trade-offs of the push tier?
    A: Stateful servers need graceful draining; pub/sub outage degrades to snapshot polling.

37. **Q:** What states model a failover payment attempt?
    A: INITIATED, SENT_TO_PRIMARY, PRIMARY_TIMEOUT, VERIFIED_NOT_CHARGED, SENT_TO_BACKUP.

38. **Q:** When does the circuit breaker open?
    A: After consecutive 5xx responses or timeouts from the primary.

39. **Q:** What keys are used across providers?
    A: Provider-agnostic idempotency keys.

40. **Q:** What happens to in-flight donations that timed out?
    A: Query primary status API; if no charge, retry on backup with same key.

41. **Q:** What if the primary is completely unreachable?
    A: Donation enters quarantine rather than risking a double charge.

42. **Q:** Limitations of quarantine?
    A: Delays donations; partitions mean double-charge risk can't be fully eliminated.

43. **Q:** How are slipped-through double charges handled?
    A: Caught and refunded in end-of-event settlement reconciliation.

44. **Q:** What does the recovery worker do per quarantined donation?
    A: Query primary status: SUCCESS, VERIFIED_NOT_CHARGED to backup, or stay quarantined.

45. **Q:** Which rows can the webhook handler transition?
    A: Only PENDING or QUARANTINE; otherwise zero rows update and it logs and exits.

46. **Q:** Why does arrival order not matter?
    A: Whichever path commits first wins; the loser is a harmless no-op.

47. **Q:** How do multiple recovery workers avoid the same donation?
    A: SELECT ... FOR UPDATE SKIP LOCKED.

48. **Q:** How is a late primary webhook after backup charge surfaced?
    A: Audit log records it; flagged high-priority discrepancy for refund.

49. **Q:** What does reconciliation compare?
    A: Provider settlement files line-by-line against internal SUCCESS records.

50. **Q:** Why an append-only audit log?
    A: Forensic trail for chargebacks or disputes months later.

51. **Q:** When are funds disbursed to charities?
    A: Only after reconciliation completes and discrepancies are resolved.

52. **Q:** How delayed are settlement files?
    A: Typically 1–3 business days, requiring a "funds pending" period.

53. **Q:** How are reruns of the same file rejected?
    A: ReconciliationRun unique on (providerId, settlementDate, fileHash).

54. **Q:** Why stream settlement files?
    A: Hundreds of thousands of records; avoid loading into memory.

55. **Q:** How are settlement rows matched to donations?
    A: By the provider-agnostic idempotency key.

56. **Q:** Why is missing-on-provider a second-pass check?
    A: A donation may have legitimately settled on the backup provider.

57. **Q:** How is a double charge detected?
    A: Same idempotency key in both providers' settlement files.

58. **Q:** How are duplicate discrepancy rows avoided?
    A: Unique (donationId, type, runId, providerId) with INSERT ... ON CONFLICT DO NOTHING.

59. **Q:** What resolution statuses exist?
    A: Refunded, manually approved, written off.

60. **Q:** How does a crashed worker resume?
    A: Checkpoint row offset every ~10,000 rows on the ReconciliationRun.

61. **Q:** How is one file processed by one worker?
    A: Lock on the ReconciliationRun row.

62. **Q:** Why compare on a read replica?
    A: Keeps settlement processing from interfering with live donation traffic.
