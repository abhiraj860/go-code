# Online Chess Platform — Review

## Key Takeaways to Remember

- **CP for game state**: pause rather than diverge; 200ms moves, 500K games.
- **Ack a move only after durable commit**; recover via snapshot + replay.
- **Tickless server-authoritative clocks** with capped RTT credit.
- **Matchmaking in Redis buckets with atomic Lua claim** to avoid double matching.
- **Avoid hot rating-bucket shards**; consistent hashing/leases for worker ownership.
- **FEN for board state, ELO for matchmaking**.

## Key Takeaways

### Requirements

1. **Q:** What measurable NFRs are given?
   A: 200ms move propagation and 500K concurrent games.

2. **Q:** Consistency or availability for multiplayer game state?
   A: Consistency (CP); pause the game rather than show divergent boards.

### Core Entities

3. **Q:** What is FEN?
   A: Forsyth-Edwards Notation, the standard string for a chess board state.

4. **Q:** Why store FEN on Game?
   A: Reconstruct the exact position without replaying all moves.

5. **Q:** What is ELO rating?
   A: Ranking where players gain/lose points by outcome relative to opponent's rating.

6. **Q:** Why include ELO on Player?
   A: It drives matchmaking logic.

7. **Q:** Why store coordinates and timestamps on Move?
   A: Coordinates replay/validate the game; timestamps enforce time controls and timeouts.

### API

8. **Q:** Why WebSockets for chess?
   A: Persistent bidirectional connection; polling adds latency and overhead.

9. **Q:** Why cursor pagination for leaderboards?
   A: Offsets shift when players are added, causing duplicates or skips.

10. **Q:** What WebSocket message types are key?
    A: Move acknowledgment, opponent move, clock update, and game end.

### High Level Design

11. **Q:** What is the game state persistence pattern?
    A: Load from DB at start, keep in memory, write back on every move.

12. **Q:** What should matchmaking compatibility include?
    A: All requested criteria, e.g., rating range AND time control.

13. **Q:** Where must leaderboard win/loss counts come from?
    A: Player record fields updated on game end, or derived from games at query time.

### Deep Dives

14. **Q:** Why is a rating bucket alone a bad shard key? (conflict)
    A: Takeaways: hot shards, hash bucket plus region/time; My Answers: shard by (timeControl, bucket), sub-shard hot ones.

15. **Q:** How is worker ownership assigned? (conflict)
    A: Takeaways: 256–512 virtual shards via TTL leases in Redis/etcd; My Answers: consistent hashing with ZooKeeper.

16. **Q:** What happens when a lease-holding worker dies?
    A: Leases expire; other workers pick them up without moving data.

17. **Q:** When should a move be acknowledged?
    A: Only after committing to a durable write-ahead log.

18. **Q:** How is a game recovered?
    A: Load latest snapshot, find WAL offset, replay later entries deterministically.

19. **Q:** Why must the state machine be deterministic?
    A: Same inputs produce the same state on any server.

20. **Q:** What is the tickless clock model?
    A: Store remaining time and last start; compute remaining − (now − last_start).

21. **Q:** How is latency fairness handled?
    A: Track RTT via rolling median or EWMA; credit estimated one-way latency per move.

## My Answers

### High Level Design

22. **Q:** What does a move message contain?
    A: From square, to square, move number.

23. **Q:** What does the Game Service validate?
    A: Legality against board state and that it's the correct player's turn.

24. **Q:** What happens on an invalid move?
    A: Server rejects and sends an error to the client.

25. **Q:** How does basic matchmaking work?
    A: MatchRequest PENDING in DB; query pending within ±200 rating; pair and mark MATCHED.

26. **Q:** How is the basic leaderboard served?
    A: Players sorted by rating with index and cursor pagination.

27. **Q:** Why no special leaderboard caching initially?
    A: Ratings only change when games end.

### Deep Dives

28. **Q:** How does scaled matchmaking store requests?
    A: Redis unmatched pool keyed timeControl + ratingBucket, plus a work queue.

29. **Q:** What happens if no match within timeout?
    A: Widen search to adjacent buckets and re-enqueue.

30. **Q:** How is double matching prevented?
    A: Lua script atomically claims both requests, removes them, creates game.

31. **Q:** What does the matchmaking API return?
    A: requestId and status QUEUED; matchFound via WebSocket later.

32. **Q:** Why shard by (timeControl, ratingBucket)?
    A: Defines compatibility; different time controls can never match.

33. **Q:** What bucket size is used?
    A: Coarse 100-point bands.

34. **Q:** Where is rating distribution hot?
    A: The fat middle around 1200–1600.

35. **Q:** How are hot buckets sub-sharded?
    A: Hash of playerId mod N, N from observed queue depth.

36. **Q:** Why no distributed locks between matching workers?
    A: One primary worker per shard; Lua claim serializes attempts.

37. **Q:** How are both players routed to the same game server?
    A: Session router reads ZooKeeper hash ring by gameId.

38. **Q:** How do game servers register?
    A: Ephemeral ZooKeeper nodes with heartbeat; routers watch membership.

39. **Q:** Why periodic snapshots?
    A: Recovery avoids replaying full move history.

40. **Q:** What is the move-ack ordering invariant?
    A: Validate, commit move with clock state to Postgres, then push to clients.

41. **Q:** Why is a crash before snapshot safe?
    A: Snapshot is an optimization; Moves table is source of truth.

42. **Q:** How is recovery replay bounded?
    A: Replay moves with move_number > snapshot's last_move_number.

43. **Q:** What prevents competing histories?
    A: Unique (gameId, moveNumber) constraint.

44. **Q:** How does a client learn its pending move's fate?
    A: Sends last move number and clientMoveId on reconnect.

45. **Q:** Trade-off of commit-before-ack?
    A: Move latency depends on Postgres commit; mitigate with group commit.

46. **Q:** Why use a monotonic server clock?
    A: Wall clock adjustments won't corrupt game time.

47. **Q:** How much latency credit per move? (conflict)
    A: Earlier: median_rtt / 2; later: median_rtt / 2 × fairness factor (say 0.8).

48. **Q:** How are RTT samples gathered?
    A: Timestamps piggybacked on existing WebSocket heartbeats.

49. **Q:** Why median over mean?
    A: Robust to spikes from single delayed packets.

50. **Q:** What hard caps limit credit?
    A: Max 200ms per move and ≤20% of elapsed think time.

51. **Q:** How are reconnects handled?
    A: Reset to conservative regional default; require 10 samples warm-up.

52. **Q:** Why can't asymmetric paths be measured?
    A: One-way latency requires synchronized clocks.

53. **Q:** How are anomalies handled?
    A: Flag games for review rather than real-time blocking.
