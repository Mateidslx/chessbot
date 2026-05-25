import logging
import sys

# Configure logging to file and console
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    handlers=[
        logging.FileHandler("vbot.log"),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger("VBot")

class UIHandler(logging.Handler):
    def __init__(self, ui_label):
        super().__init__()
        self.ui_label = ui_label

    def emit(self, record):
        log_entry = self.format(record)
        # Update UI label in a thread-safe way if needed, 
        # but for simplicity we'll assume the orchestrator handles UI updates
        pass

def get_logger(name):
    return logging.getLogger(f"VBot.{name}")
