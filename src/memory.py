import json
import os
import cv2
import numpy as np

class VBotMemory:
    def __init__(self, data_dir="data"):
        self.data_dir = data_dir
        self.config_path = os.path.join(data_dir, "config.json")
        self.config = self.load_config()

    def load_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r') as f:
                    content = f.read().strip()
                    if not content:
                        return {"last_board_bbox": None, "learned_themes": {}}
                    return json.loads(content)
            except (json.JSONDecodeError, Exception):
                print("Warning: config.json corrupted. Resetting to defaults.")
                return {"last_board_bbox": None, "learned_themes": {}}
        return {"last_board_bbox": None, "learned_themes": {}}

    def save_config(self):
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f)

    def save_board_sample(self, image, bbox):
        self.config["last_board_bbox"] = bbox
        self.save_config()
        
        # Save board image for future training/reference
        x, y, w, h = bbox
        board_img = image[y:y+h, x:x+w]
        cv2.imwrite(os.path.join(self.data_dir, "boards", "last_board.png"), board_img)

    def save_piece_samples(self, board_img):
        """
        Slices the board and saves piece templates based on the starting position.
        """
        sq_size = board_img.shape[0] // 8
        
        # Mapping for starting position (White at bottom)
        # Rank 0 (Top): r, n, b, q, k, b, n, r
        # Rank 1: p, p, p, p, p, p, p, p
        # Rank 6: P, P, P, P, P, P, P, P
        # Rank 7: R, N, B, Q, K, B, N, R
        
        piece_map = {
            (0,0): "r", (0,1): "n", (0,2): "b", (0,3): "q", (0,4): "k", (0,5): "b", (0,6): "n", (0,7): "r",
            (1,0): "p", (1,1): "p", (1,2): "p", (1,3): "p", (1,4): "p", (1,5): "p", (1,6): "p", (1,7): "p",
            (6,0): "P", (6,1): "P", (6,2): "P", (6,3): "P", (6,4): "P", (6,5): "P", (6,6): "P", (6,7): "P",
            (7,0): "R", (7,1): "N", (7,2): "B", (7,3): "Q", (7,4): "K", (7,5): "B", (7,6): "N", (7,7): "R",
        }

        for (r, f), label in piece_map.items():
            sx, sy = f * sq_size, r * sq_size
            piece_img = board_img[sy:sy+sq_size, sx:sx+sq_size]
            sample_path = os.path.join(self.data_dir, "pieces", f"{label}.png")
            cv2.imwrite(sample_path, piece_img)
        
        # Also save an empty square sample
        empty_img = board_img[4*sq_size:5*sq_size, 4*sq_size:5*sq_size]
        cv2.imwrite(os.path.join(self.data_dir, "pieces", "empty.png"), empty_img)
