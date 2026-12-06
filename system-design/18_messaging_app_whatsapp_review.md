# Messaging App - WhatsApp - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Design diagram - WhatsApp</b></summary>

![WhatsApp design](../z_assets/designs/18_messaging_app_whatsapp/design.jpg)

</details>
<details>
<summary><b>Solution - WhatsApp</b></summary>

![WhatsApp solution](../z_assets/designs/18_messaging_app_whatsapp/solution.jpg)

**Diagram (full resolution):**

![WhatsApp solution diagram](../z_assets/designs/18_messaging_app_whatsapp/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What are the three core NFRs for WhatsApp-scale messaging?  
   Low latency (<500ms), guaranteed delivery (at-least-once), and fault tolerance.

2. What delivery semantics are required?  
   At-least-once.

3. What DAU does WhatsApp operate at?  
   Roughly 1 billion.

4. What does this scale justify?  
   Avoiding centralized persistent message storage to reduce load and protect privacy.

### Core Entities

5. Why model Chat separately from Messages?  
   Chat holds participants and type; eases querying and supports group and direct flows.

### API

6. Why must the server ack received WebSocket messages?  
   Otherwise the client can't know success or failure, and can't retry.

7. Why include chatId in every server push event?  
   Users are in many chats; client routes events to the right window.

8. Why separate client actions from server push events?  
   E.g., modifyChatParticipants vs chatUpdate; mixing directions is harder to reason about.

9. Where should WebSocket user identity come from?  
   Authenticated session/token at connection time; payload userId allows spoofing.

> **Key takeaway:** WhatsApp-scale messaging needs <500ms latency, at-least-once delivery and fault tolerance at ~1B DAU, avoiding central persistent storage; model Chat separately, ack every message, include chatId in pushes, and take identity from the connection's auth.

### High Level Design

10. Why are WebSockets (or SSE) required for receiving?  
    Regular HTTP closes after response; server can't push new messages.

11. Track offline delivery per message or per recipient?  
    Per recipient; a 10-person group message needs 10 delivery records.

12. What fields does an Inbox table need?  
    recipientId, messageId, status, and timestamp.

13. How are media attachments handled?  
    Client gets presigned URL via chat server, uploads to S3; Message stores only the S3 key.

14. Why include timestamps in message/inbox tables?  
    Chronological sorting and retention policies like deleting undelivered entries after 30 days.

### Deep Dives

15. What should pub/sub channels be scoped to?  
    clientId (or userId), not just chatId.

16. How does cross-server multi-device delivery work?  
    Publish to per-clientId channel; servers holding that client's socket deliver it.

17. What two things must the Clients data separate?  
    Durable device registration and ephemeral connection state.

18. Why separate registration and connection state?  
    To know whether to push live or route to the Inbox.

19. What happens on a missed heartbeat or TCP reset?  
    Mark clientId offline and unsubscribe from its pub/sub channel.

20. What happens when a new device logs in?  
    Register a new clientId and pre-populate its Inbox with the last 30 days.

> **Key takeaway:** WebSockets enable server push; track delivery per recipient in an Inbox (recipient, message, status, timestamp); upload media to S3 via presigned URLs; scope pub/sub per clientId; separate durable device registration from ephemeral connection state and backfill new devices' inboxes.

## My Answers

### High Level Design

21. How are chats stored?  
    DynamoDB chat table plus participants table with a GSI for both lookup directions.

22. How are messages routed in the single-server design?  
    Hash map from userId to WebSocket connection; send to each participant.

23. What two tables support offline delivery?  
    Message table (in-transit messages) and Inbox table (undelivered per user).

24. When is an Inbox entry deleted?  
    When the user acks receipt.

25. How are offline messages delivered on reconnect?  
    Read all Inbox messages and send via updateMessage.

26. What does the chat server handle for media?  
    Only authentication to blob storage and tracking artifact URLs.

> **Key takeaway:** Store chats and participants in DynamoDB with a GSI, route via a userId-to-socket map on a single server, persist in-transit messages and per-user Inbox entries deleted on ack, and leave media to blob storage.

### Deep Dives

27. How do you scale to billions of users?  
    Scale out chat servers; Redis Pub/Sub as routing layer.

28. What order on send?  
    Write message to DB, then publish to each participant's topic.

29. What steps happen on connect?  
    Write presence (userId, serverId, connectionId, connectedAt), subscribe in Redis, mark ready.

30. What order on clean disconnect?  
    Unsubscribe from Redis first, then delete presence row.

31. Why unsubscribe before deleting presence?  
    Never leaves a dangling subscription; gap messages fall to Inbox.

32. How are unclean disconnects handled?  
    WebSocket heartbeat detects dead sockets; presence TTL cleans up crashed servers.

33. Why is brief dual-subscription harmless?  
    Pub/sub messages are notifications; the message is in the Inbox and ack dedups.

34. What is the trade-off after unclean disconnect?  
    Notifications to dead subscriptions drop, but Inbox delivers on reconnect.

35. What changes for multiple clients per user?  
    Clients table, subscribe per clientId, send to all clients, per-client Inbox.

36. Clients vs ClientPresence tables?  
    Clients: durable device list; ClientPresence: transient socket state with short TTL.

37. How are duplicate presence rows for one clientId avoided?  
    Conditional upsert keyed on clientId; old server detects loss and unsubscribes.

38. Why rely on TTL over explicit deletes for presence?  
    High churn; keeps the write path cheap.

> **Key takeaway:** Scale out chat servers with Redis Pub/Sub routing: persist then publish, register presence and subscribe on connect, unsubscribe before deleting presence, rely on heartbeats and presence TTLs for crashes, and lean on the Inbox plus ack dedup so lost notifications are harmless; multi-device means per-client subscriptions and inboxes.
