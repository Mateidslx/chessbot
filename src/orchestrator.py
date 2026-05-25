import threading
import time
import random
import asyncio
import chess
from web_vision import WebVision
from engine import ChessEngine
from controller import ChessController
from brain import VBotBrain
from logger_config import get_logger
from memory import VBotMemory

class VBotOrchestrator:
    def __init__(self, ui):
        self.ui = ui
        self.log = get_logger("Orchestrator")
        self.web = WebVision()
        self.engine = ChessEngine(r"stockfish\stockfish\stockfish-windows-x86-64-avx2.exe")
        self.controller = ChessController()
        self.brain = VBotBrain(target_elo=2500, stealth_mode=True)
        self.memory = VBotMemory()

        self.is_running = False
        self._loop_task = None
        self.board = None
        self.side = None
        self.error_count = 0
        self.max_errors = 10
        self.hint_mode = False # If True, draw arrows instead of moving
        self.last_alert_time = 0
        self.unrecognized_change_counter = 0

    def alert_user(self, message="DRAW OPPONENT MOVE"):
        now = time.time()
        if now - self.last_alert_time > 5: # Limit alert frequency
            self.ui.play_alert_sound()
            self.ui.update_status_safe(f"ALERT: {message}", color="#ffcc00")
            self.ui.log_message_safe(f"Action required: {message}")
            self.last_alert_time = now

    def draw_hint(self, move):
        rect = self.web.get_board_rect()
        if not rect: return

        bx, by, bw, bh = rect['x'], rect['y'], rect['w'], rect['h']
        sq_size = bw / 8

        def get_coords(square):
            file = square % 8
            rank = 7 - (square // 8)
            if self.side == chess.BLACK:
                file = 7 - file
                rank = 7 - rank
            x = int(bx + file * sq_size + sq_size / 2)
            y = int(by + rank * sq_size + sq_size / 2)
            return (x, y + 125) 

        start_pos = get_coords(move.from_square)
        end_pos = get_coords(move.to_square)

        self.ui.update_status_safe(f"STATUS: HINT {move}", color="#ffcc00")
        self.controller.draw_arrow(start_pos, end_pos)

    def connect_to_browser(self):
        self.ui.update_status_safe("STATUS: CONNECTING...", color="yellow")
        if self.web.connect():
            self.ui.update_status_safe("STATUS: CONNECTED", color="#00ffcc")
            self.ui.log_message_safe("Attached to Chess.com successfully.")
            return True
        else:
            self.ui.update_status_safe("STATUS: ERROR", color="red")
            self.ui.log_message_safe("Connection failed. Check Chrome Debug mode.")
            return False

    def start(self):
        """
        Starts the bot with optimized parallel initialization.
        """
        if self.is_running:
            return

        self.log.info("Initiating fast startup...")
        
        # 1. Start engine in a separate thread immediately
        threading.Thread(target=self.engine.start, daemon=True).start()
        
        # 2. Connect to browser if not already connected
        if not self.web.driver:
            if not self.connect_to_browser():
                return
        else:
            self.ui.update_status_safe("STATUS: CONNECTED", color="#00ffcc")

        # 3. Reset state
        self.board = None
        self.side = None
        self.is_running = True
        self.error_count = 0
        
        # 4. Start the main loop
        threading.Thread(target=self.run_async_loop, daemon=True).start()

    def stop(self):
        self.log.info("Stopping bot orchestrator...")
        self.is_running = False
        self.engine.stop()
        self.ui.update_status_safe("STATUS: STOPPED", color="#ff4d4d")

    def run_async_loop(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(self.main_loop())

    def execute_move(self, move):
        rect = self.web.get_board_rect()
        if not rect: return

        bx, by, bw, bh = rect['x'], rect['y'], rect['w'], rect['h']
        sq_size = bw / 8

        def get_coords(square):
            file = square % 8
            rank = 7 - (square // 8)
            if self.side == chess.BLACK:
                file = 7 - file
                rank = 7 - rank
            x = int(bx + file * sq_size + sq_size / 2)
            y = int(by + rank * sq_size + sq_size / 2)
            return (x, y + 125) 

        start_pos = get_coords(move.from_square)
        end_pos = get_coords(move.to_square)

        self.ui.update_status_safe(f"STATUS: MOVING {move}", color="#00ffcc")
        self.controller.human_move(start_pos, end_pos)
        
        if move.promotion:
            if self.web.select_promotion_piece(chess.piece_symbol(move.promotion)):
                self.log.info(f"Promoted to {chess.piece_name(move.promotion)}")
            else:
                self.log.error("Failed to click promotion menu.")

    async def main_loop(self):
        while self.is_running:
            try:
                await self.tick()
            except Exception as e:
                self.alert_user(f"ERROR: {str(e)[:20]}")
                self.log.exception(f"Unhandled exception: {e}")
                self.error_count += 1
                if self.error_count > self.max_errors:
                    self.ui.update_status_safe("CRITICAL ERROR", color="red")
                    self.stop()
                await asyncio.sleep(1)

    async def tick(self):
        # 1. INITIALIZATION / RE-SYNC
        if self.board is None:
            self.ui.update_status_safe("STATUS: SYNCING...", color="yellow")
            current_board_fen = self.web.get_stable_fen(attempts=3, interval=0.1)
            if not current_board_fen:
                await asyncio.sleep(0.5)
                return

            self.side = self.web.get_orientation()
            active_turn = self.web.get_active_turn()
            
            # Use active turn from UI to determine board turn
            turn_char = 'w' if active_turn == chess.WHITE else 'b'
            if active_turn is None:
                 turn_char = 'w' if self.side == chess.WHITE else 'b'
            
            # Better Castling Rights Handling: If we re-sync, we assume rights are still there
            # unless the pieces are clearly moved. python-chess handles this if we provide a full FEN.
            # For now, we use a heuristic or just keep the default if it's the start.
            full_fen = current_board_fen + f" {turn_char} KQkq - 0 1"
            self.board = chess.Board(full_fen)
            
            opp_elo = self.web.get_opponent_elo()
            if opp_elo: self.brain.opponent_elo = opp_elo
            
            side_name = "WHITE" if self.side == chess.WHITE else "BLACK"
            self.ui.log_message_safe(f"Sync Successful. You are {side_name}.")
            self.web.update_last_img()
            self.unrecognized_change_counter = 0
            return

        # 2. High-speed visual check
        changed_info = self.web.get_changed_squares()
        
        # 3. Fast Move Detection (Vision & Highlights)
        detected_move = None
        
        # Priority 1: Check Highlights (Most reliable for position)
        highlighted_sqs = self.web.get_last_move_from_highlights()
        if highlighted_sqs:
            for move in self.board.legal_moves:
                if chess.square_name(move.from_square) in highlighted_sqs and \
                   chess.square_name(move.to_square) in highlighted_sqs:
                    detected_move = move
                    break

        # Priority 2: Vision Squares (Backup)
        if not detected_move and len(changed_info) >= 2:
            changed_sq_indices = [sq for sq, ratio in changed_info if ratio > 0.08]
            if 2 <= len(changed_sq_indices) <= 4:
                for move in self.board.legal_moves:
                    if move.from_square in changed_sq_indices and move.to_square in changed_sq_indices:
                        detected_move = move
                        break

        # 4. Fallback to FEN if vision failed or we are waiting for opponent
        if not detected_move and (changed_info or self.board.turn != self.side):
            # Check for MANUAL ARROW correction from user
            arrow = self.web.detect_manual_arrow()
            if arrow:
                sq1, sq2 = arrow
                for move in self.board.legal_moves:
                    if (move.from_square == sq1 and move.to_square == sq2) or \
                       (move.from_square == sq2 and move.to_square == sq1):
                        detected_move = move
                        self.ui.log_message_safe(f"Manual Override: {move}")
                        break

            if not detected_move:
                current_board_fen = self.web.get_stable_fen(attempts=1, interval=0.01)
                if current_board_fen and self.board.board_fen() != current_board_fen:
                    found_fen_move = False
                    for move in self.board.legal_moves:
                        self.board.push(move)
                        if self.board.board_fen() == current_board_fen:
                            self.ui.log_message_safe(f"Detected (FEN): {move}")
                            found_fen_move = True
                            self.web.update_last_img()
                            self.unrecognized_change_counter = 0 # RESET HERE
                            break
                        self.board.pop()
                    
                    if not found_fen_move:
                        # Full re-sync if move not found
                        self.log.warning("Position mismatch detected. Forcing full re-sync.")
                        self.board = None
                        return
                    else:
                        detected_move = None

        if detected_move:
            self.unrecognized_change_counter = 0
            try:
                self.board.push(detected_move)
                self.ui.log_message_safe(f"Detected: {detected_move}")
                self.web.update_last_img()
            except Exception as e:
                self.log.error(f"Failed to push detected move {detected_move}: {e}")
                self.board = None

        elif changed_info:
            # Only count as 'unrecognized' if it looks like a real move (2+ squares)
            # Single square changes are often just mouse hovers or UI noise
            if len(changed_info) >= 2:
                self.unrecognized_change_counter += 1
            else:
                # If it's just minor flicker, we reset the visual reference 
                # occasionally to 'wash it out'
                if self.unrecognized_change_counter % 10 == 0:
                    self.web.update_last_img()
            
            # Increase threshold to 60 (approx 6 seconds of persistent multi-square change)
            if self.unrecognized_change_counter > 60:
                self.alert_user("STUCK: DRAW MOVE")
                # Also try a soft re-sync
                current_board_fen = self.web.get_stable_fen(attempts=1, interval=0.01)
                if current_board_fen and self.board.board_fen() != current_board_fen:
                     self.board = None 
                else:
                    # If FEN is same, the change might be a persistent highlight or hover
                    # Reset visual reference to try and clear it
                    self.web.update_last_img()
                    self.unrecognized_change_counter = 0

        # 5. UI Turn Sync & Alert Logic
        active_turn_ui = self.web.get_active_turn()
        if active_turn_ui is not None:
            if active_turn_ui == self.side and self.board.turn != self.side:
                 # It's our turn on UI but NOT on our board
                 self.alert_user("TURN MISMATCH: DRAW MOVE")
                 self.log.warning("UI turn mismatch, waiting for user correction or re-sync.")
                 await asyncio.sleep(1.0)
                 self.board = None
                 return

        # 6. BOT TURN EXECUTION
        if self.board.turn == self.side:
            # Re-verify turn with UI before moving to avoid "ghost moves"
            if active_turn_ui is not None and active_turn_ui != self.side:
                self.log.debug("Skipping move: UI says it's still opponent turn.")
                await asyncio.sleep(0.1)
                return

            # Analysis and move selection
            board_copy = self.board.copy()
            analysis_task = asyncio.to_thread(self.engine.get_analysis, board_copy, num_moves=3)
            
            think_time = self.brain.get_thinking_time(self.board, self.board.fullmove_number)
            self.ui.update_status_safe(f"STATUS: {'THINKING' if not self.hint_mode else 'ANALYZING'} ({think_time:.1f}s)", color="#00ffcc")
            
            await asyncio.sleep(think_time)
            analysis = await analysis_task
            best_move = self.brain.select_move(analysis, self.board)
            
            if best_move:
                # DOUBLE CHECK legality before executing
                if best_move in self.board.legal_moves:
                    if self.hint_mode:
                        self.draw_hint(best_move)
                        await asyncio.sleep(2.0)
                    else:
                        self.execute_move(best_move)
                        self.board.push(best_move)
                        self.ui.log_message_safe(f"V-Bot: {best_move}")
                        await asyncio.sleep(0.5)
                        self.web.update_last_img()
                else:
                    self.log.error(f"ENGINE GENERATED ILLEGAL MOVE: {best_move}. FORCING SYNC.")
                    self.board = None
        else:
            self.ui.update_status_safe("STATUS: OPPONENT TURN", color="#ffffff")
            await asyncio.sleep(0.1)


if __name__ == "__main__":
    pass
