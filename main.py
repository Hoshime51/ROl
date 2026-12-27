#!/usr/bin/env python3
"""Valdeluz — Punto de entrada.

Doble clic en Windows (o: python main.py).
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.cli import main

if __name__ == "__main__":
    main()
