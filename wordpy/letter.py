"""
wordpy.letter
=============
The Letter class — one character from a guess, tagged with its feedback state.

Feedback states (matching the assignment specification exactly):
  - in_correct_place = True  → correct letter AND correct position  (blue block)
  - in_word = True           → letter exists in word, wrong position (yellow block)
  - both False               → letter is not in the target word at all (grey block)
"""


class Letter:
    """
    Represents a single character from a player's guess with its Wordle feedback.

    Attributes
    ----------
    letter : str
        The uppercase single character, e.g. 'A'.
    in_correct_place : bool
        True when this letter is at the exact correct position in the target word.
        Corresponds to a BLUE block in the rendered board image.
    in_word : bool
        True when this letter appears somewhere in the target word, but this
        particular position is wrong. Corresponds to a YELLOW block.
        Note: if in_correct_place is True, in_word is also True.

    Methods
    -------
    is_in_correct_place() -> bool
        Getter for in_correct_place. Used by GameEngine and Bot.
    is_in_word() -> bool
        Getter for in_word. Used by GameEngine and Bot.
    feedback_str() -> str
        Returns the letter if correct, '*' if in word, '?' if absent.
        Used by GameEngine to print a compact result string per guess.
    """

    def __init__(self, letter: str) -> None:
        self.letter: str = letter.upper()
        self.in_correct_place: bool = False
        self.in_word: bool = False

    def is_in_correct_place(self) -> bool:
        """Return True if this letter is in the correct position (blue block)."""
        return self.in_correct_place

    def is_in_word(self) -> bool:
        """Return True if this letter appears in the word but in the wrong position (yellow block)."""
        return self.in_word

    def feedback_str(self) -> str:
        """
        Return a single character representing this letter's feedback.

        Returns the letter itself if correct position, '*' if in word at wrong
        position, or '?' if absent entirely. Matches the original assignment's
        format_results() display convention.

        Examples
        --------
        Guess 'DRIVE' vs target 'DOGGY':
            D → 'D'  (correct position)
            R → '?'  (absent)
            I → '?'  (absent)
            V → '?'  (absent)
            E → '?'  (absent)

        Guess 'DADDY' vs target 'DOGGY':
            D → 'D'  (correct)
            A → '?'  (absent)
            D → '*'  (in word, wrong place)
            D → '*'  (in word, wrong place)
            Y → 'Y'  (correct)
        """
        if self.in_correct_place:
            return self.letter
        elif self.in_word:
            return "*"
        return "?"

    def __repr__(self) -> str:
        return (
            f"Letter('{self.letter}', "
            f"correct_place={self.in_correct_place}, in_word={self.in_word})"
        )

    def __str__(self) -> str:
        return self.feedback_str()
