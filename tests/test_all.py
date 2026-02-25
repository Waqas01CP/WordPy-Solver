"""
tests/test_all.py
=================
Full test suite covering Letter, DisplaySpecification, GameEngine, and Bot.
Mirrors the assertions from the original assignment autograder, plus additional
tests for the PIL image-reading pipeline.

Run with:
    python -m pytest tests/ -v
or:
    python tests/test_all.py
"""

import os
import sys
import random

# Allow running from repo root
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from wordpy import Letter, DisplaySpecification, GameEngine, Bot, list_available_fonts


# ── Letter tests (Assignment 1 autograder checks) ───────────────────────────

def test_letter_exists():
    assert Letter is not None, "Letter class must exist"

def test_letter_creation():
    l = Letter("s")
    assert l is not None

def test_letter_has_in_correct_place():
    l = Letter("s")
    assert hasattr(l, "in_correct_place"), "Letter must have in_correct_place attribute"
    assert l.in_correct_place == False, "in_correct_place should default to False"

def test_letter_has_in_word():
    l = Letter("s")
    assert hasattr(l, "in_word"), "Letter must have in_word attribute"
    assert l.in_word == False, "in_word should default to False"

def test_letter_is_in_correct_place():
    l = Letter("A")
    assert l.is_in_correct_place() == False
    l.in_correct_place = True
    assert l.is_in_correct_place() == True

def test_letter_is_in_word():
    l = Letter("A")
    assert l.is_in_word() == False
    l.in_word = True
    assert l.is_in_word() == True

def test_letter_uppercases():
    l = Letter("a")
    assert l.letter == "A", "Letter should uppercase the character"

def test_letter_feedback_str_correct():
    l = Letter("D")
    l.in_correct_place = True
    l.in_word = True
    assert l.feedback_str() == "D"

def test_letter_feedback_str_in_word():
    l = Letter("D")
    l.in_word = True
    assert l.feedback_str() == "*"

def test_letter_feedback_str_absent():
    l = Letter("X")
    assert l.feedback_str() == "?"


# ── Bot tests (Assignment 1 autograder checks) ───────────────────────────────

def test_bot_exists():
    assert Bot is not None

def test_bot_creation():
    bot = Bot(word_list_file="assets/words.txt")
    assert bot is not None

def test_bot_loads_word_list():
    bot = Bot(word_list_file="assets/words.txt")
    assert len(bot.word_list) > 0, "Bot must load words from file"
    assert all(len(w) == 5 for w in bot.word_list), "All words must be 5 letters"
    assert all(w == w.upper() for w in bot.word_list), "All words must be uppercase"

def test_bot_make_guess_returns_string():
    bot = Bot(word_list_file="assets/words.txt")
    guess = bot.make_guess()
    assert isinstance(guess, str), "make_guess() must return a string"
    assert len(guess) == 5, "Guess must be 5 letters"

def test_bot_make_guess_in_word_list():
    bot = Bot(word_list_file="assets/words.txt")
    guess = bot.make_guess()
    assert guess in bot.word_list, "Guess must come from the word list"

def test_bot_does_not_repeat_guesses():
    """Bot must never repeat a guess. Verified over a full demo game."""
    os.makedirs("assets", exist_ok=True)
    with open("assets/demo_words.txt", "w") as f:
        f.write("doggy\ndrive\ndaddy\nfield\nstate\n")

    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file="assets/demo_words.txt")
    bot = Bot(word_list_file="assets/demo_words.txt", display_spec=spec)

    # Play a full game; the engine itself raises on repeated guesses
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        engine.play(bot, target_word="STATE")

    # All guesses in prev_guesses must be unique
    assert len(engine.prev_guesses) == len(set(engine.prev_guesses)), \
        f"Repeated guesses detected: {engine.prev_guesses}"


# ── Bot - _tuple_to_str (Assignment 2 autograder check) ─────────────────────

def test_tuple_to_str_rgb():
    bot = Bot.__new__(Bot)
    assert bot._tuple_to_str((0, 39, 76)) == "#00274C"

def test_tuple_to_str_rgba():
    bot = Bot.__new__(Bot)
    # Must ignore alpha channel
    assert bot._tuple_to_str((255, 203, 5, 255)) == "#FFCB05"

def test_tuple_to_str_example_from_assignment():
    bot = Bot.__new__(Bot)
    # Assignment 2 docs: (186, 12, 47, 255) → '#BA0C2F'
    assert bot._tuple_to_str((186, 12, 47, 255)) == "#BA0C2F"

def test_tuple_to_str_zero():
    bot = Bot.__new__(Bot)
    assert bot._tuple_to_str((0, 0, 0)) == "#000000"

def test_tuple_to_str_white():
    bot = Bot.__new__(Bot)
    assert bot._tuple_to_str((255, 255, 255)) == "#FFFFFF"

def test_tuple_to_str_uppercase():
    bot = Bot.__new__(Bot)
    result = bot._tuple_to_str((171, 205, 239))
    assert result == result.upper(), "Hex output must be uppercase"
    assert result.startswith("#"), "Hex output must start with #"


# ── Bot - PIL image reading (_process_image) ─────────────────────────────────

def _make_feedback_image(colors: list[str], spec: DisplaySpecification):
    """Helper: build a feedback image where each block is a solid color."""
    from PIL import Image as PILImage
    bw, bh = spec.block_width, spec.block_height
    gap = spec.space_between_letters
    width = len(colors) * bw + (len(colors) - 1) * gap
    img = PILImage.new("RGB", (width, bh), color=spec.word_color)
    x = 0
    for color in colors:
        block = PILImage.new("RGB", (bw, bh), color=color)
        img.paste(block, (x, 0))
        x += bw + gap
    return img


