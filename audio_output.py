"""Expose the Project2 speech adapter to existing root imports and CLI users."""

from Project2.audio_output import *  # noqa: F401,F403 - preserve the public API
from Project2.audio_output import main


if __name__ == "__main__":
    raise SystemExit(main())
