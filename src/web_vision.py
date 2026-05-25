import cv2
import mss
import numpy as np
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import chess
import time
import os
import re

class WebVision:
    def __init__(self, debugger_address="127.0.0.1:9222"):
        self.debugger_address = debugger_address
        self.driver = None
        self.board_element = None
        self._last_rect_time = 0
        self._rect_cache = None
        self.sct = mss.mss()
        self.last_board_img = None

    def get_board_screenshot(self):
        """
        Takes a screenshot of the board area using screen coordinates.
        """
        rect = self.get_board_rect()
        if not rect: return None
        
        # Adjust Selenium coords (browser) to Screen coords
        # This assumes the browser is on the primary monitor and not scaled
        # We might need to adjust for browser header height
        header_offset = 125 # Estimate for Chrome header
        
        monitor = {
            "top": int(rect['y'] + header_offset),
            "left": int(rect['x']),
            "width": int(rect['w']),
            "height": int(rect['h'])
        }
        
        sct_img = self.sct.grab(monitor)
        return np.array(sct_img)

    def get_changed_squares(self, threshold_px=20, min_diff_area=0.04):
        """
        Detects which squares changed visually by comparing current screenshot with last_board_img.
        Returns a list of (square_index, diff_ratio) sorted by diff_ratio.
        """
        current_img = self.get_board_screenshot()
        if current_img is None or self.last_board_img is None:
            if current_img is not None: self.last_board_img = current_img
            return []

        if current_img.shape != self.last_board_img.shape:
            self.last_board_img = current_img
            return []

        # Convert to gray and apply slight blur to reduce noise/flicker
        gray_last = cv2.GaussianBlur(cv2.cvtColor(self.last_board_img, cv2.COLOR_BGR2GRAY), (3,3), 0)
        gray_curr = cv2.GaussianBlur(cv2.cvtColor(current_img, cv2.COLOR_BGR2GRAY), (3,3), 0)
        
        diff = cv2.absdiff(gray_last, gray_curr)
        
        h, w = diff.shape
        sq_h, sq_w = h // 8, w // 8
        
        changed_squares = []
        is_flipped = self.get_orientation() == chess.BLACK
        
        for visual_rank in range(8):
            for visual_file in range(8):
                # Focus more on the center of the square to avoid border changes/highlights
                margin_h, margin_w = int(sq_h * 0.1), int(sq_w * 0.1)
                y1, y2 = visual_rank * sq_h + margin_h, (visual_rank + 1) * sq_h - margin_h
                x1, x2 = visual_file * sq_w + margin_w, (visual_file + 1) * sq_w - margin_w
                
                sq_diff = diff[y1:y2, x1:x2]
                
                # Count pixels that changed more than threshold_px
                diff_pixels = np.count_nonzero(sq_diff > threshold_px)
                diff_ratio = diff_pixels / sq_diff.size
                
                if diff_ratio > min_diff_area:
                    # Convert visual coords to chess square index
                    if is_flipped:
                        chess_rank = visual_rank
                        chess_file = 7 - visual_file
                    else:
                        chess_rank = 7 - visual_rank
                        chess_file = visual_file
                    
                    sq_idx = chess_rank * 8 + chess_file
                    changed_squares.append((sq_idx, diff_ratio))
        
        # Sort by most changed first
        changed_squares.sort(key=lambda x: x[1], reverse=True)
        return changed_squares

    def update_last_img(self):
        """Updates the visual cache with a fresh screenshot."""
        self.last_board_img = self.get_board_screenshot()

    def has_visual_change(self, threshold=0.01):
        """
        Detects if the board has changed visually by comparing pixels.
        """
        current_img = self.get_board_screenshot()
        if current_img is None: return False
        
        if self.last_board_img is None:
            self.last_board_img = current_img
            return False
            
        # Compare images (MSE or absolute diff)
        diff = cv2.absdiff(self.last_board_img, current_img)
        gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
        change_ratio = np.count_nonzero(gray_diff > 30) / gray_diff.size
        
        self.last_board_img = current_img
        return change_ratio > threshold

    def connect(self):
        """
        Attaches to an existing Chrome instance with remote debugging enabled.
        """
        try:
            chrome_options = Options()
            chrome_options.add_experimental_option("debuggerAddress", self.debugger_address)
            self.driver = webdriver.Chrome(options=chrome_options)
            # Find the Chess.com tab
            for handle in self.driver.window_handles:
                self.driver.switch_to.window(handle)
                if "chess.com" in self.driver.current_url.lower():
                    print(f"Connected to Chess.com tab: {self.driver.title}")
                    return True
            print("Chess.com tab not found.")
            return False
        except Exception as e:
            print(f"Failed to connect to browser: {e}")
            return False

    def get_opponent_elo(self):
        """
        Extracts the opponent's Elo from the DOM using multiple fallback selectors.
        """
        selectors = [
            "#board-layout-player-top .user-tagline-rating",
            ".user-tagline-rating",
            ".user-rating",
            ".player-tagline .user-rating"
        ]
        for selector in selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for el in elements:
                    if el.is_displayed() and el.text:
                        match = re.search(r'(\d+)', el.text)
                        if match: return int(match.group(1))
            except: continue
        return None

    def get_clocks(self):
        """
        Extracts both player and opponent clocks (remaining seconds).
        """
        clocks = {'player': 600, 'opponent': 600}
        selectors = {
            'player': ".clock-bottom .clock-time-monospace, .clock-player-bottom .clock-time-monospace",
            'opponent': ".clock-top .clock-time-monospace, .clock-player-top .clock-time-monospace"
        }
        
        def parse_time(time_str):
            if not time_str: return 0
            parts = time_str.split(':')
            try:
                if len(parts) == 3: return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
                elif len(parts) == 2: return int(parts[0]) * 60 + float(parts[1])
                else: return float(time_str)
            except: return 0

        for key, selector in selectors.items():
            try:
                el = self.driver.find_element(By.CSS_SELECTOR, selector)
                if el.is_displayed(): clocks[key] = parse_time(el.text)
            except: continue
        return clocks

    def get_board_rect(self):
        """
        Gets the screen coordinates of the chessboard element (cached for performance).
        """
        now = time.time()
        if self._rect_cache and (now - self._last_rect_time < 5.0):
            return self._rect_cache

        selectors = ["chess-board", "wc-chess-board", ".board", "#board-layout-main"]
        for selector in selectors:
            try:
                if selector.startswith(".") or selector.startswith("#"):
                    el = self.driver.find_element(By.CSS_SELECTOR, selector)
                else:
                    el = self.driver.find_element(By.TAG_NAME, selector)
                
                if el.is_displayed():
                    self.board_element = el
                    location = el.location
                    size = el.size
                    self._rect_cache = {'x': location['x'], 'y': location['y'], 'w': size['width'], 'h': size['height']}
                    self._last_rect_time = now
                    return self._rect_cache
            except: continue
        return None

    def get_fen(self):
        """
        Optimized FEN extraction using direct CSS selectors.
        Filters out pieces that are being captured or are outside the board.
        """
        try:
            if not self.board_element:
                if not self.get_board_rect(): return None
            
            # Use faster selector for pieces
            pieces = self.board_element.find_elements(By.CSS_SELECTOR, ".piece")
            if not pieces: return None

            board = chess.BaseBoard.empty()
            found_any = False
            
            # Map to keep track of pieces per square to handle overlaps during animation
            square_map = {}

            for p in pieces:
                cls = p.get_attribute("class")
                # Ignore pieces that are in the middle of being dragged, captured, or fading out
                if "dragging" in cls or "hidden" in cls or "fading" in cls:
                    continue
                
                # Some themes use different classes for captured pieces
                style = p.get_attribute("style")
                if style and ("opacity: 0" in style or "display: none" in style):
                    continue

                match_piece = re.search(r'\b([wb][pnbrqk])\b', cls)
                match_square = re.search(r'square-(\d+)', cls)
                
                if match_piece and match_square:
                    piece_type = match_piece.group(1)
                    square_str = match_square.group(1)
                    
                    file = int(square_str[0]) - 1
                    rank = int(square_str[1]) - 1
                    square_index = rank * 8 + file
                    
                    color = chess.WHITE if piece_type[0] == "w" else chess.BLACK
                    pt_char = piece_type[1].upper()
                    pt_val = {'P':1, 'N':2, 'B':3, 'R':4, 'Q':5, 'K':6}.get(pt_char, 1)
                    
                    # Store piece. If multiple pieces on same square, 
                    # we check which one is "more" valid (not fading out)
                    # For now, just take the last one found as it's usually the 'new' one
                    square_map[square_index] = chess.Piece(pt_val, color)
                    found_any = True
            
            if not found_any: return None
            
            for sq, piece in square_map.items():
                board.set_piece_at(sq, piece)
                
            return board.board_fen()
        except: return None

    def get_stable_fen(self, attempts=3, interval=0.1):
        """
        Reads the FEN multiple times to ensure the board is stable (not animating).
        """
        last_fen = None
        consistent_count = 0
        
        for _ in range(attempts):
            current_fen = self.get_fen()
            if current_fen and current_fen == last_fen:
                consistent_count += 1
                if consistent_count >= 2:
                    return current_fen
            else:
                consistent_count = 1
            last_fen = current_fen
            time.sleep(interval)
            
        return last_fen

    def select_promotion_piece(self, piece_type_char):
        try:
            color_prefix = 'w' if self.get_orientation() == chess.WHITE else 'b'
            target_class = f"promotion-piece.{color_prefix}{piece_type_char.lower()}"
            time.sleep(0.3)
            self.driver.find_element(By.CSS_SELECTOR, f".{target_class}").click()
            return True
        except: return False

    def get_last_move_from_highlights(self):
        """
        Detects the last move by looking at the highlighted squares on the board.
        Returns a tuple (from_square_name, to_square_name) or None.
        """
        try:
            # Chess.com uses classes like 'highlight' or 'last-move'
            highlights = self.driver.find_elements(By.CSS_SELECTOR, ".highlight")
            if len(highlights) < 2:
                # Try another common selector for highlights
                highlights = self.driver.find_elements(By.XPATH, "//*[contains(@class, 'highlight')]")
            
            squares = []
            for hl in highlights:
                cls = hl.get_attribute("class")
                # Class looks like: "highlight square-52"
                match = re.search(r'square-(\d+)', cls)
                if match:
                    sq_code = match.group(1)
                    file = int(sq_code[0]) - 1
                    rank = int(sq_code[1]) - 1
                    squares.append(chess.square_name(chess.square(file, rank)))
            
            # We expect exactly 2 squares for a standard move highlight
            if len(squares) >= 2:
                # Note: This doesn't tell us direction, but we can compare with our board
                return list(set(squares))
            return None
        except:
            return None

    def detect_manual_arrow(self):
        """
        Detects an arrow drawn by the user (Right-click drag).
        Chess.com arrows are usually orange/yellow.
        Returns a tuple (from_square, to_square) or None.
        """
        img = self.get_board_screenshot()
        if img is None: return None

        # Convert to HSV
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # Standard Chess.com Orange Arrow
        lower_orange = np.array([5, 120, 120])
        upper_orange = np.array([20, 255, 255])
        mask = cv2.inRange(hsv, lower_orange, upper_orange)
        
        # Also check for Yellow/Green arrows just in case
        lower_yellow = np.array([25, 120, 120])
        upper_yellow = np.array([35, 255, 255])
        mask_yellow = cv2.inRange(hsv, lower_yellow, upper_yellow)
        mask = cv2.bitwise_or(mask, mask_yellow)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if len(contours) == 0: return None
        
        largest = max(contours, key=cv2.contourArea)
        if cv2.contourArea(largest) < 400: return None
        
        # Find the two points furthest from each other in the contour
        # This identifies the head and tail of the arrow
        points = largest.reshape(-1, 2)
        
        # Simplify contour to get sharp points
        epsilon = 0.02 * cv2.arcLength(largest, True)
        approx = cv2.approxPolyDP(largest, epsilon, True)
        approx_pts = approx.reshape(-1, 2)
        
        if len(approx_pts) < 2: return None
        
        # Find extreme pair
        max_dist = 0
        p1, p2 = approx_pts[0], approx_pts[1]
        for i in range(len(approx_pts)):
            for j in range(i + 1, len(approx_pts)):
                d = np.linalg.norm(approx_pts[i] - approx_pts[j])
                if d > max_dist:
                    max_dist = d
                    p1, p2 = approx_pts[i], approx_pts[j]

        h, w = mask.shape
        sq_h, sq_w = h // 8, w // 8
        
        def pt_to_sq(pt):
            x, y = pt
            v_file = int(x // sq_w)
            v_rank = int(y // sq_h)
            v_file = max(0, min(7, v_file))
            v_rank = max(0, min(7, v_rank))
            is_flipped = self.get_orientation() == chess.BLACK
            if is_flipped: return v_rank * 8 + (7 - v_file)
            else: return (7 - v_rank) * 8 + v_file

        return (pt_to_sq(p1), pt_to_sq(p2))

    def get_orientation(self):
        """
        Checks if the board is flipped (Black at bottom).
        """
        try:
            # More robust selector for orientation
            board = self.driver.find_element(By.CSS_SELECTOR, "chess-board, .board, #board-layout-main")
            board_classes = board.get_attribute("class")
            if "flipped" in board_classes:
                return chess.BLACK
            
            # Fallback: Check coordinate labels if they exist
            coords = self.driver.find_elements(By.CSS_SELECTOR, ".coords text, .coordinate-light")
            for c in coords:
                if c.is_displayed() and "1" in c.text:
                    # If '1' is at the top (low Y), board is likely flipped
                    y = c.location['y']
                    board_y = board.location['y']
                    if y < board_y + 100: # '1' is near the top
                        return chess.BLACK
                    break
            return chess.WHITE
        except:
            return chess.WHITE

    def get_active_turn(self):
        """
        Detects whose turn it is by looking at active clock highlights and other indicators.
        Returns chess.WHITE or chess.BLACK.
        """
        try:
            # Selectors for the active clock/turn indicator on Chess.com
            active_selectors = [
                ".clock-player-turn", 
                ".clock-active",
                ".timer-active",
                ".player-tagline.active",
                ".player-turn", # For computer games
                ".clock-component.is-active"
            ]
            
            is_flipped = self.get_orientation() == chess.BLACK
            
            for selector in active_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                for el in elements:
                    if el.is_displayed():
                        # Determine if this element belongs to top or bottom player
                        # We look at the parent classes or the position
                        parent = el.find_element(By.XPATH, "./..")
                        parent_class = parent.get_attribute("class") + " " + el.get_attribute("class")
                        
                        # Top player indicators
                        if any(x in parent_class for x in ["clock-top", "clock-player-top", "player-tagline-top", "player-top"]):
                            return chess.BLACK if not is_flipped else chess.WHITE
                        # Bottom player indicators
                        if any(x in parent_class for x in ["clock-bottom", "clock-player-bottom", "player-tagline-bottom", "player-bottom"]):
                            return chess.WHITE if not is_flipped else chess.BLACK
                        
                        # Fallback to coordinates if classes are ambiguous
                        y = el.location['y']
                        board_rect = self.get_board_rect()
                        if board_rect:
                            if y < board_rect['y'] + board_rect['h'] / 2:
                                # Element is in the upper half
                                return chess.BLACK if not is_flipped else chess.WHITE
                            else:
                                # Element is in the lower half
                                return chess.WHITE if not is_flipped else chess.BLACK
            return None
        except:
            return None

if __name__ == "__main__":
    wv = WebVision()
    if wv.connect():
        print(f"FEN: {wv.get_fen()}")