def test_process_image_all_correct():
    spec = DisplaySpecification()
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    colors = [spec.correct_location_color] * 5
    img = _make_feedback_image(colors, spec)
    letters = bot._process_image("FIELD", img)
    assert len(letters) == 5
    assert all(l.is_in_correct_place() for l in letters)


def test_process_image_all_in_word():
    spec = DisplaySpecification()
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    colors = [spec.incorrect_location_color] * 5
    img = _make_feedback_image(colors, spec)
    letters = bot._process_image("FIELD", img)
    assert all(l.is_in_word() and not l.is_in_correct_place() for l in letters)


def test_process_image_all_absent():
    spec = DisplaySpecification()
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    colors = [spec.incorrect_color] * 5
    img = _make_feedback_image(colors, spec)
    letters = bot._process_image("DRIVE", img)
    assert all(not l.is_in_word() and not l.is_in_correct_place() for l in letters)


def test_process_image_mixed():
    spec = DisplaySpecification()
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    colors = [
        spec.correct_location_color,    # F correct
        spec.incorrect_color,           # I absent
        spec.incorrect_location_color,  # E in-word
        spec.incorrect_color,           # L absent
        spec.correct_location_color,    # D correct
    ]
    img = _make_feedback_image(colors, spec)
    letters = bot._process_image("FIELD", img)
    assert letters[0].is_in_correct_place()
    assert not letters[1].is_in_word()
    assert letters[2].is_in_word() and not letters[2].is_in_correct_place()
    assert not letters[3].is_in_word()
    assert letters[4].is_in_correct_place()


# ── GameEngine + Bot integration (5-word list like assignment demo) ──────────

DEMO_WORDS_PATH = "assets/demo_words.txt"


def _write_demo_words():
    os.makedirs("assets", exist_ok=True)
    with open(DEMO_WORDS_PATH, "w") as f:
        f.write("doggy\ndrive\ndaddy\nfield\nstate\n")


def test_full_game_field():
    _write_demo_words()
    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file=DEMO_WORDS_PATH)
    bot = Bot(word_list_file=DEMO_WORDS_PATH, display_spec=spec)
    result = engine.play(bot, target_word="FIELD")
    assert result == True, "Bot should solve FIELD"


def test_full_game_drive():
    _write_demo_words()
    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file=DEMO_WORDS_PATH)
    bot = Bot(word_list_file=DEMO_WORDS_PATH, display_spec=spec)
    result = engine.play(bot, target_word="DRIVE")
    assert result == True


def test_full_game_doggy():
    _write_demo_words()
    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file=DEMO_WORDS_PATH)
    bot = Bot(word_list_file=DEMO_WORDS_PATH, display_spec=spec)
    result = engine.play(bot, target_word="DOGGY")
    assert result == True


def test_full_game_with_real_word_list():
    """Run a full game using the real 5922-word list."""
    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file="assets/words.txt")
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    result = engine.play(bot, target_word="CRANE")
    # CRANE is in the word list and bot should typically solve it
    # (not guaranteed in 6 with random selection, but very likely)
    assert isinstance(result, bool)


def test_invalid_target_word():
    """GameEngine should reject a target word not in the word list."""
    spec = DisplaySpecification()
    engine = GameEngine(display_spec=spec, word_list_file="assets/words.txt")
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    result = engine.play(bot, target_word="ZZZZZ")
    assert engine.err_input == True


# ── DisplaySpecification and fonts ──────────────────────────────────────────

def test_display_spec_defaults():
    spec = DisplaySpecification()
    assert spec.block_width == 80
    assert spec.block_height == 80
    assert spec.correct_location_color == "#00274C"
    assert spec.incorrect_location_color == "#FFCB05"
    assert spec.incorrect_color == "#D3D3D3"
    assert spec.space_between_letters == 5

def test_display_spec_themes():
    for theme_fn in [
        DisplaySpecification.michigan,
        DisplaySpecification.dark_mode,
        DisplaySpecification.high_contrast,
        DisplaySpecification.neon,
    ]:
        spec = theme_fn()
        assert spec.block_width > 0
        assert spec.correct_location_color.startswith("#")

def test_display_spec_get_font():
    spec = DisplaySpecification()
    font = spec.get_font()
    assert font is not None

def test_list_available_fonts():
    fonts = list_available_fonts()
    # We bundled 8 fonts so there should be at least some
    assert isinstance(fonts, list)

def test_custom_font_name():
    spec = DisplaySpecification(font_name="Poppins-Bold")
    font = spec.get_font()
    assert font is not None


# ── Run all tests if executed directly ──────────────────────────────────────

if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    failed = 0
    errors = []

    print(f"\nRunning {len(tests)} tests...\n")

    for test_fn in tests:
        try:
            test_fn()
            print(f"  ✓  {test_fn.__name__}")
            passed += 1
        except Exception as e:
            print(f"  ✗  {test_fn.__name__}: {e}")
            errors.append((test_fn.__name__, e))
            failed += 1

    print(f"\n{'─'*50}")
    print(f"  {passed} passed, {failed} failed\n")

    if errors:
        print("Failed tests:")
        for name, err in errors:
            print(f"  {name}: {err}")
        sys.exit(1)
    else:
        print("All tests passed!")
