# Stock Trading Platform - Robinhood - Review

## Key Takeaways to Remember

- **Strong consistency for orders**; minimize expensive exchange connections.
- **Persist order intent ('pending') before calling the exchange**.
- **Write DB first, then notify** (CDC or outbox) to avoid contradictory states.
- **Reject stale updates with sequence numbers / forward-only transitions**.
- **SSE + symbol-partitioned pub/sub** for live prices.
- **Separate market-data latency from execution latency**.

## Key Takeaways

### Requirements

1. Why minimize exchange data feed connections?  
   They are expensive and limited in number.

2. What pattern minimizes exchange connections?  
   A single aggregator with few connections per exchange, fanning out internally.

3. What consistency do orders require?  
   Strong consistency; users acting on stale order data make costly mistakes.

4. How is strong order consistency achieved?  
   Synchronous writes to a single source of truth before confirming; no async replication.

5. What two latencies matter in trading?  
   Market data latency and order execution latency, quantified separately.

### Core Entities

6. What are the three core entities?  
   Symbol, User, and Order.

### API

7. Singular or plural paths?  
   Plural: GET /orders, GET /symbols/:symbol.

8. REST polling or push for live prices?  
   WebSockets or SSE push updates in real time.

9. How are co-requested symbols fetched efficiently?  
   Batch: GET /symbols?name[]=AAPL&name[]=TSLA.

10. Why not mix offset pagination with timestamp filters?  
    New items cause duplicates or skips; use last-seen-ID cursors.

### High Level Design

11. Why store orders locally before/alongside exchange submission?  
    The exchange is external; your DB is the source of truth for order state.

12. What fields does an order record need?  
    order_id, user_id, symbol, side, quantity, price, status, timestamp.

13. How do exchange responses update order status?  
    Dispatch Gateway gets callback/polling response; Order Service writes status.

14. Why name terminal statuses explicitly?  
    'executed' or 'failed' show full lifecycle understanding.

### Deep Dives

15. Why do SSE connections need sticky sessions?  
    Reconnects to another instance lose the client's subscription.

16. Write DB or notify client first?  
    Write final state first, then notify, avoiding 'filled' vs 'pending' contradictions.

17. How is DB-write-first notification ordering guaranteed? (conflict)  
    Takeaways: CDC on committed rows; My Answers: transactional outbox.

18. How are concurrent worker updates kept consistent? (conflict)  
    Takeaways: TTL distributed lock plus forward-only transitions; My Answers: sequence_num conditional update.

19. What is an idempotent forward transition?  
    Allow 'pending' to 'filled', never backwards.

## My Answers

### High Level Design

20. How does the Symbol Service know latest prices?  
    WebSocket to exchange API; updates cache in real time.

21. What is the basic order flow?  
    Record order in DB, send to exchange, confirm to client on receipt.

22. How does the Order Service track order state?  
    Exchange publishes order updates over WebSocket.

### Deep Dives

23. How are real-time prices delivered?  
    Clients subscribe via SSE; Symbol Service maps symbol to client set.

24. What does the Price Processor do?  
    Subscribes to exchange, partitioned by symbol, publishes to Redis pub/sub per symbol.

25. Which topics do Symbol Services subscribe to?  
    Only symbols their connected users want.

26. How is subscription load balanced?  
    Route users to servers already subscribed to their symbols or under low load.

27. What price update delay is targeted with throttling?  
    Under 200ms.

28. How is order storage made consistent?  
    Relational DB partitioned by userId.

29. What does userId partitioning guarantee?  
    Atomic updates, read-your-writes, all user orders on one partition.

30. What order statuses exist?  
    pending, submitted, filled, failed.

31. Why store 'pending' before submitting?  
    Documents intent; otherwise a crash leaves unknown outstanding exchange orders.

32. What happens after synchronous exchange submission?  
    Store externalOrderId; set status 'submitted'; respond to client.

33. How are stuck 'pending' orders resolved?  
    Periodic job queries exchange, then marks failed if never submitted.

34. How are out-of-order exchange updates rejected?  
    UPDATE ... WHERE external_order_id = ? AND sequence_num < new.

35. How is the outbox published?  
    Publisher pushes to Kafka partitioned by userId; marks published after ack.

36. How does the client avoid contradictory states?  
    Discards events with sequence numbers lower than already displayed.

37. What happens on client reconnect?  
    Sends last-known sequence; server replays from Kafka or queries DB.
