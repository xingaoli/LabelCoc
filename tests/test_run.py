#!/usr/bin/env python
"""Test script to capture any runtime errors."""

import sys
import traceback
from datetime import datetime
from pathlib import Path

# Create error log file
log_file = Path("error_log.txt")
log_file.write_text(f"=== Test Run at {datetime.now()} ===\n\n")

try:
    from PySide6.QtWidgets import QApplication
    from ui.main_window import MainWindow

    log_file.write_text("Step 1: Imports successful\n", encoding='utf-8')

    app = QApplication(sys.argv)
    log_file.write_text("Step 2: QApplication created\n", encoding='utf-8')

    window = MainWindow()
    log_file.write_text("Step 3: MainWindow created\n", encoding='utf-8')

    window.show()
    log_file.write_text("Step 4: Window shown\n", encoding='utf-8')

    log_file.write_text("\n=== SUCCESS: Application started without errors ===\n", encoding='utf-8')
    print("✅ Application started successfully!")
    print(f"Log saved to: {log_file}")

except Exception as e:
    error_msg = f"ERROR: {type(e).__name__}: {e}\n\nTRACEBACK:\n{traceback.format_exc()}"
    log_file.write_text(f"\n{error_msg}\n", encoding='utf-8')
    print(f"❌ Error occurred. Check {log_file} for details.")
    print(f"Error: {e}")
    sys.exit(1)
