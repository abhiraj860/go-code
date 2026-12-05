# 11 · Tic-Tac-Toe - Review

## Requirements

1. Board?  
   Square, 3x3 default.

2. Players?  
   Two symbols, alternate turns.

3. Invalid moves?  
   Rejected.

4. Win?  
   Full row, column, or diagonal.

5. Draw?  
   Board full, no winner.

6. Status?  
   In progress, won, drawn.

## Classes

7. Core classes?  
   GameStatus, Player, Board, Game.

8. What does Board know?  
   Cells and move legality.

9. What does Game know?  
   Turn and result.

## Methods

10. place refuses when?  
   Out of range or cell taken.

11. is_full, winner?  
   Computed.

12. cells()?  
   Tuple of tuples, read-only copy.

13. Who starts?  
   X.

14. play outcomes?  
   INVALID, X_WINS, O_WINS, DRAW, OK, GAME_OVER.

## Patterns and Principles

15. Which pattern?  
   None; keep it simple.

## State and Flow

16. Invalid move?  
   Turn doesn't change.

17. Move after end?  
   GAME_OVER.

18. Win check scope?  
   Only lines through the last move.

## Extensibility

19. Extension: n×n-how?  
   Game(n) passes n to Board.

20. Win check for n?  
   Loop rows, columns, both diagonals; no hard-coded 3.

## Trade-offs and Failures

21. Big N×N win check?  
   Row/column/diagonal counters give O(1) check.

**Takeaway:** Board refuses bad moves, computed results, check only last move's lines.
