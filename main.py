import sys
import os

# Add src to the path so we can import modules from it
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from ui import VBotUI

if __name__ == "__main__":
    app = VBotUI()
    app.mainloop()
