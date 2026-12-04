# Collaborative Document Editor - Google Docs — Review

## Key Takeaways to Remember

- **Eventual consistency**—strict consistency needs locking, which kills real-time editing (<100ms).
- **OT sends every keystroke as an atomic op** with version, position, and type; batching breaks OT.
- **Clients never talk directly**: server transforms, stores, and broadcasts operations.
- **Cursors/presence are in-memory only**, cleared on WebSocket disconnect.
- **Route each doc to one server via consistent hashing + Zookeeper**; rebuild state by replaying stored ops.
- **Snapshots + version fence / sequence numbers** bootstrap clients without missing or double-applying edits.

## Key Takeaways

### Requirements

1. What latency threshold suits real-time collaborative updates?  
   Under 100ms, a concrete number rather than "low latency".

2. Why do latency numbers matter here?  
   They drive architecture decisions like WebSockets over polling.

3. Why cap concurrent editors per document (e.g., 100)?  
   Bounds worst-case load per document and justifies in-memory per-document state.

4. Which consistency model suits collaborative editing?  
   Eventual consistency.

5. Why not strict consistency?  
   It requires locking, which kills real-time performance.

### Core Entities

6. What are the four core entities?  
   User (Editor/Viewer), Document, Cursor, and Edit.

7. Why is Cursor an entity?  
   Tracking each user's position enables the visible real-time collaboration experience.

8. Why model Edits separately from Document?  
   Lets the system track, order, apply changes incrementally—basis for OT, conflicts, undo.

### API

9. Who generates the ID on resource creation?  
   The server, to ensure uniqueness; e.g., POST /docs takes title, returns docId.

10. Why separate 'update' and 'cursor_position' WebSocket message types?  
    Different payloads and frequencies; separation eases implementation and debugging.

11. What happens when a client joins via WebSocket?  
    Server sends full current document content so the editor starts in sync.

### High Level Design

12. Can OT batch keystrokes over an interval?  
    No; each keystroke must be its own atomic operation sent immediately.

13. Why does batching break OT?  
    You lose precise insertion ordering, preventing correct merging of concurrent edits.

14. What metadata does each OT operation carry?  
    Document version applied against, position, and operation type (insert/delete).

15. Do updates travel directly between clients?  
    No; client → Document Operations Service transforms/stores → broadcasts to other clients.

16. What do clients do with broadcast operations?  
    Apply client-side OT to reconcile locally pending changes.

17. Where are cursor and presence data stored?  
    Only in-memory on the server; never persisted.

18. How is a disconnected user removed from presence?  
    Use the WebSocket disconnect event to remove them from the in-memory map.

19. When should cursor updates be broadcast?  
    Only when the cursor actually moves, reducing message volume.

### Deep Dives

20. What is the recovery order when a stateful WebSocket server dies? (conflict)  
    Takeaways: node rebuilds state first, then clients reconnect; My Answers: clients reconnect, node loads on demand.

21. How does the new node rebuild document state?  
    Reads all stored operations from the database (like Cassandra) and replays them.

22. Who routes reconnecting clients to the new node?  
    The router via Zookeeper.

23. Do cursor positions need recovery?  
    No; they're ephemeral and clients re-send them on reconnect.

24. How do you compact safely alongside live writes? (conflict)  
    Takeaways: version fence at N during live writes; My Answers: wait until users disconnect.

25. How does the version fence work?  
    Record version N, compact up to N, store snapshot with N, replay later ops.

26. What does the version fence prevent?  
    Stale snapshots or missing edits that arrived during compaction.

27. How is the snapshot-download gap closed? (conflict)  
    Takeaways: client buffers live ops, replays skipping included ones; My Answers: server sends ops after snapshot seq.

28. What happens to in-memory state when the last user disconnects?  
    Evict it to free RAM.

29. Eviction vs compaction?  
    Separate concerns: eviction frees RAM; compaction merges stored ops into a snapshot.

30. Where are snapshots stored? (conflict)  
    Takeaways: blob storage (S3) with reference in metadata DB; My Answers: Document Operations DB.

31. Why snapshot at all?  
    Future connections bootstrap efficiently instead of replaying every historical operation.

## My Answers

### High Level Design

32. What tracks document information on create?  
    A load-balanced Document Metadata Service.

33. What schemes enable concurrent editing?  
    CRDTs or Operational Transform; this design uses OT.

34. Where are transformed operations stored?  
    The Document Operations DB.

35. When is an edit broadcast?  
    After it's successfully written to the Document Operations DB.

36. How does a new client load the document initially?  
    Load all operations from the DB and send them to the client.

37. How is presence tracked per document?  
    A small in-memory struct per connected user, updated and broadcast on changes.

38. What happens when a WebSocket hangs up?  
    The disconnect is pushed to all connected users.

### Deep Dives

39. How many connections per Document Service host?  
    Probably a million+, so likely O(100) hosts.

40. Why route by consistent hash on document ID?  
    OT must be applied by one service before writing to the Operations DB.

41. How do clients find their Document Service?  
    Connect anywhere; get redirected via document-ID hash and Zookeeper-held ranges.

42. How are operations arriving during recovery handled?  
    Mark document "recovering", queue incoming ops, apply after history loads.

43. How is recovery replay sped up?  
    Periodic snapshots after N operations; replay only ops since the snapshot.

44. Name three document storage optimizations.  
    Evict on last disconnect, compact edits into one operation, archive dormant docs to S3.

45. How are "cold" documents loaded?  
    Load from blob storage, store into Document Operations DB, then serve.

46. What does the archive record about the snapshot?  
    The last operation sequence number included (e.g., ops 1–1000).

47. What state is a rehydrating document marked?  
    "Warming up" with the snapshot's last sequence number.

48. How does the client reach current state after snapshot download?  
    Apply snapshot as base, then deltas with higher sequence numbers using OT.

49. How are deltas for very active cold documents served fast?  
    Keep recent N operations (say 100) in Redis.
