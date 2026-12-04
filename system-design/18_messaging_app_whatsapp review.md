# Messaging App - WhatsApp — Review

## Key Takeaways to Remember

- **NFRs: <500ms delivery, at-least-once, fault tolerance** at ~1B DAU.
- **WebSockets for receive path; server acks every message**.
- **Per-recipient (per-client) Inbox** tracks delivery for offline users.
- **Redis pub/sub keyed by clientId**; subscription tied to the connection lifecycle.
- **Separate durable device registration from ephemeral presence** (TTL + heartbeat).
- **Media via presigned S3 URLs**; messages store only the key.

## Key Takeaways

### Requirements

1. **Q:** What are the three core NFRs for WhatsApp-scale messaging?
   A: Low latency (<500ms), guaranteed delivery (at-least-once), and fault tolerance.

2. **Q:** What delivery semantics are required?
   A: At-least-once.

3. **Q:** What DAU does WhatsApp operate at?
   A: Roughly 1 billion.

4. **Q:** What does this scale justify?
   A: Avoiding centralized persistent message storage to reduce load and protect privacy.

### Core Entities

5. **Q:** Why model Chat separately from Messages?
   A: Chat holds participants and type; eases querying and supports group and direct flows.

### API

6. **Q:** Why must the server ack received WebSocket messages?
   A: Otherwise the client can't know success or failure, and can't retry.

7. **Q:** Why include chatId in every server push event?
   A: Users are in many chats; client routes events to the right window.

8. **Q:** Why separate client actions from server push events?
   A: E.g., modifyChatParticipants vs chatUpdate; mixing directions is harder to reason about.

9. **Q:** Where should WebSocket user identity come from?
   A: Authenticated session/token at connection time; payload userId allows spoofing.

### High Level Design

10. **Q:** Why are WebSockets (or SSE) required for receiving?
    A: Regular HTTP closes after response; server can't push new messages.

11. **Q:** Track offline delivery per message or per recipient?
    A: Per recipient; a 10-person group message needs 10 delivery records.

12. **Q:** What fields does an Inbox table need?
    A: recipientId, messageId, status, and timestamp.

13. **Q:** How are media attachments handled?
    A: Client gets presigned URL via chat server, uploads to S3; Message stores only the S3 key.

14. **Q:** Why include timestamps in message/inbox tables?
    A: Chronological sorting and retention policies like deleting undelivered entries after 30 days.

### Deep Dives

15. **Q:** What should pub/sub channels be scoped to?
    A: clientId (or userId), not just chatId.

16. **Q:** How does cross-server multi-device delivery work?
    A: Publish to per-clientId channel; servers holding that client's socket deliver it.

17. **Q:** What two things must the Clients data separate?
    A: Durable device registration and ephemeral connection state.

18. **Q:** Why separate registration and connection state?
    A: To know whether to push live or route to the Inbox.

19. **Q:** What happens on a missed heartbeat or TCP reset?
    A: Mark clientId offline and unsubscribe from its pub/sub channel.

20. **Q:** What happens when a new device logs in?
    A: Register a new clientId and pre-populate its Inbox with the last 30 days.

## My Answers

### High Level Design

21. **Q:** How are chats stored?
    A: DynamoDB chat table plus participants table with a GSI for both lookup directions.

22. **Q:** How are messages routed in the single-server design?
    A: Hash map from userId to WebSocket connection; send to each participant.

23. **Q:** What two tables support offline delivery?
    A: Message table (in-transit messages) and Inbox table (undelivered per user).

24. **Q:** When is an Inbox entry deleted?
    A: When the user acks receipt.

25. **Q:** How are offline messages delivered on reconnect?
    A: Read all Inbox messages and send via updateMessage.

26. **Q:** What does the chat server handle for media?
    A: Only authentication to blob storage and tracking artifact URLs.

### Deep Dives

27. **Q:** How do you scale to billions of users?
    A: Scale out chat servers; Redis Pub/Sub as routing layer.

28. **Q:** What order on send?
    A: Write message to DB, then publish to each participant's topic.

29. **Q:** What steps happen on connect?
    A: Write presence (userId, serverId, connectionId, connectedAt), subscribe in Redis, mark ready.

30. **Q:** What order on clean disconnect?
    A: Unsubscribe from Redis first, then delete presence row.

31. **Q:** Why unsubscribe before deleting presence?
    A: Never leaves a dangling subscription; gap messages fall to Inbox.

32. **Q:** How are unclean disconnects handled?
    A: WebSocket heartbeat detects dead sockets; presence TTL cleans up crashed servers.

33. **Q:** Why is brief dual-subscription harmless?
    A: Pub/sub messages are notifications; the message is in the Inbox and ack dedups.

34. **Q:** What is the trade-off after unclean disconnect?
    A: Notifications to dead subscriptions drop, but Inbox delivers on reconnect.

35. **Q:** What changes for multiple clients per user?
    A: Clients table, subscribe per clientId, send to all clients, per-client Inbox.

36. **Q:** Clients vs ClientPresence tables?
    A: Clients: durable device list; ClientPresence: transient socket state with short TTL.

37. **Q:** How are duplicate presence rows for one clientId avoided?
    A: Conditional upsert keyed on clientId; old server detects loss and unsubscribes.

38. **Q:** Why rely on TTL over explicit deletes for presence?
    A: High churn; keeps the write path cheap.
