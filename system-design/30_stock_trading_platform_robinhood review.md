# Stock Trading Platform - Robinhood — Review

## Key Takeaways to Remember

- **Strong consistency for orders**; minimize expensive exchange connections.
- **Persist order intent ('pending') before calling the exchange**.
- **Write DB first, then notify** (CDC or outbox) to avoid contradictory states.
- **Reject stale updates with sequence numbers / forward-only transitions**.
- **SSE + symbol-partitioned pub/sub** for live prices.
- **Separate market-data latency from execution latency**.

## Key Takeaways

### Requirements

1. **Q:** Why minimize exchange data feed connections?
   A: They are expensive and limited in number.

2. **Q:** What pattern minimizes exchange connections?
   A: A single aggregator with few connections per exchange, fanning out internally.

3. **Q:** What consistency do orders require?
   A: Strong consistency; users acting on stale order data make costly mistakes.

4. **Q:** How is strong order consistency achieved?
   A: Synchronous writes to a single source of truth before confirming; no async replication.

5. **Q:** What two latencies matter in trading?
   A: Market data latency and order execution latency, quantified separately.

### Core Entities

6. **Q:** What are the three core entities?
   A: Symbol, User, and Order.

### API

7. **Q:** Singular or plural paths?
   A: Plural: GET /orders, GET /symbols/:symbol.

8. **Q:** REST polling or push for live prices?
   A: WebSockets or SSE push updates in real time.

9. **Q:** How are co-requested symbols fetched efficiently?
   A: Batch: GET /symbols?name[]=AAPL&name[]=TSLA.

10. **Q:** Why not mix offset pagination with timestamp filters?
    A: New items cause duplicates or skips; use last-seen-ID cursors.

### High Level Design

11. **Q:** Why store orders locally before/alongside exchange submission?
    A: The exchange is external; your DB is the source of truth for order state.

12. **Q:** What fields does an order record need?
    A: order_id, user_id, symbol, side, quantity, price, status, timestamp.

13. **Q:** How do exchange responses update order status?
    A: Dispatch Gateway gets callback/polling response; Order Service writes status.

14. **Q:** Why name terminal statuses explicitly?
    A: 'executed' or 'failed' show full lifecycle understanding.

### Deep Dives

15. **Q:** Why do SSE connections need sticky sessions?
    A: Reconnects to another instance lose the client's subscription.

16. **Q:** Write DB or notify client first?
    A: Write final state first, then notify, avoiding 'filled' vs 'pending' contradictions.

17. **Q:** How is DB-write-first notification ordering guaranteed? (conflict)
    A: Takeaways: CDC on committed rows; My Answers: transactional outbox.

18. **Q:** How are concurrent worker updates kept consistent? (conflict)
    A: Takeaways: TTL distributed lock plus forward-only transitions; My Answers: sequence_num conditional update.

19. **Q:** What is an idempotent forward transition?
    A: Allow 'pending' to 'filled', never backwards.

## My Answers

### High Level Design

20. **Q:** How does the Symbol Service know latest prices?
    A: WebSocket to exchange API; updates cache in real time.

21. **Q:** What is the basic order flow?
    A: Record order in DB, send to exchange, confirm to client on receipt.

22. **Q:** How does the Order Service track order state?
    A: Exchange publishes order updates over WebSocket.

### Deep Dives

23. **Q:** How are real-time prices delivered?
    A: Clients subscribe via SSE; Symbol Service maps symbol to client set.

24. **Q:** What does the Price Processor do?
    A: Subscribes to exchange, partitioned by symbol, publishes to Redis pub/sub per symbol.

25. **Q:** Which topics do Symbol Services subscribe to?
    A: Only symbols their connected users want.

26. **Q:** How is subscription load balanced?
    A: Route users to servers already subscribed to their symbols or under low load.

27. **Q:** What price update delay is targeted with throttling?
    A: Under 200ms.

28. **Q:** How is order storage made consistent?
    A: Relational DB partitioned by userId.

29. **Q:** What does userId partitioning guarantee?
    A: Atomic updates, read-your-writes, all user orders on one partition.

30. **Q:** What order statuses exist?
    A: pending, submitted, filled, failed.

31. **Q:** Why store 'pending' before submitting?
    A: Documents intent; otherwise a crash leaves unknown outstanding exchange orders.

32. **Q:** What happens after synchronous exchange submission?
    A: Store externalOrderId; set status 'submitted'; respond to client.

33. **Q:** How are stuck 'pending' orders resolved?
    A: Periodic job queries exchange, then marks failed if never submitted.

34. **Q:** How are out-of-order exchange updates rejected?
    A: UPDATE ... WHERE external_order_id = ? AND sequence_num < new.

35. **Q:** How is the outbox published?
    A: Publisher pushes to Kafka partitioned by userId; marks published after ack.

36. **Q:** How does the client avoid contradictory states?
    A: Discards events with sequence numbers lower than already displayed.

37. **Q:** What happens on client reconnect?
    A: Sends last-known sequence; server replays from Kafka or queries DB.
