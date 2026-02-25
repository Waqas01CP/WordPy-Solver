"""
wordpy.bot
==========
Bot: the automated WordPy player.

Combines the work from all three assignments into one complete class:
  - Assignment 1: word list loading, constraint-based filtering, smart guessing
  - Assignment 2: PIL image reading via pixel color sampling (_process_image)
  - Assignment 3: information-gain heuristic (maximise unique letters per guess)

How the image-reading pipeline works
--------------------------------------
The GameEngine renders each guess result as a PIL Image. Every letter occupies
a colored rectangular block of exactly (block_width × block_height) pixels:

    #00274C (dark blue) → letter is in the CORRECT position
    #FFCB05 (yellow)    → letter is IN the word, wrong position
    #D3D3D3 (grey)      → letter is ABSENT from the word

Block positions follow a fixed formula using DisplaySpecification:
    block_left_edge[i] = i * (block_width + space_between_letters)
    block_right_edge[i] = block_left_edge[i] + block_width - 1

We sample from the TOP-LEFT corner of each block (x=block_left_edge + 2, y=2).
This corner is always pure background color — letter text only occupies the
center-bottom region of the block, so the corner is never obscured by glyphs
regardless of font, size, or antialiasing.

_tuple_to_str() converts the sampled RGB tuple to a hex string matching the
DisplaySpecification color codes, then _process_image() classifies each letter.

Constraint tracking
-------------------
After each image is decoded, the Bot updates three constraint sets:

    known_letters[i]  : confirmed letter at position i (from blue blocks)
    in_word_letters   : letters present somewhere in the word (from yellow blocks)
    excluded_letters  : letters confirmed absent (from grey blocks)

make_guess() filters the remaining word list against all constraints, then
applies the information-gain heuristic: among valid candidates, it picks the
word with the most unique letters — maximising new information per guess.
"""

import random
from PIL import Image

from .letter import Letter
from .display_spec import DisplaySpecification


