import subprocess
import chess
import chess.engine
import chess.polyglot
import os

class ChessEngine:
    def __init__(self, executable_path, book_path=None):
        self.executable_path = executable_path
        self.book_path = book_path
        self.engine = None
        self.depth = 15

    def start(self):
        try:
            if self.engine:
                try: self.engine.quit()
                except: pass
            self.engine = chess.engine.SimpleEngine.popen_uci(self.executable_path)
            return True
        except Exception as e:
            print(f"Error starting engine: {e}")
            return False

    def stop(self):
        if self.engine:
            try:
                self.engine.quit()
            except:
                pass
            self.engine = None

    def is_alive(self):
        # In python-chess, we check if the transport is still active
        try:
            if self.engine and self.engine.transport and self.engine.transport.get_returncode() is None:
                return True
        except:
            pass
        return False

    def ensure_alive(self):
        if not self.is_alive():
            print("Engine process missing or terminated. Restarting...")
            return self.start()
        return True

    def get_book_move(self, board):
        if self.book_path and os.path.exists(self.book_path):
            try:
                with chess.polyglot.open_reader(self.book_path) as reader:
                    entry = reader.find(board)
                    return entry.move
            except Exception:
                return None
        return None

    def get_analysis(self, board, num_moves=3):
        if not self.ensure_alive():
            return []
        
        try:
            # Check book first
            book_move = self.get_book_move(board)
            if book_move:
                return [{'move': book_move, 'score': 0, 'is_book': True}]

            info = self.engine.analyse(board, chess.engine.Limit(depth=self.depth), multipv=num_moves)
            
            results = []
            for entry in info:
                # Basic protection for PV access
                pv = entry.get("pv")
                if pv:
                    results.append({
                        'move': pv[0],
                        'score': entry.get("score").relative.score(mate_score=10000),
                        'is_book': False
                    })
            return results
        except (chess.engine.EngineTerminatedError, Exception) as e:
            print(f"Analysis error (attempting restart): {e}")
            self.start()
            return []

    def get_best_move(self, board):
        res = self.get_analysis(board, num_moves=1)
        return res[0]['move'] if res else None

    def set_depth(self, depth):
        self.depth = depth

if __name__ == "__main__":
    path = r"stockfish\stockfish\stockfish-windows-x86-64-avx2.exe"
    if os.path.exists(path):
        eng = ChessEngine(path)
        if eng.start():
            print("Engine started successfully.")
            move = eng.get_best_move(chess.Board())
            print(f"Best move: {move}")
            eng.stop()
        else:
            print("Failed to start engine.")
    else:
        print(f"Engine not found at {path}")
