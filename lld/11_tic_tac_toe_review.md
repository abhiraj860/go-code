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

7. Out of scope?  
   Online play, timers, UI.

> **Key takeaway:** Clarify board size, alternating symbols, invalid move rejection, win by row/column/diagonal, draw on a full board, and status tracking.

## Classes

8. Core classes?  
   GameStatus, Player, Board, Game.

9. What does Board know?  
   Cells and move legality.

10. What does Game know?  
   Turn and result.

11. Enums?  
   Symbol (X, O, EMPTY); GameStatus (IN_PROGRESS, X_WINS, O_WINS, DRAW).

12. Key fields?  
   Board(n, cells); Player(name, symbol); Game(board, players, turn, status).

13. Relationships?  
   Game has one Board and two Players.

> **Key takeaway:** Board knows cells and move legality, Game knows turn and result; Symbol and GameStatus enums keep state explicit.

## Public API

14. Game API?  
   play(row, col) -> outcome; status(); board() -> read-only cells.

## Methods

15. place refuses when?  
   Out of range or cell taken.

16. is_full, winner?  
   Computed.

17. cells()?  
   Tuple of tuples, read-only copy.

18. Who starts?  
   X.

19. play outcomes?  
   INVALID, X_WINS, O_WINS, DRAW, OK, GAME_OVER.

> **Key takeaway:** place refuses out-of-range or taken cells, is_full and winner are computed, cells() returns a read-only copy, X starts, and play returns an explicit outcome.

## Patterns and Principles

20. Which pattern?  
   None; keep it simple.

21. SOLID shown?  
   SRP: Board checks cells, Game checks turns and result.

## State and Flow

22. Invalid move?  
   Turn doesn't change.

23. Move after end?  
   GAME_OVER.

24. Win check scope?  
   Only lines through the last move.

## Concurrency

25. Concurrency?  
   Single game loop; online version locks per game.

> **Key takeaway:** No pattern needed (keep it simple, SRP is enough); invalid moves don't change turn, moves after the end return GAME_OVER, and only check lines through the last move.

## Extensibility

26. Extension: n×n-how?  
   Game(n) passes n to Board.

27. Win check for n?  
   Loop rows, columns, both diagonals; no hard-coded 3.

28. Undo?  
   Stack of moves; pop clears cell, flips turn, resets status.

29. Computer player?  
   Player strategy interface: Human, Random, Minimax.

## Trade-offs and Failures

30. Big N×N win check?  
   Row/column/diagonal counters give O(1) check.

## Testing

31. What to test?  
   Win by row, column, both diagonals; draw; move on taken cell; move after end.

> **Key takeaway:** Generalise to n×n without hard-coded 3, use a move stack for undo, a Player strategy for AI, row/column/diagonal counters for O(1) win checks, and test every win line plus draw and illegal moves.

**Takeaway:** Board refuses bad moves, computed results, check only last move's lines.
