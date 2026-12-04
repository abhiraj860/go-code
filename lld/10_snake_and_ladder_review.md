# 10 · Snake and Ladder — Review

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

## Classes

6. Core classes?  
   Player, TurnResult, Board, Dice, DiceSet, Game.

7. What does Board know?  
   Only snakes and ladders.

8. What do dice do?  
   Only roll.

9. What does Game own?  
   Turns and positions.

10. Are snakes and ladders classes?  
   No; plain maps.

11. Where do positions live?  
   In Game, not Player.

## Methods

12. SequenceDice?  
   Returns rolls in order, cycling.

13. play_turn returns?  
   Player, roll, position.

14. After a win?  
   play_turn returns None.

## Patterns and Principles

15. Which pattern?  
   Strategy for dice.

16. Why SequenceDice?  
   Deterministic tests.

## State and Flow

17. Turn steps?  
   Roll, try move, follow snake/ladder, check win.

18. Overshoot result?  
   Stay put.

19. Jumps per turn?  
   One snake or ladder jump.

20. Win condition?  
   Exactly reaching size.

## Extensibility

21. Extension: two dice—how?  
   MultiDice sums each die's roll.

22. Does Game change?  
   No; only calls dice.roll().

23. Extra turn on a 6?  
   Don't advance index; better a TurnRule object.

**Takeaway:** Game owns positions, maps for jumps, dice as swappable strategy.