class Bot:
    """
    Autonomous WordPy solver bot.

    Parameters
    ----------
    word_list_file : str
        Path to the words.txt file. All guesses come from this list.
    display_spec : DisplaySpecification
        Must match the GameEngine's specification so pixel coordinates align.

    Attributes
    ----------
    word_list : list[str]
        Full word list loaded at init. Never mutated after loading.
    remaining_words : list[str]
        Current candidate pool — shrinks as constraints accumulate.
    known_letters : list[str | None]
        5-element list. known_letters[i] is the confirmed letter at position i,
        or None if position i is not yet known.
    in_word_letters : set[str]
        Letters that appear somewhere in the target word but whose position
        is not yet confirmed.
    excluded_letters : set[str]
        Letters confirmed absent from the target word.
    previous_guesses : list[str]
        All guesses made so far. Used to prevent repeats.
    display_spec : DisplaySpecification
        Pixel geometry and color codes — must match the GameEngine.
    """

    def __init__(
        self,
        word_list_file: str = "assets/words.txt",
        display_spec: DisplaySpecification = None,
    ) -> None:
        if display_spec is None:
            display_spec = DisplaySpecification()
        self.display_spec: DisplaySpecification = display_spec

        # Load and deduplicate the word list
        self.word_list: list[str] = self._load_word_list(word_list_file)

        # Constraint state
        self.known_letters: list[str | None] = [None, None, None, None, None]
        self.in_word_letters: set[str] = set()       # yellow blocks
        self.excluded_letters: set[str] = set()      # grey blocks

        # Candidate pool — progressively filtered after each guess
        self.remaining_words: list[str] = self.word_list.copy()

        # History
        self.previous_guesses: list[str] = []

    # ── Word list loading ────────────────────────────────────────────────────

    @staticmethod
    def _load_word_list(path: str) -> list[str]:
        """
        Load, clean and deduplicate the word list.

        Words are uppercased, whitespace-stripped, and filtered to exactly
        5 alphabetic characters — matching the original assignment's word
        loading convention.

        Parameters
        ----------
        path : str
            Path to a plain text file with one word per line.

        Returns
        -------
        list[str]
            Deduplicated list of valid 5-letter uppercase words.
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                words = list(
                    dict.fromkeys(
                        w.strip().upper()
                        for w in f
                        if w.strip() and len(w.strip()) == 5 and w.strip().isalpha()
                    )
                )
            return words
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Word list not found: '{path}'. "
                f"Make sure assets/words.txt exists or pass a custom path."
            )

    # ── Core guessing logic ──────────────────────────────────────────────────

    def make_guess(self) -> str:
        """
        Select and return the next guess word.

        Strategy
        --------
        1. Filter self.remaining_words against all accumulated constraints
           (known positions, in-word letters, excluded letters).
        2. From the filtered candidates, pick the word with the highest
           number of unique letters — a greedy information-gain heuristic
           that maximises new letters tested per guess.
        3. On the very first guess (no constraints yet), apply the heuristic
           directly to the full word list — "CRANE", "STARE", "AUDIO" etc.
           tend to score high and are typical strong openers.

        Returns
        -------
        str
            A valid 5-letter word from the word list that satisfies all
            current constraints.

        Raises
        ------
        ValueError
            If no valid candidates remain (indicates a logic error or
            an impossible constraint combination).
        """
        if self.previous_guesses:
            # Filter remaining candidates against all constraints
            self.remaining_words = [
                word for word in self.remaining_words
                if self._is_valid_candidate(word)
            ]

        if not self.remaining_words:
            raise ValueError(
                "No remaining valid words — constraint sets may be inconsistent. "
                f"Known: {self.known_letters}, In-word: {self.in_word_letters}, "
                f"Excluded: {self.excluded_letters}"
            )

        # Information-gain heuristic: prefer words with more unique letters.
        # Among words tied for most unique letters, pick randomly for variety.
        max_unique = max(len(set(w)) for w in self.remaining_words)
        top_candidates = [w for w in self.remaining_words if len(set(w)) == max_unique]
        guess = random.choice(top_candidates)

        self.previous_guesses.append(guess)
        return guess

    def _is_valid_candidate(self, word: str) -> bool:
        """
        Return True if this word satisfies all accumulated constraints.

        Checks three constraint sets:
          1. known_letters[i]: if position i is confirmed, word[i] must match.
          2. excluded_letters: word must not contain any excluded letter.
          3. in_word_letters: word must contain every known in-word letter.

        Parameters
        ----------
        word : str
            A 5-letter uppercase word to test.

        Returns
        -------
        bool
        """
        for i, letter in enumerate(word):
            # Position constraint: confirmed letters must match
            if self.known_letters[i] is not None and self.known_letters[i] != letter:
                return False
            # Exclusion constraint: absent letters must not appear
            if letter in self.excluded_letters:
                return False

        # Presence constraint: all in-word letters must appear somewhere
        for letter in self.in_word_letters:
            if letter not in word:
                return False

        return True

    # ── PIL image reading pipeline ───────────────────────────────────────────

    def record_guess_results(self, guess: str, feedback_image: Image.Image) -> None:
        """
        Parse the PIL Image from the GameEngine and update constraint sets.

        This method wires _process_image() into the constraint state. It
        decodes the image into a list of Letter objects (via pixel sampling),
        then updates known_letters, in_word_letters, and excluded_letters
        based on each letter's feedback state.

        Parameters
        ----------
        guess : str
            The 5-letter word that was guessed (uppercase).
        feedback_image : PIL.Image.Image
            The PIL Image returned by GameEngine._format_results(). Contains
            one colored block per letter, with colors encoding feedback.
        """
        letters = self._process_image(guess, feedback_image)

        for i, letter in enumerate(letters):
            if letter.is_in_correct_place():
                # Blue block: confirmed correct letter and position
                self.known_letters[i] = letter.letter
            elif letter.is_in_word():
                # Yellow block: letter is in the word but wrong position
                self.in_word_letters.add(letter.letter)
            else:
                # Grey block: letter is absent from the word
                self.excluded_letters.add(letter.letter)

        print(f"Updated known letters: {self.known_letters}")
        print(f"Updated excluded letters: {self.excluded_letters}")

    def _process_image(self, guess: str, guess_image: Image.Image) -> list[Letter]:
        """
        Decode a PIL feedback image into a list of Letter objects.

        For each letter in the guess, this method:
          1. Calculates the pixel coordinates of the letter's block using
             the DisplaySpecification geometry.
          2. Samples a pixel from the TOP-LEFT corner of that block (x+2, y=2).
             The corner is guaranteed to be pure background color — letter
             glyphs only occupy the block center, never the corners, regardless
             of font or size. This avoids antialiasing contamination.
          3. Converts the sampled RGB tuple to a hex color string.
          4. Compares it against correct_location_color and incorrect_location_color
             to set in_correct_place and in_word on the Letter object.

        Block geometry (from DisplaySpecification):
            block_left_edge[i] = i * (block_width + space_between_letters)
            sample_x           = block_left_edge[i] + 2
            sample_y           = 2

        Parameters
        ----------
        guess : str
            The 5-letter guess word (uppercase).
        guess_image : PIL.Image.Image
            The feedback image from GameEngine._format_results().

        Returns
        -------
        list[Letter]
            5 Letter objects with in_correct_place and in_word set correctly.
        """
        letters: list[Letter] = []
        ds = self.display_spec
        bw = ds.block_width
        gap = ds.space_between_letters

        for i, char in enumerate(guess):
            # Left edge of this letter's block
            block_x = i * (bw + gap)
            # Sample 2 pixels in from the top-left corner — always pure background
            sample_x = block_x + 2
            sample_y = 2

            pixel = guess_image.getpixel((sample_x, sample_y))
            hex_color = self._tuple_to_str(pixel)

            letter_obj = Letter(char)
            letter_obj.in_correct_place = (hex_color == ds.correct_location_color)
            letter_obj.in_word = (hex_color == ds.incorrect_location_color)
            letters.append(letter_obj)

        return letters

    def _tuple_to_str(self, pixels: tuple) -> str:
        """
        Convert an RGB (or RGBA) pixel tuple to an uppercase hex color string.

        Only the first three values (R, G, B) are used — the alpha channel
        is ignored if present. This matches the original assignment specification.

        Parameters
        ----------
        pixels : tuple
            RGB or RGBA integer tuple, e.g. (0, 39, 76) or (0, 39, 76, 255).

        Returns
        -------
        str
            Uppercase hex string starting with '#', e.g. '#00274C'.

        Examples
        --------
        >>> bot._tuple_to_str((0, 39, 76))
        '#00274C'
        >>> bot._tuple_to_str((255, 203, 5, 255))
        '#FFCB05'
        >>> bot._tuple_to_str((186, 12, 47, 255))
        '#BA0C2F'
        """
        return f"#{pixels[0]:02X}{pixels[1]:02X}{pixels[2]:02X}"
