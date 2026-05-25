# Design Document: V-Bot (Chess Automation)

## 1. Overview
V-Bot is an automated chess player that captures the screen, identifies the board state using computer vision, analyzes the best move via the Stockfish engine, and executes the move using simulated mouse input.

## 2. Architecture

### 2.1 Vision Module (`vision.py`)
- **Screen Capture:** Uses `mss` for high-performance screenshots.
- **Board Localization:** Uses `OpenCV` (Hough Line Transform) to find the chessboard grid.
- **Piece Detection:** Initially uses template matching for specific themes (Lichess/Chess.com). Can be upgraded to a CNN (YOLOv8) for broader support.
- **State Extraction:** Converts the visual board into a FEN (Forsyth-Edwards Notation) string.

### 2.2 Engine Module (`engine.py`)
- **Engine:** Integrated with `stockfish-windows-x86-64-avx2.exe`.
- **Communication:** Uses the UCI protocol via the `python-chess` library.
- **Analysis:** Provides the best move and evaluation for a given FEN.

### 2.3 Controller Module (`controller.py`)
- **Input Simulation:** Uses `PyAutoGUI` for mouse movements and clicks.
- **Coordinate Mapping:** Translates algebraic notation (e.g., "e2e4") to screen coordinates based on the detected board position.
- **Humanization:** Implements variable speeds and non-linear paths to mimic human movement.

### 2.4 Main Orchestrator (`main.py`)
- Coordinates the lifecycle: `Capture -> Detect -> Analyze -> Move`.
- Handles game state persistence and turn detection.

### 2.5 Interface Module (`ui.py`)
- **Control Panel:** Provides Start/Stop buttons for the bot.
- **Parameter Adjustment:** sliders or inputs for engine depth, move delay, and humanization levels.
- **Status Display:** Shows current FEN, engine evaluation, and bot status (Waiting for opponent, Thinking, Moving).

## 3. Technology Stack
- **Language:** Python 3.10+
- **Core Libraries:** `opencv-python`, `mss`, `python-chess`, `pyautogui`, `numpy`.
- **GUI:** `customtkinter` (for a modern UI).
- **Engine:** Stockfish 16.1 (AVX2).

## 4. Implementation Plan

### Phase 1: Foundation & UI
- Setup project structure and virtual environment.
- Create a basic control interface using `customtkinter`.
- Verify Stockfish executable functionality.

### Phase 2: Vision & Detection
- Implement board detection script.
- Create a calibration tool integrated into the UI.
- Develop piece detection for Chess.com standard themes.

### Phase 3: Logic & Strategy
- Integrate `python-chess`.
- Connect to Stockfish and implement analysis loop.
- Add real-time status updates to the UI.

### Phase 4: Automation
- Implement screen-to-square mapping.
- Develop move execution logic with adjustable delays.

### Phase 5: Verification & Humanization
- Test against live games on Chess.com (Bot account recommended).
- Refine humanization parameters via the UI.

## 5. Safety & Compliance
- **Warning:** Using this bot on competitive platforms (Chess.com, Lichess) with a human account is a violation of their Terms of Service and will result in a ban. 
- **Recommendation:** Use a dedicated "Bot" account on Lichess for testing.

---
**Do you approve this design?**
