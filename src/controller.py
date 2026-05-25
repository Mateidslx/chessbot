import pyautogui
import time
import random
import numpy as np

class ChessController:
    def __init__(self):
        pyautogui.PAUSE = 0.05
        pyautogui.FAILSAFE = True

    def _move_mouse_organic(self, target_x, target_y):
        """
        Moves the mouse to a target position using a natural, non-linear path.
        """
        # Organic path with tweening
        tweens = [pyautogui.easeInOutQuad, pyautogui.easeInOutCubic, pyautogui.easeInOutSine]
        chosen_tween = random.choice(tweens)
        
        # Add slight randomness to the destination
        jitter = 8
        final_x = target_x + random.randint(-jitter, jitter)
        final_y = target_y + random.randint(-jitter, jitter)

        # Move with realistic duration
        pyautogui.moveTo(final_x, final_y, duration=random.uniform(0.2, 0.45), tween=chosen_tween)

    def draw_arrow(self, start_pos, end_pos):
        """
        Draws a strategic arrow on Chess.com by right-clicking and dragging.
        """
        x1, y1 = start_pos
        x2, y2 = end_pos

        # Move to start
        pyautogui.moveTo(x1, y1, duration=0.15)
        # Right-click drag
        pyautogui.mouseDown(button='right')
        pyautogui.moveTo(x2, y2, duration=0.25)
        pyautogui.mouseUp(button='right')

    def clear_hints(self, board_rect):
        """
        Clears all arrows/highlights by left-clicking an empty area of the board.
        """
        # Click a small offset from the center or corner
        bx, by, bw, bh = board_rect['x'], board_rect['y'], board_rect['w'], board_rect['h']
        pyautogui.click(bx + 10, by + 10)

    def human_move(self, start_pos, end_pos):
        """
        Executes a move by clicking the source square and then the destination square.
        This avoids the "shaking" associated with dragging and looks more natural.
        """
        x1, y1 = start_pos
        x2, y2 = end_pos

        # 1. Move to start square and click
        self._move_mouse_organic(x1, y1)
        pyautogui.click()
        
        # Human-like delay between selection and placement
        time.sleep(random.uniform(0.15, 0.35))
        
        # 2. Move to destination square and click
        self._move_mouse_organic(x2, y2)
        pyautogui.click()
        
        # Short delay after move to simulate human releasing focus
        time.sleep(random.uniform(0.1, 0.25))

    def click_square(self, pos):
        x, y = pos
        self._move_mouse_organic(x, y)
        pyautogui.click()

if __name__ == "__main__":
    ctrl = ChessController()
    print("Controller initialized. Click-click movement active.")
