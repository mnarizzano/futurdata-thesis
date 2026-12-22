import os
import sys

# Add src directory to Python path
src_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
sys.path.insert(0, src_path)

# Import and run the main application
if __name__ == "__main__":
    from main.main import main

    main()
