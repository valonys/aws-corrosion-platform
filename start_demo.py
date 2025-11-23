#!/usr/bin/env python3
"""
Demo startup script for Corrosion Inspection Agent
Ensures demo mode is activated before starting services
"""

import os
import sys

# Add current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import demo mode to activate mocks
import demo_mode

print("🎭 Demo mode activated - ready to start services!")
print("🌐 API will be available at: http://localhost:8000")
print("🎨 UI will be available at: http://localhost:8501")
