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

## Classes

9. Core classes?  
   Move, Piece, SlidingPiece, Knight, King, Pawn, Board, HistoryEntry, Game.

10. Sliding pieces?  
   Rook, Bishop, Queen share SlidingPiece.

11. How are pieces kept immutable?  
   Moving creates new piece with has_moved.

## Methods

12. candidate_moves?  
   Squares piece can move to, sorted.

13. Sliders stop where?  
   First piece; may capture enemy there.

14. attacked_squares includes own pieces?  
   Yes; they're defended.

15. in_check?  
   King on a square the enemy attacks.

16. move?  
   Returns new board; old untouched.

17. legal_moves?  
   Candidates not leaving own king in check.

## Patterns and Principles

18. Which pattern?  
   Polymorphism via inheritance; Strategy built into classes.

19. Where do moves live?  
   Each piece knows its own moves.

## State and Flow

20. When is a move legal?  
   King not attacked after move on a copy.

21. What does that one test cover?  
   Pins, discovered checks, moving into check.

22. attacked vs candidate squares?  
   Kept separate.

## Extensibility

23. Extension: new piece-how?  
   register_piece adds steps or directions to tables.

24. What changes in move code?  
   Nothing; no kind checks anywhere.

## Trade-offs and Failures

25. Copying is slow?  
   Make/unmake or bitboards behind same Board API.

**Takeaway:** Pieces know moves, immutable boards, legality by checking king on a copy.
