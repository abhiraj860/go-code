# Donations Website - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Solution - Donations Website</b></summary>

![Donations Website solution](../z_assets/designs/09_donations_website/solution.jpg)

**Diagram (full resolution):**

![Donations Website solution diagram](../z_assets/designs/09_donations_website/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. How should NFRs for a financial system be stated?  
   Anchored to measurable targets: TPS, max staleness seconds, zero duplicates or dropped events.

2. What metric suits live donation totals?  
   A staleness threshold (e.g., under 5 seconds), not strict real-time consistency.

3. What does a staleness threshold let you choose?  
   Eventually consistent, HA designs like read replicas or cached counters, not distributed transactions.

### Core Entities

4. Donation vs Payment entity?  
   Donation is intent to give; Payment tracks an attempt's lifecycle (pending, succeeded, failed).

5. Why separate Donation and Payment?  
   Handle retries, provider failover, and reconciliation without corrupting the donation record.

### API

6. Why paginate GET /charities?  
   Otherwise thousands of records could slow or crash the service under load.

7. What pagination forms are mentioned?  
   ?page=1&limit=20 or a cursor like ?cursor=abc123.

8. What is an idempotency key?  
   Unique client key in a header; repeated key returns the original response, not a duplicate charge.

9. What does an idempotency key protect against?  
   Network retries or double-clicks causing double billing.

> **Key takeaway:** State financial NFRs as measurable targets (TPS, max staleness, zero duplicates); a staleness threshold for totals allows replicas and cached counters; separate Donation (intent) from Payment (attempt lifecycle); paginate lists; idempotency keys stop double charges from retries and double-clicks.

### High Level Design

10. What minimum fields does a donation record need?  
    donation_id, charity_id, amount, status, payment_provider_reference, idempotency_key.

11. Why is the status field central?  
    Drives lifecycle and allows safe webhook updates without double counting.

12. How must totals be aggregated on read?  
    Filter status = SUCCESS; exclude PENDING and FAILED.

13. Why store the idempotency key on your donation record?  
    To deduplicate on your own backend too.

14. What is the minimum payment flow diagram?  
    Client, donation service, payment provider, webhook handler, database, with labeled arrows.

### Deep Dives

15. How should reconciliation discrepancies be categorized?  
    E.g., 'missing internally', 'missing at provider', 'amount mismatch'.

16. Why categorize discrepancies?  
    Each has a different resolution path-auto-repair or human review.

17. Where must idempotency be enforced in a multi-stage pipeline?  
    At every stage, not just the entry point.

18. What idempotency mechanism per settlement pipeline stage?  
    File content hash, deterministic per-row key at ingestion, fingerprint per discrepancy.

19. How are reconciliation vs late webhook races resolved? (conflict)  
    Takeaways: CAS on a version counter; My Answers: conditional UPDATE WHERE status IN expected states.

20. What happens to the CAS loser?  
    Discards silently; the winner owns the state transition.

21. What tiers must a realtime counter diagram show?  
    SSE push tier, pub/sub bus, cache-backed snapshot endpoint, and arrows.

> **Key takeaway:** Donation records carry status and idempotency key, and totals sum only SUCCESS; categorize reconciliation discrepancies by resolution path, enforce idempotency at every pipeline stage, resolve webhook vs reconciliation races with conditional updates where the loser no-ops, and draw push tier, pub/sub and snapshot endpoint.

## My Answers

### High Level Design

22. How do card details avoid your servers?  
    Provider SDK (e.g., Stripe Elements) renders a secure iFrame and returns a token.

23. What does POST /donations carry?  
    Charity ID, amount, payment token, and idempotency key.

24. How are duplicate charges prevented in Postgres?  
    Unique constraint on idempotency key on a PENDING donation record.

25. How is the final status set?  
    Provider webhook; service validates signature then sets SUCCESS or FAILED.

26. Simplest way to serve totals for 10 charities?  
    SUM(amount) grouped by charityId in Postgres; cheap at that size.

27. Alternative to aggregating per read?  
    totalRaised column incremented in the webhook's SUCCESS transaction.

> **Key takeaway:** Card data stays off your servers via provider tokens; POST /donations carries charity, amount, token and idempotency key under a unique constraint; webhooks set the final status after signature checks; at small scale SUM in Postgres or increment a total in the webhook transaction.

### Deep Dives

28. Which side of the totals problem is hard?  
    Fanning out to 100k viewers, not 500 TPS writes across 10 rows.

29. What read load would polling cause?  
    50k+ RPS of duplicate read traffic.

30. What replaces polling?  
    Persistent SSE connections to a dedicated push tier.

31. How many connections per push server?  
    Roughly 10–20k.

32. How do updates reach every push server?  
    Pub/sub channel (Redis Pub/Sub or NATS) published by the webhook handler.

33. How often is the DB touched per donation?  
    Exactly once, regardless of viewer count.

34. How are bursts smoothed?  
    Coalesce per charity to at most one broadcast per second.

35. What does a client do on connect/reconnect?  
    Fetch snapshot from GET /charities (short-TTL cache) before resuming the stream.

36. Trade-offs of the push tier?  
    Stateful servers need graceful draining; pub/sub outage degrades to snapshot polling.

> **Key takeaway:** The hard part is fanning totals out to 100k viewers, not writes: replace polling with SSE push servers (~10-20k connections each) fed by Redis Pub/Sub or NATS, touch the DB once per donation, coalesce to one update per second, snapshot on reconnect, and plan for draining and pub/sub outages.

37. What states model a failover payment attempt?  
    INITIATED, SENT_TO_PRIMARY, PRIMARY_TIMEOUT, VERIFIED_NOT_CHARGED, SENT_TO_BACKUP.

38. When does the circuit breaker open?  
    After consecutive 5xx responses or timeouts from the primary.

39. What keys are used across providers?  
    Provider-agnostic idempotency keys.

40. What happens to in-flight donations that timed out?  
    Query primary status API; if no charge, retry on backup with same key.

41. What if the primary is completely unreachable?  
    Donation enters quarantine rather than risking a double charge.

42. Limitations of quarantine?  
    Delays donations; partitions mean double-charge risk can't be fully eliminated.

43. How are slipped-through double charges handled?  
    Caught and refunded in end-of-event settlement reconciliation.

44. What does the recovery worker do per quarantined donation?  
    Query primary status: SUCCESS, VERIFIED_NOT_CHARGED to backup, or stay quarantined.

45. Which rows can the webhook handler transition?  
    Only PENDING or QUARANTINE; otherwise zero rows update and it logs and exits.

> **Key takeaway:** Model failover as explicit states with a circuit breaker on the primary and provider-agnostic idempotency keys; verify timed-out charges before retrying on backup, quarantine when the primary is unreachable, and let reconciliation refund rare double charges while webhooks only transition PENDING or QUARANTINE rows.

46. Why does arrival order not matter?  
    Whichever path commits first wins; the loser is a harmless no-op.

47. How do multiple recovery workers avoid the same donation?  
    SELECT ... FOR UPDATE SKIP LOCKED.

48. How is a late primary webhook after backup charge surfaced?  
    Audit log records it; flagged high-priority discrepancy for refund.

49. What does reconciliation compare?  
    Provider settlement files line-by-line against internal SUCCESS records.

50. Why an append-only audit log?  
    Forensic trail for chargebacks or disputes months later.

51. When are funds disbursed to charities?  
    Only after reconciliation completes and discrepancies are resolved.

52. How delayed are settlement files?  
    Typically 1–3 business days, requiring a "funds pending" period.

53. How are reruns of the same file rejected?  
    ReconciliationRun unique on (providerId, settlementDate, fileHash).

54. Why stream settlement files?  
    Hundreds of thousands of records; avoid loading into memory.

> **Key takeaway:** Conditional updates make arrival order irrelevant, SKIP LOCKED spreads recovery work, and an append-only audit log records late webhooks; reconcile settlement files (1-3 days late) against SUCCESS records before disbursing, reject reruns by file hash, and stream large files.

55. How are settlement rows matched to donations?  
    By the provider-agnostic idempotency key.

56. Why is missing-on-provider a second-pass check?  
    A donation may have legitimately settled on the backup provider.

57. How is a double charge detected?  
    Same idempotency key in both providers' settlement files.

58. How are duplicate discrepancy rows avoided?  
    Unique (donationId, type, runId, providerId) with INSERT ... ON CONFLICT DO NOTHING.

59. What resolution statuses exist?  
    Refunded, manually approved, written off.

60. How does a crashed worker resume?  
    Checkpoint row offset every ~10,000 rows on the ReconciliationRun.

61. How is one file processed by one worker?  
    Lock on the ReconciliationRun row.

62. Why compare on a read replica?  
    Keeps settlement processing from interfering with live donation traffic.

> **Key takeaway:** Match settlement rows by idempotency key, check missing-on-provider after the backup pass, detect double charges across providers, dedupe discrepancies with ON CONFLICT DO NOTHING, resume crashed workers from checkpoints, lock one file per worker, and compare on a read replica.
