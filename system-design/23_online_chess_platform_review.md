# Online Chess Platform - Review

<!-- design-diagrams:start -->
<details>
<summary><b>Solution - Online Chess</b></summary>

![Online Chess solution](../z_assets/designs/23_online_chess_platform/solution.jpg)

**Diagram (full resolution):**

![Online Chess solution diagram](../z_assets/designs/23_online_chess_platform/solution-diagram.jpg)

</details>
<!-- design-diagrams:end -->

## Questions

### Requirements

1. What measurable NFRs are given?  
   200ms move propagation and 500K concurrent games.

2. Consistency or availability for multiplayer game state?  
   Consistency (CP); pause the game rather than show divergent boards.

### Core Entities

3. What is FEN?  
   Forsyth-Edwards Notation, the standard string for a chess board state.

4. Why store FEN on Game?  
   Reconstruct the exact position without replaying all moves.

5. What is ELO rating?  
   Ranking where players gain/lose points by outcome relative to opponent's rating.

6. Why include ELO on Player?  
   It drives matchmaking logic.

7. Why store coordinates and timestamps on Move?  
   Coordinates replay/validate the game; timestamps enforce time controls and timeouts.

> **Key takeaway:** Use measurable NFRs (200ms move propagation, 500K concurrent games) and choose CP (pause rather than diverge); store FEN on Game, ELO on Player for matchmaking, and coordinates plus timestamps on Move.

### API

8. Why WebSockets for chess?  
   Persistent bidirectional connection; polling adds latency and overhead.

9. Why cursor pagination for leaderboards?  
   Offsets shift when players are added, causing duplicates or skips.

10. What WebSocket message types are key?  
    Move acknowledgment, opponent move, clock update, and game end.

### High Level Design

11. What is the game state persistence pattern?  
    Load from DB at start, keep in memory, write back on every move.

12. What should matchmaking compatibility include?  
    All requested criteria, e.g., rating range AND time control.

13. Where must leaderboard win/loss counts come from?  
    Player record fields updated on game end, or derived from games at query time.

> **Key takeaway:** WebSockets for bidirectional moves, cursor pagination for leaderboards, explicit message types (ack, opponent move, clock, game end), in-memory game state written back every move, matchmaking on all criteria, and win/loss counts from player records or games.

### Deep Dives

14. Why is a rating bucket alone a bad shard key? (conflict)  
    Takeaways: hot shards, hash bucket plus region/time; My Answers: shard by (timeControl, bucket), sub-shard hot ones.

15. How is worker ownership assigned? (conflict)  
    Takeaways: 256–512 virtual shards via TTL leases in Redis/etcd; My Answers: consistent hashing with ZooKeeper.

16. What happens when a lease-holding worker dies?  
    Leases expire; other workers pick them up without moving data.

17. When should a move be acknowledged?  
    Only after committing to a durable write-ahead log.

18. How is a game recovered?  
    Load latest snapshot, find WAL offset, replay later entries deterministically.

19. Why must the state machine be deterministic?  
    Same inputs produce the same state on any server.

20. What is the tickless clock model?  
    Store remaining time and last start; compute remaining − (now − last_start).

21. How is latency fairness handled?  
    Track RTT via rolling median or EWMA; credit estimated one-way latency per move.

> **Key takeaway:** Avoid hot rating-bucket shards (add hash/region/time), assign workers via expiring leases on virtual shards so failover moves no data, ack moves only after a durable WAL, recover by snapshot + deterministic replay, use a tickless clock, and credit measured latency for fairness.

## My Answers

### High Level Design

22. What does a move message contain?  
    From square, to square, move number.

23. What does the Game Service validate?  
    Legality against board state and that it's the correct player's turn.

24. What happens on an invalid move?  
    Server rejects and sends an error to the client.

25. How does basic matchmaking work?  
    MatchRequest PENDING in DB; query pending within ±200 rating; pair and mark MATCHED.

26. How is the basic leaderboard served?  
    Players sorted by rating with index and cursor pagination.

27. Why no special leaderboard caching initially?  
    Ratings only change when games end.

> **Key takeaway:** Moves carry from, to and move number; the Game Service validates legality and turn and rejects invalid moves; basic matchmaking pairs PENDING DB requests within ±200 rating; the leaderboard is an indexed rating query needing no cache since ratings change only at game end.

### Deep Dives

28. How does scaled matchmaking store requests?  
    Redis unmatched pool keyed timeControl + ratingBucket, plus a work queue.

29. What happens if no match within timeout?  
    Widen search to adjacent buckets and re-enqueue.

30. How is double matching prevented?  
    Lua script atomically claims both requests, removes them, creates game.

31. What does the matchmaking API return?  
    requestId and status QUEUED; matchFound via WebSocket later.

32. Why shard by (timeControl, ratingBucket)?  
    Defines compatibility; different time controls can never match.

33. What bucket size is used?  
    Coarse 100-point bands.

34. Where is rating distribution hot?  
    The fat middle around 1200–1600.

35. How are hot buckets sub-sharded?  
    Hash of playerId mod N, N from observed queue depth.

36. Why no distributed locks between matching workers?  
    One primary worker per shard; Lua claim serializes attempts.

> **Key takeaway:** Scaled matchmaking keeps a Redis pool keyed by time control + rating bucket (100-point bands), widens on timeout, claims both players atomically with Lua, returns QUEUED then notifies via WebSocket, and sub-shards the hot middle by playerId hash with one worker per shard.

37. How are both players routed to the same game server?  
    Session router reads ZooKeeper hash ring by gameId.

38. How do game servers register?  
    Ephemeral ZooKeeper nodes with heartbeat; routers watch membership.

39. Why periodic snapshots?  
    Recovery avoids replaying full move history.

40. What is the move-ack ordering invariant?  
    Validate, commit move with clock state to Postgres, then push to clients.

41. Why is a crash before snapshot safe?  
    Snapshot is an optimization; Moves table is source of truth.

42. How is recovery replay bounded?  
    Replay moves with move_number > snapshot's last_move_number.

43. What prevents competing histories?  
    Unique (gameId, moveNumber) constraint.

44. How does a client learn its pending move's fate?  
    Sends last move number and clientMoveId on reconnect.

45. Trade-off of commit-before-ack?  
    Move latency depends on Postgres commit; mitigate with group commit.

> **Key takeaway:** Route both players to one server via a ZooKeeper hash ring with ephemeral registrations; validate, commit the move with clock state, then push; snapshots are optimizations over the Moves table, unique (gameId, moveNumber) blocks competing histories, clients reconcile via clientMoveId, and group commit offsets ack latency.

46. Why use a monotonic server clock?  
    Wall clock adjustments won't corrupt game time.

47. How much latency credit per move? (conflict)  
    Earlier: median_rtt / 2; later: median_rtt / 2 × fairness factor (say 0.8).

48. How are RTT samples gathered?  
    Timestamps piggybacked on existing WebSocket heartbeats.

49. Why median over mean?  
    Robust to spikes from single delayed packets.

50. What hard caps limit credit?  
    Max 200ms per move and ≤20% of elapsed think time.

51. How are reconnects handled?  
    Reset to conservative regional default; require 10 samples warm-up.

52. Why can't asymmetric paths be measured?  
    One-way latency requires synchronized clocks.

53. How are anomalies handled?  
    Flag games for review rather than real-time blocking.

> **Key takeaway:** Use a monotonic server clock and credit about half the median RTT (sampled from heartbeats, capped at 200ms and 20% of think time), reset to conservative defaults on reconnect, accept that asymmetric paths can't be measured, and flag anomalies for review.
