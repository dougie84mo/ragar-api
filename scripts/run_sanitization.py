#!/usr/bin/env python3
"""
Simple runner script for phone number sanitization
"""

import asyncio
import sys
import os

# Add the parent directory to the path so we can import from app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sanitize_phone_numbers import sanitize_phone_numbers

if __name__ == "__main__":
    print("🚀 RAGAR Phone Number Sanitization")
    print("=" * 40)
    asyncio.run(sanitize_phone_numbers())
