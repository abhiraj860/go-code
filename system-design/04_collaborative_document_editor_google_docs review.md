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

1. **Q:** What latency threshold suits real-time collaborative updates?
   A: Under 100ms, a concrete number rather than "low latency".

2. **Q:** Why do latency numbers matter here?
   A: They drive architecture decisions like WebSockets over polling.

3. **Q:** Why cap concurrent editors per document (e.g., 100)?
   A: Bounds worst-case load per document and justifies in-memory per-document state.

4. **Q:** Which consistency model suits collaborative editing?
   A: Eventual consistency.

5. **Q:** Why not strict consistency?
   A: It requires locking, which kills real-time performance.

### Core Entities

6. **Q:** What are the four core entities?
   A: User (Editor/Viewer), Document, Cursor, and Edit.

7. **Q:** Why is Cursor an entity?
   A: Tracking each user's position enables the visible real-time collaboration experience.

8. **Q:** Why model Edits separately from Document?
   A: Lets the system track, order, apply changes incrementally—basis for OT, conflicts, undo.

### API

9. **Q:** Who generates the ID on resource creation?
   A: The server, to ensure uniqueness; e.g., POST /docs takes title, returns docId.

10. **Q:** Why separate 'update' and 'cursor_position' WebSocket message types?
    A: Different payloads and frequencies; separation eases implementation and debugging.

11. **Q:** What happens when a client joins via WebSocket?
    A: Server sends full current document content so the editor starts in sync.

### High Level Design

12. **Q:** Can OT batch keystrokes over an interval?
    A: No; each keystroke must be its own atomic operation sent immediately.

13. **Q:** Why does batching break OT?
    A: You lose precise insertion ordering, preventing correct merging of concurrent edits.

14. **Q:** What metadata does each OT operation carry?
    A: Document version applied against, position, and operation type (insert/delete).

15. **Q:** Do updates travel directly between clients?
    A: No; client → Document Operations Service transforms/stores → broadcasts to other clients.

16. **Q:** What do clients do with broadcast operations?
    A: Apply client-side OT to reconcile locally pending changes.

17. **Q:** Where are cursor and presence data stored?
    A: Only in-memory on the server; never persisted.

18. **Q:** How is a disconnected user removed from presence?
    A: Use the WebSocket disconnect event to remove them from the in-memory map.

19. **Q:** When should cursor updates be broadcast?
    A: Only when the cursor actually moves, reducing message volume.

### Deep Dives

20. **Q:** What is the recovery order when a stateful WebSocket server dies? (conflict)
    A: Takeaways: node rebuilds state first, then clients reconnect; My Answers: clients reconnect, node loads on demand.

21. **Q:** How does the new node rebuild document state?
    A: Reads all stored operations from the database (like Cassandra) and replays them.

22. **Q:** Who routes reconnecting clients to the new node?
    A: The router via Zookeeper.

23. **Q:** Do cursor positions need recovery?
    A: No; they're ephemeral and clients re-send them on reconnect.

24. **Q:** How do you compact safely alongside live writes? (conflict)
    A: Takeaways: version fence at N during live writes; My Answers: wait until users disconnect.

25. **Q:** How does the version fence work?
    A: Record version N, compact up to N, store snapshot with N, replay later ops.

26. **Q:** What does the version fence prevent?
    A: Stale snapshots or missing edits that arrived during compaction.

27. **Q:** How is the snapshot-download gap closed? (conflict)
    A: Takeaways: client buffers live ops, replays skipping included ones; My Answers: server sends ops after snapshot seq.

28. **Q:** What happens to in-memory state when the last user disconnects?
    A: Evict it to free RAM.

29. **Q:** Eviction vs compaction?
    A: Separate concerns: eviction frees RAM; compaction merges stored ops into a snapshot.

30. **Q:** Where are snapshots stored? (conflict)
    A: Takeaways: blob storage (S3) with reference in metadata DB; My Answers: Document Operations DB.

31. **Q:** Why snapshot at all?
    A: Future connections bootstrap efficiently instead of replaying every historical operation.

## My Answers

### High Level Design

32. **Q:** What tracks document information on create?
    A: A load-balanced Document Metadata Service.

33. **Q:** What schemes enable concurrent editing?
    A: CRDTs or Operational Transform; this design uses OT.

34. **Q:** Where are transformed operations stored?
    A: The Document Operations DB.

35. **Q:** When is an edit broadcast?
    A: After it's successfully written to the Document Operations DB.

36. **Q:** How does a new client load the document initially?
    A: Load all operations from the DB and send them to the client.

37. **Q:** How is presence tracked per document?
    A: A small in-memory struct per connected user, updated and broadcast on changes.

38. **Q:** What happens when a WebSocket hangs up?
    A: The disconnect is pushed to all connected users.

### Deep Dives

39. **Q:** How many connections per Document Service host?
    A: Probably a million+, so likely O(100) hosts.

40. **Q:** Why route by consistent hash on document ID?
    A: OT must be applied by one service before writing to the Operations DB.

41. **Q:** How do clients find their Document Service?
    A: Connect anywhere; get redirected via document-ID hash and Zookeeper-held ranges.

42. **Q:** How are operations arriving during recovery handled?
    A: Mark document "recovering", queue incoming ops, apply after history loads.

43. **Q:** How is recovery replay sped up?
    A: Periodic snapshots after N operations; replay only ops since the snapshot.

44. **Q:** Name three document storage optimizations.
    A: Evict on last disconnect, compact edits into one operation, archive dormant docs to S3.

45. **Q:** How are "cold" documents loaded?
    A: Load from blob storage, store into Document Operations DB, then serve.

46. **Q:** What does the archive record about the snapshot?
    A: The last operation sequence number included (e.g., ops 1–1000).

47. **Q:** What state is a rehydrating document marked?
    A: "Warming up" with the snapshot's last sequence number.

48. **Q:** How does the client reach current state after snapshot download?
    A: Apply snapshot as base, then deltas with higher sequence numbers using OT.

49. **Q:** How are deltas for very active cold documents served fast?
    A: Keep recent N operations (say 100) in Redis.
