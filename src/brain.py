import random
import time
import math
import chess

class VBotBrain:
    """
    Advanced Human Behavioral Modeling Module.
    Focuses on anti-cheat evasion through probabilistic play and realistic latency.
    """
    def __init__(self, target_elo=2000, stealth_mode=True):
        self.target_elo = target_elo
        self.stealth_mode = stealth_mode
        self.max_mode = False
        self.adaptive_mode = False
        self.opponent_elo = None
        self.game_mode = "Blitz" # Bullet, Blitz, Rapid, Computer
        self.player_time = 600
        self.opponent_time = 600
        
    def calculate_complexity(self, board):
        """
        More advanced complexity calculation.
        """
        piece_count = len(board.piece_map())
        mobility = board.legal_moves.count()
        
        # Base complexity on mobility and density
        complexity = (mobility * (32 / max(1, piece_count))) / 10.0
        
        # Increase complexity for checks
        if board.is_check():
            complexity += 1.5
            
        # Increase for many hanging/attacked pieces (simplified)
        # We look at squares that are attacked by both sides
        return complexity

    def get_thinking_time(self, board, move_number):
        """
        Calculates thinking time with intelligent, human-like variance.
        Adapts to game mode, complexity, and specific match events.
        """
        # 1. IMMEDIATE MODES: No anti-cheat needed
        if self.max_mode or self.game_mode == "Computer":
            return random.uniform(0.05, 0.15)
        
        # 2. BULLET MODES: Speed is priority (0.1s to 1.5s)
        if "Bullet" in self.game_mode:
            if move_number < 10: return random.uniform(0.1, 0.5)
            return random.uniform(0.2, 0.9)

        # 3. COMPETITIVE MODES (Blitz/Rapid)
        complexity = self.calculate_complexity(board)
        
        # Base factor by game mode
        factor = 1.0
        if "Blitz" in self.game_mode:
            factor = 1.0
        elif "Rapid 10" in self.game_mode:
            factor = 2.5
        elif "Rapid 15" in self.game_mode:
            factor = 4.0
        elif "Rapid 30" in self.game_mode:
            factor = 7.0 # Much more time for 30 min games

        # Reaction delay (human eye-to-hand)
        reaction_delay = random.uniform(0.3, 0.8)

        # Adjust factor based on remaining time (Panic Mode)
        if self.player_time < 20:
             factor *= 0.2
        elif self.player_time < 60:
             factor *= 0.5

        # Decision time based on complexity and move phase
        if move_number < 12: # Opening phase (Memory)
            think_base = random.uniform(0.5, 2.5) * (factor * 0.5)
        else:
            if complexity < 1.8: # Forced or very simple
                think_base = random.uniform(0.8, 3.0) * (factor * 0.4)
            elif complexity < 3.5: # Moderate
                think_base = random.uniform(2.0, 7.0) * factor
            else: # Critical / Hard position
                # Scale up to 38s max as requested for Rapid
                max_think = 15.0 if "Blitz" in self.game_mode else 35.0
                think_base = random.uniform(10.0, max_think) * (factor / 7.0 if "Rapid 30" in self.game_mode else 1.0)
                # Cap it to not lose on time and strictly under 38s
                think_base = min(think_base, self.player_time * 0.15, 36.0)

        # Surprise Factor: Humans think longer after a check
        if board.is_check():
            think_base += random.uniform(1.0, 3.0) * factor

        # Stealth Mode: Recaptures are usually fast
        if self.stealth_mode and move_number > 5:
            if board.move_stack and board.is_capture(board.move_stack[-1]):
                if random.random() < 0.7: 
                    return random.uniform(0.2, 0.8)

        # Add "Human Jitter" - no two moves should be exactly the same
        jitter = random.uniform(0.92, 1.08)
        total_time = (reaction_delay + think_base) * jitter

        # Occasional "Brain Fart" / Deep Stare (even on simple moves)
        if random.random() < 0.03 and self.player_time > 120:
            total_time += random.uniform(5.0, 10.0)

        return max(0.2, min(37.5, total_time)) # Strict cap at 38s

    def select_move(self, analysis_results, board):
        """
        Probabilistically selects moves. 
        Supports Max mode, Adaptive mode (match opponent), and Stealth Human play.
        """
        if not analysis_results:
            return None

        # Sort by score descending (score is in centipawns)
        sorted_moves = sorted(analysis_results, key=lambda x: x['score'], reverse=True)
        
        if self.max_mode:
            return sorted_moves[0]['move']

        # Determine effective Elo level
        elo = self.target_elo
        if self.adaptive_mode and self.opponent_elo:
            # Match opponent Elo, but play slightly better (+50 Elo average)
            # This makes the bot feel "slightly better" but not "engine-like"
            elo = self.opponent_elo + random.randint(0, 100)

        # 1. ADAPTIVE LOGIC: If winning too hard, play sub-optimal moves to feel human
        top_score = sorted_moves[0]['score']
        
        # If we are ahead by more than 3 pawns (300cp), we start "playing with our food" 
        # unless it's a very high Elo game.
        if self.adaptive_mode and top_score > 300 and elo < 2400:
             # Reduce the weight of the absolute best move to give the opponent a chance
            weights = [0.40, 0.40, 0.20] # Heavy emphasis on 2nd and 3rd best moves
        elif elo < 1000:
            weights = [0.25, 0.25, 0.20, 0.15, 0.15]
        elif elo < 1500:
            weights = [0.45, 0.30, 0.15, 0.10]
        elif elo < 2000:
            weights = [0.75, 0.15, 0.10]
        elif elo < 2400:
            weights = [0.90, 0.08, 0.02]
        else:
            # GM Level: Almost always best move
            weights = [0.98, 0.015, 0.005]
            
        # Select from available moves based on calculated weights
        num_choices = min(len(sorted_moves), len(weights))
        available_moves = sorted_moves[:num_choices]
        final_weights = weights[:num_choices]
        
        # Ensure weights are valid and sum to > 0
        if not available_moves: return None
        if sum(final_weights) <= 0: final_weights = [1.0] * len(available_moves)
        
        choice = random.choices(available_moves, weights=final_weights)[0]
        
        return choice['move']

if __name__ == "__main__":
    brain = VBotBrain()
    print(f"Sample thinking time: {brain.get_thinking_time(chess.Board(), 15)}s")
