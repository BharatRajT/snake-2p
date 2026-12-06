"""Presentation layer: window, event loop, rendering (spec: Architecture).

Owns everything pygame. Reads Match state from the logic layer and draws it;
never mutates logic state.
"""