"""
wordpy — Autonomous WordPy Solver
==================================
A PIL-image-reading, constraint-based solver for the WordPy game.

Quick start
-----------
    from wordpy import GameEngine, Bot, DisplaySpecification

    spec = DisplaySpecification()                     # Michigan blue/maize (default)
    engine = GameEngine(display_spec=spec)
    bot = Bot(word_list_file="assets/words.txt", display_spec=spec)
    engine.play(bot, target_word="FIELD")
"""

from .letter import Letter
from .display_spec import DisplaySpecification, list_available_fonts
from .game_engine import GameEngine
from .bot import Bot

__all__ = [
    "Letter",
    "DisplaySpecification",
    "list_available_fonts",
    "GameEngine",
    "Bot",
]
