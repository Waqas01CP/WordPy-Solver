"""
wordpy.game_engine
==================
GameEngine: drives a WordPy game session.

Faithful to the original assignment specification with these additions:
  - Word validation: guesses must be in the word list (like real Wordle)
  - Multi-font PIL rendering via DisplaySpecification
  - Saves each guess image to disk (optional) for demo output
  - Detailed printout matching the assignment output format

The engine renders each guess result as a PIL Image and passes it to the
Bot's record_guess_results() method. The Bot must read that image to
determine which letters were correct, in-word, or absent.
"""

import os
import random
from PIL import Image, ImageFont, ImageDraw

from .letter import Letter
from .display_spec import DisplaySpecification


class GameEngine:
    """
    Manages a WordPy game: word selection, guess validation, image rendering.

    Parameters
    ----------
    display_spec : DisplaySpecification, optional
        Controls block sizes, colors, and font. Uses Michigan defaults if None.
    word_list_file : str
        Path to the words.txt file (one 5-letter word per line).
        All guesses are validated against this list — unknown words are rejected.
    save_images : bool
        If True, saves each guess feedback image as a PNG in demo_output/.
        Useful for generating demo screenshots for your README.

    Usage
    -----
        ge = GameEngine()
        bot = Bot(word_list_file="assets/words.txt", display_spec=ge.display_spec)
        ge.play(bot, target_word="FIELD")

    Attributes
    ----------
    display_spec : DisplaySpecification
        The display settings in use for this game session.
    err_input : bool
        Set to True if an invalid target_word was provided to play().
    err_guess : bool
        Set to True if the bot made an invalid guess during play().
    prev_guesses : list[str]
        Accumulates all guesses made this session (prevents repeats).
    """

    def __init__(
        self,
        display_spec: DisplaySpecification = None,
        word_list_file: str = "assets/words.txt",
        save_images: bool = False,
    ) -> None:
        if display_spec is None:
            display_spec = DisplaySpecification()
        self.display_spec: DisplaySpecification = display_spec
        self.word_list_file: str = word_list_file
        self.save_images: bool = save_images

        self.err_input: bool = False
        self.err_guess: bool = False
        self.prev_guesses: list[str] = []

        # Pre-load the font once so every _render_letter() call reuses it
        self._font: ImageFont.FreeTypeFont = display_spec.get_font()

    # ── Public API ──────────────────────────────────────────────────────────

    def play(
        self,
        bot,
        word_list_file: str = None,
        target_word: str = None,
    ) -> bool:
        """
        Run a complete WordPy game using the given Bot.

        Parameters
        ----------
        bot : Bot
            A Bot instance implementing make_guess() and record_guess_results().
        word_list_file : str, optional
            Override the word list path. Falls back to the one set at __init__.
        target_word : str, optional
            Force a specific target word (for testing). Random if None.

        Returns
        -------
        bool
            True if the bot solved the word within 6 guesses, False otherwise.
        """
        word_list_file = word_list_file or self.word_list_file
        word_list = self._load_word_list(word_list_file)

        if not word_list:
            print(f"[GameEngine] ERROR: Could not load word list from '{word_list_file}'")
            self.err_input = True
            return False

        # Select or validate the target word
        if target_word is None:
            target_word = random.choice(word_list)
        else:
            target_word = target_word.strip().upper()
            if target_word not in word_list:
                print(
                    f"[GameEngine] ERROR: Target word '{target_word}' is not in the word list."
                )
                self.err_input = True
                return False

        # Per-game state
        known_letters: list[str | None] = [None] * len(target_word)
        unused_letters: set[str] = set()

        print(
            f"Playing a game of WordyPy using the word list file of {word_list_file}.\n"
            f"The target word for this round is {target_word}\n"
        )

        if self.save_images:
            os.makedirs("demo_output", exist_ok=True)

        MAX_GUESSES = 6
        for attempt in range(1, MAX_GUESSES + 1):
            guess: str = bot.make_guess()
            print(f"Evaluating bot guess of {guess}")

            # ── Guess validation (same rules as original assignment) ────────
            if guess not in word_list:
                print(f"Guessed word '{guess}' must be from the word list")
                self.err_guess = True
                return False

            if guess in self.prev_guesses:
                print(f"Guess word cannot be the same one as previously used!")
                self.err_guess = True
                return False

            for j, letter in enumerate(guess):
                if letter in unused_letters:
                    print(
                        f"The bot's guess used '{letter}' which was previously identified as not used!"
                    )
                    self.err_guess = True
                    return False
                if known_letters[j] is not None and letter != known_letters[j]:
                    print(
                        f"Previously identified '{known_letters[j]}' in the correct position "
                        f"is not used at position {j}!"
                    )
                    self.err_guess = True
                    return False

            self.prev_guesses.append(guess)

            # ── Evaluate guess ───────────────────────────────────────────────
            correct, results = self._set_feedback(
                guess, target_word, known_letters, unused_letters
            )

            # ── Format result string (matching original assignment format) ───
            result_str = "".join(r.feedback_str() for r in results)
            print(f"Was this guess correct? {correct}")
            print(f"Sending guess results to bot: {result_str}\n")

            # ── Render PIL image and send to bot ─────────────────────────────
            img: Image.Image = self._format_results(results)

            if self.save_images:
                img_path = f"demo_output/guess_{attempt:02d}_{guess}.png"
                img.save(img_path)

            bot.record_guess_results(guess, img)

            if correct:
                print(f"Great job, you found the target word in {attempt} guesses!")
                return True

        print(
            f"Thanks for playing! You didn't find the target word "
            f"'{target_word}' in the number of guesses allowed."
        )
        return False

    # ── Word list ────────────────────────────────────────────────────────────

    @staticmethod
    def _load_word_list(path: str) -> list[str]:
        """
        Load and clean a word list file.

        Words are uppercased, stripped of whitespace, deduplicated, and
        filtered to exactly 5 alphabetic characters.

        Parameters
        ----------
        path : str
            Path to a text file with one word per line.

        Returns
        -------
        list[str]
            Sorted, deduplicated list of valid 5-letter uppercase words.
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                words = list(
                    dict.fromkeys(  # deduplicate while preserving order
                        w.strip().upper()
                        for w in f
                        if w.strip() and len(w.strip()) == 5 and w.strip().isalpha()
                    )
                )
            return words
        except FileNotFoundError:
            return []

    # ── Feedback evaluation ──────────────────────────────────────────────────

    def _set_feedback(
        self,
        guess: str,
        target_word: str,
        known_letters: list,
        unused_letters: set,
    ) -> tuple[bool, list[Letter]]:
        """
        Evaluate a guess against the target word and produce a list of Letters.

        Follows the original assignment GameEngine._set_feedback() logic exactly:
          - A letter is in_correct_place if guess[j] == target_word[j]
          - A letter is in_word if the character appears anywhere in target_word
          - Otherwise the character is added to unused_letters (globally tracked)

        Parameters
        ----------
        guess : str
            The 5-letter guess word (uppercase).
        target_word : str
            The hidden target word (uppercase).
        known_letters : list
            Mutable list of confirmed letters by position (updated in place).
        unused_letters : set
            Mutable set of letters confirmed absent (updated in place).

        Returns
        -------
        tuple[bool, list[Letter]]
            (True if guess == target_word, list of Letter objects with feedback set)
        """
        correct: bool = True
        letters: list[Letter] = []

        for j in range(len(guess)):
            letter = Letter(guess[j])

            if guess[j] == target_word[j]:
                letter.in_correct_place = True
                known_letters[j] = guess[j]
            else:
                correct = False

            if guess[j] in target_word:
                letter.in_word = True
            else:
                unused_letters.add(guess[j])

            letters.append(letter)

        return correct, letters

    # ── PIL rendering ────────────────────────────────────────────────────────

    def _render_letter(self, letter: Letter) -> Image.Image:
        """
        Render a single Letter as a colored PIL Image block.

        Block color encodes the letter's feedback state:
          - correct_location_color  → in_correct_place == True
          - incorrect_location_color → in_word == True (but not correct place)
          - incorrect_color           → absent from word

        The letter character is drawn in the CENTER of the block using the
        font and text_color from display_spec. Text is drawn at the geometric
        center via PIL's anchor="mm" parameter (middle-middle).

        Parameters
        ----------
        letter : Letter
            Letter object with its feedback state set.

        Returns
        -------
        Image.Image
            A PIL RGB image of size (block_width, block_height).
        """
        ds = self.display_spec

        # Determine background color from feedback state
        color: str = ds.incorrect_color
        if letter.is_in_correct_place():
            color = ds.correct_location_color
        elif letter.is_in_word():
            color = ds.incorrect_location_color

        # Create the block background
        block = Image.new(
            "RGB",
            (ds.block_width, ds.block_height),
            color=color,
        )
        draw = ImageDraw.Draw(block)

        # Center of the block — text anchor "mm" draws the character centered here
        X: int = ds.block_width // 2
        Y: int = ds.block_height // 2

        draw.text(
            (X, Y),
            letter.letter,
            fill=ds.text_color,
            anchor="mm",
            font=self._font,
        )

        return block

    def _format_results(self, letters: list[Letter]) -> Image.Image:
        """
        Compose a row of rendered letter blocks into a single PIL Image.

        The total image width accounts for all blocks and the spacing between them:
            WORD_WIDTH = (n_letters * block_width) + (n_letters - 1) * spacing

        Parameters
        ----------
        letters : list[Letter]
            The 5 Letter objects from one guess, with feedback set.

        Returns
        -------
        Image.Image
            A PIL RGB image containing all letter blocks side by side.
            This is what gets passed to Bot.record_guess_results().
        """
        ds = self.display_spec

        WORD_WIDTH: int = (
            len(letters) * ds.block_width
            + (len(letters) - 1) * ds.space_between_letters
        )
        WORD_HEIGHT: int = ds.block_height

        # Start with a blank strip in the word_color background
        word_img = Image.new("RGB", (WORD_WIDTH, WORD_HEIGHT), color=ds.word_color)

        curr_x: int = 0
        for letter in letters:
            rendered: Image.Image = self._render_letter(letter)
            word_img.paste(rendered, (curr_x, 0))
            curr_x += ds.block_width + ds.space_between_letters

        return word_img
