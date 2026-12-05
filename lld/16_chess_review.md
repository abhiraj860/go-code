# 16 · Chess - Review

## Requirements

1. Board?  
   8x8, 32 pieces, standard start.

2. Turns?  
   Alternate, white first.

3. Movement?  
   Each piece type has own rules.

4. Illegal moves?  
   Through pieces, capturing own, leaving king in check.

5. Detection?  
   Check, checkmate, stalemate.

6. Special moves?  
   Design card: castling, en passant, promotion.

7. Endings?  
   Win, draw, resignation; move history recorded.

8. Base problem scope?  
   No pawns, no castling; K, Q, R, B, N.

9. Out of scope?  
   Online play, ratings, engine AI.

> **Key takeaway:** Clarify board and start position, alternating turns, per-piece movement, illegal moves (blocked, own capture, leaving king in check), check/mate/stalemate, special moves, and what is out of scope.

## Classes

10. Core classes?  
   Move, Piece, SlidingPiece, Knight, King, Pawn, Board, HistoryEntry, Game.

11. Sliding pieces?  
   Rook, Bishop, Queen share SlidingPiece.

12. How are pieces kept immutable?  
   Moving creates new piece with has_moved.

13. Enums?  
   Color (WHITE, BLACK), PieceType, GameStatus (ACTIVE, CHECKMATE, STALEMATE, RESIGNED, DRAW).

14. Key fields?  
   Piece(color, has_moved); Move(from, to, promotion); Board(squares); Game(board, turn, history, status).

15. Relationships?  
   Game has one Board and a list of HistoryEntry; Board has up to 32 Pieces.

16. Player and clock?  
   Player(name, color); Clock per player optional, ticks on own turn.

> **Key takeaway:** Piece subclasses with shared SlidingPiece for rook/bishop/queen, immutable pieces (moving creates a new one), Game holding board, turn, history and status.

## Public API

17. Game API?  
   move(from, to, promotion=None) -> bool; legal_moves(square); status(); undo(); resign(color).

## Methods

18. candidate_moves?  
   Squares piece can move to, sorted.

19. Sliders stop where?  
   First piece; may capture enemy there.

20. attacked_squares includes own pieces?  
   Yes; they're defended.

21. in_check?  
   King on a square the enemy attacks.

22. move?  
   Returns new board; old untouched.

23. legal_moves?  
   Candidates not leaving own king in check.

24. Checkmate vs stalemate?  
   No legal moves: in check -> checkmate, not in check -> stalemate.

25. Special moves?  
   Castling: king/rook unmoved, empty path, no attacked squares; en passant: last move double pawn step; promotion: pawn on last rank.

> **Key takeaway:** Candidate moves stop sliders at the first piece; attacked squares include defended own pieces; a move returns a new board; legal = candidate that doesn't leave own king in check; no legal moves splits checkmate vs stalemate.

## Patterns and Principles

26. Which pattern?  
   Polymorphism via inheritance; Strategy built into classes.

27. Where do moves live?  
   Each piece knows its own moves.

28. SOLID shown?  
   OCP: new piece by register; LSP: any Piece gives candidate_moves.

## State and Flow

29. When is a move legal?  
   King not attacked after move on a copy.

30. What does that one test cover?  
   Pins, discovered checks, moving into check.

31. attacked vs candidate squares?  
   Kept separate.

32. Undo?  
   History stores previous board (immutable) so undo is pop.

> **Key takeaway:** Each piece knows its moves via polymorphism (OCP, LSP); legality is one test (king not attacked on a copy) that covers pins and discovered checks; immutability makes undo a simple pop.

## Concurrency

33. Concurrency?  
   One game loop; online: lock per game.

## Extensibility

34. Extension: new piece-how?  
   register_piece adds steps or directions to tables.

35. What changes in move code?  
   Nothing; no kind checks anywhere.

## Trade-offs and Failures

36. Copying is slow?  
   Make/unmake or bitboards behind same Board API.

## Testing

37. What to test?  
   Pinned piece can't move; known checkmate and stalemate positions.

> **Key takeaway:** Lock per game online, add pieces by registering move tables with no kind checks, swap in make/unmake or bitboards behind the same API if copying is slow, and test pins plus known mate and stalemate positions.

**Takeaway:** Pieces know moves, immutable boards, legality by checking king on a copy.
