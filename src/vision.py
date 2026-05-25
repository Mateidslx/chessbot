import cv2
import mss
import numpy as np
import time
import os
import ctypes
import chess

class ChessVision:
    def __init__(self):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except:
            try: ctypes.windll.user32.SetProcessDPIAware()
            except: pass
            
        self.sct = mss.mss()
        self.board_bbox = None
        self.square_size = 0
        self.last_screenshot = None
        self._template_cache = {}

    def capture_screen(self):
        monitor = self.sct.monitors[1]
        screenshot = self.sct.grab(monitor)
        img = np.array(screenshot)
        self.last_screenshot = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        return self.last_screenshot

    def select_board_manually(self):
        img = self.capture_screen()
        roi = cv2.selectROI("SELECT BOARD (START POSITION)", img, fromCenter=False, showCrosshair=True)
        cv2.destroyWindow("SELECT BOARD (START POSITION)")
        
        if roi[2] > 100 and roi[3] > 100:
            self.board_bbox = roi
            self.square_size = roi[2] / 8
            self.learn_signatures(img)
            return True
        return False

    def get_signature(self, sq_img):
        """
        Gradient-Edge Signature: Extracts the structural outline of the piece.
        Immune to theme colors, highlights, and dark modes.
        """
        gray = cv2.cvtColor(sq_img, cv2.COLOR_BGR2GRAY)
        
        # 1. Contrast Stretching
        gray = cv2.equalizeHist(gray)
        
        # 2. Edge Detection (Canny)
        edges = cv2.Canny(gray, 100, 200)
        
        # 3. Focus on center (remove board grid lines)
        h, w = edges.shape
        margin = int(h * 0.15)
        center = edges[margin:h-margin, margin:w-margin]
        
        # 4. Dilation to make the signature "fatter" and more robust to minor shifts
        kernel = np.ones((3,3), np.uint8)
        sig = cv2.dilate(center, kernel, iterations=1)
        
        return sig

    def learn_signatures(self, full_img):
        bx, by, bw, bh = self.board_bbox
        sq_size = int(bw / 8)
        board_img = full_img[by:by+bh, bx:bx+bw]
        
        starting_labels = [
            'r','n','b','q','k','b','n','r',
            'p','p','p','p','p','p','p','p',
            '.','.','.','.','.','.','.','.',
            '.','.','.','.','.','.','.','.',
            '.','.','.','.','.','.','.','.',
            '.','.','.','.','.','.','.','.',
            'P','P','P','P','P','P','P','P',
            'R','N','B','Q','K','B','N','R'
        ]

        self._template_cache = {}
        for i in range(64):
            rank, file = i // 8, i % 8
            sx, sy = file * sq_size, rank * sq_size
            sq_img = board_img[sy:sy+sq_size, sx:sx+sq_size]
            label = starting_labels[i]
            
            sig = self.get_signature(sq_img)
            
            if label != '.':
                if label not in self._template_cache:
                    self._template_cache[label] = []
                self._template_cache[label].append(sig)
                cv2.imwrite(f"data/pieces/{label}_{i}.png", sig)

    def is_empty(self, sig):
        # Empty squares have very few edges in the center
        edge_pixels = cv2.countNonZero(sig)
        return edge_pixels < (sig.size * 0.05)

    def detect_current_fen(self, image):
        if not self.board_bbox: return None
        bx, by, bw, bh = self.board_bbox
        sq_size = int(bw / 8)
        board_img = image[by:by+bh, bx:bx+bw]
        debug_img = board_img.copy()

        if not self._template_cache:
            self.load_cache_from_disk()

        fen_rows = []
        for rank in range(8):
            row_pieces = ""
            empty_count = 0
            for file in range(8):
                sx, sy = file * sq_size, rank * sq_size
                sq_img = board_img[sy:sy+sq_size, sx:sx+sq_size]
                
                sig = self.get_signature(sq_img)
                
                if self.is_empty(sig):
                    empty_count += 1
                    continue
                
                best_label, max_score = ".", 0.2
                for label, masters in self._template_cache.items():
                    for master in masters:
                        if master.shape != sig.shape:
                            master = cv2.resize(master, (sig.shape[1], sig.shape[0]))
                        
                        # Use Correlation Matching on Edges
                        res = cv2.matchTemplate(sig, master, cv2.TM_CCOEFF_NORMED)
                        _, score, _, _ = cv2.minMaxLoc(res)
                        if score > max_score:
                            max_score = score
                            best_label = label
                
                if best_label != ".":
                    if empty_count > 0:
                        row_pieces += str(empty_count)
                        empty_count = 0
                    row_pieces += best_label
                    cv2.putText(debug_img, best_label, (sx+5, sy+25), 0, 0.6, (0,255,0), 2)
                else:
                    empty_count += 1
            
            if empty_count > 0: row_pieces += str(empty_count)
            fen_rows.append(row_pieces)
            
        cv2.imwrite("debug_vision.png", debug_img)
        return "/".join(fen_rows) + " w - - 0 1"

    def load_cache_from_disk(self):
        self._template_cache = {}
        if not os.path.exists("data/pieces"): return
        for f in os.listdir("data/pieces"):
            if f.endswith(".png") and "_" in f:
                label = f.split("_")[0]
                sig = cv2.imread(os.path.join("data/pieces", f), cv2.IMREAD_GRAYSCALE)
                if label not in self._template_cache:
                    self._template_cache[label] = []
                self._template_cache[label].append(sig)

    def get_square_hash(self, square_img):
        resized = cv2.resize(square_img, (8, 8))
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
        return (gray > gray.mean()).astype(int).flatten()

    def fast_detect_changes(self, current_img, last_hashes):
        if not self.board_bbox or last_hashes is None: return [], None
        bx, by, bw, bh = self.board_bbox
        sq_size = bw // 8
        board_img = current_img[by:by+bh, bx:bx+bw]
        new_hashes, changed_indices = [], []
        for i in range(64):
            rank, file = i // 8, i % 8
            sx, sy = file * sq_size, rank * sq_size
            sq_img = board_img[sy:sy+sq_size, sx:sx+sq_size]
            h = self.get_square_hash(sq_img)
            new_hashes.append(h)
            if not np.array_equal(h, last_hashes[i]):
                chess_rank = 7 - rank
                changed_indices.append(chess_rank * 8 + file)
        return changed_indices, new_hashes
