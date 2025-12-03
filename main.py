import sys
import os
import tkinter as tk
from pathlib import Path

def main():
    """Main entry point for SimDock 3.1"""
    try:
        # Initialize logging
        from core.logger import setup_logging
        setup_logging()
        
        print("Starting SimDock 3.1...")
        print("Available docking engines will be detected automatically.")
        
        # Ensure we can import from the current directory if running as script
        # This is cleaner than sys.path.insert(0, ...) but still allows running directly
        if __name__ == "__main__" and __package__ is None:
            # Add the parent directory to sys.path to allow imports
            current_dir = Path(__file__).resolve().parent
            if str(current_dir) not in sys.path:
                sys.path.append(str(current_dir))
        
        # Import and create the application
        # Using absolute imports assuming the package structure is correct
        try:
            from gui.main_window import MainWindow
        except ImportError:
            # Fallback if running from outside the package without installation
            # This handles the case where the user runs `python main.py` from the root
            # and the directory is not in python path implicitly in some environments
            current_dir = Path(__file__).resolve().parent
            if str(current_dir) not in sys.path:
                sys.path.append(str(current_dir))
            from gui.main_window import MainWindow

        app = MainWindow()
        app.run()
        
    except Exception as e:
        print(f"Failed to start SimDock: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter to close...")

if __name__ == "__main__":
    main()
