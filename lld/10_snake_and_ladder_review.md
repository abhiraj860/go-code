# 10 · Snake and Ladder - Review

## Requirements

1. Board?  
   Numbered, fixed size, start and final cell.

2. Players?  
   Two or more, taking turns.

3. Overshoot?  
   Can't move past final cell.

4. Winner?  
   First to reach final cell.

5. Dice?  
   Number and type configurable.

6. Out of scope?  
   Online play, betting, UI.

> **Key takeaway:** Clarify board size, two or more players in turns, no overshoot past the final cell, first to reach it wins, and configurable dice.

## Classes

7. Core classes?  
   Player, TurnResult, Board, Dice, DiceSet, Game.

8. What does Board know?  
   Only snakes and ladders.

9. What do dice do?  
   Only roll.

10. What does Game own?  
   Turns and positions.

11. Are snakes and ladders classes?  
   No; plain maps.

12. Where do positions live?  
   In Game, not Player.

13. Key fields?  
   Board(size, jumps: dict start->end); Player(id, name); Game(board, dice, players, positions, turn, winner).

14. Relationships?  
   Game has one Board, one Dice, many Players.

15. Interfaces vs concrete?  
   Dice interface: RandomDice, SequenceDice, MultiDice.

> **Key takeaway:** Board knows only jumps (snakes and ladders are a plain start->end map, not classes), dice only roll, Game owns turns and positions; Dice is an interface.

## Public API

16. Game API?  
   play_turn() -> TurnResult | None; winner() -> player | None; position(player).

## Methods

17. SequenceDice?  
   Returns rolls in order, cycling.

18. play_turn returns?  
   Player, roll, position.

19. After a win?  
   play_turn returns None.

20. Board validation?  
   No jump on start or final cell; no cell both snake and ladder; snake head > tail; no cycle.

## Patterns and Principles

21. Which pattern?  
   Strategy for dice.

22. Why SequenceDice?  
   Deterministic tests.

23. SOLID shown?  
   OCP: new dice type; SRP: Board knows jumps, Game knows turns.

> **Key takeaway:** play_turn returns player, roll and position (None after a win); validate the board (no jumps on start/end, no cycles, heads above tails); SequenceDice makes Strategy-based dice testable.

## State and Flow

24. Turn steps?  
   Roll, try move, follow snake/ladder, check win.

25. Overshoot result?  
   Stay put.

26. Jumps per turn?  
   One snake or ladder jump.

27. Win condition?  
   Exactly reaching size.

## Concurrency

28. Concurrency?  
   Single game loop; none needed. Online: one lock per game.

## Extensibility

29. Extension: two dice-how?  
   MultiDice sums each die's roll.

30. Does Game change?  
   No; only calls dice.roll().

31. Extra turn on a 6?  
   Don't advance index; better a TurnRule object.

> **Key takeaway:** Turn = roll, move unless overshoot, apply one jump, check exact win; multiple dice are a new Dice that Game doesn't notice; extra-turn rules belong in a TurnRule object.

## Trade-offs and Failures

32. Keep playing for 2nd, 3rd place?  
   Remove winner from turn order; stop when one left.

33. Why map, not Snake/Ladder classes?  
   Same behaviour (jump); a class adds nothing.

## Testing

34. How to test?  
   SequenceDice for overshoot, snake, ladder, exact win.

> **Key takeaway:** Support ranking by removing winners from the turn order, prefer maps over classes when behaviour is identical, and test overshoot, snake, ladder and exact win with SequenceDice.

**Takeaway:** Game owns positions, maps for jumps, dice as swappable strategy.
