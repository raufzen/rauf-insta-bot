#!/usr/bin/env python3
"""Panel entry point.

Many Pterodactyl / hosting eggs start the server with `python main.py`.
The real code lives in bot.py, so this file just forwards to it.
"""
from bot import main

if __name__ == "__main__":
    main()
