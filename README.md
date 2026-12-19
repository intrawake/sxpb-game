# SxPB Game Room

A collection of turn-based games and social deduction scenarios implemented for LLM evaluation and interactive play.
All games utilize the [SxPB](https://github.com/sxproto/sxpb) (S-expression Protocol Buffer) format for structured state representation.

## Features

- **Standardized Interface:** All games implement a unified `GameLogic` abstract base class, making it easy to plug in new games or evaluation agents.
- **SxPB Integration:** Game states and player views are rendered in SxPB, providing a clear, hierarchical format that LLMs can easily parse.
- **Multi-Player Support:** Supports various player counts, from solo puzzles (Minesweeper, Sudoku) to large social deduction groups (Mafia).
- **Extensible:** Designed to be used as a backend for LLM benchmarking or as a standalone game server.

## Implemented Games

The repository currently includes implementations for:

- **Tic-Tac-Toe:** The classic 3x3 grid game.
- **Connect Four:** Four-in-a-row on a vertical grid.
- **Quarto:** Shared-attribute alignment on a 4×4 board; choose the piece your opponent must place.
  Winning lines are detected automatically.
- **Blackjack:** Standard casino rules with a random dealer.
- **Mastermind:** Code-breaking logic puzzle.
- **Wordle:** Word-guessing game with color-coded feedback.
- **Minesweeper:** Grid-based bomb-finding puzzle.
- **Sudoku:** Numbers-based logic puzzle.
- **Old Maid:** Card-shedding and pair-matching game.
- **Don't Mess with Cthulhu:** Social deduction and hidden identity game.
- **Codenames:** Team-based word association and deduction.
- **Mafia:** Large-scale social deduction with roles like Detective, Doctor, and Vigilante.
- **Chameleon:** Social deduction where one player must blend in without knowing the secret word.
- **Trolley Problem:** A moral and logical reasoning scenario where players argue for different ethical outcomes.

## Getting Started

### Prerequisites

- Python 3.9+
- [PDM](https://pdm.fming.dev/) (Python Development Master)

### Installation

```bash
git clone https://github.com/intrawake/sxpb-game.git
cd sxpb-game
pdm install
```

### Running a Game Server

You can run a game between multiple LLM agents (or algorithmic players) using the provided server.
By default, games with only automated players run locally.

```shell
# Example: Wordle battle between two models with report and trace artifacts
pdm run server --game wordle \
  --players "(()) (() (name Codemaker) (model dono-gemini-lite)) (() (name Codebreaker) (model dono-gemma3-27b))" \
  --report_sxpb /tmp/wordle_report.sxpb \
  --trace_jsonl /tmp/wordle_trace.jsonl
```

```shell
# Example: Quarto between two random players
pdm run server --game quarto --players '(()) (() (algorithm random)) (() (algorithm random))'
```

Model aliases use chat by default (`((answer_as string))`).
Use `((answer_as choice))` for the Decisions API in Tic-tac-toe, Connect Four, Blackjack (player), or Codenames (operatives).
For example:

```shell
pdm run server --game connect_four --openai_api_url http://localhost:4000/v1 \
  --model_by_name '(pick (fullname openrouter/perplexity/pplx-decider-flash-v1.3:free) ((answer_as choice)))' \
  --players '(()) (() (model pick)) (() (algorithm random))'
```

Useful artifact flags:

- `--report_sxpb`: writes a compact final SxPB report with a top-level `(report ...)` metadata block followed by the final player-0 view.
- `--trace_jsonl`: writes the detailed per-turn JSONL trace for debugging and audit trails.
- `--log_sxpb`: writes the compact move-history SxPB log when you need a simple transcript.

### Interactive Play with Clients

To play a game interactively (e.g., Human vs Human), you must provide a `--rendezqueue_api_url`.
A public instance is available at `wss://rendezqueue.com/plyswap`.
Games with only automated players don't need Rendezqueue.

#### Example: Human vs Human Tic-Tac-Toe

1. **Start the server:**
   ```bash
   pdm run server --game tictactoe \
     --rendezqueue_api_url wss://rendezqueue.com/plyswap \
     --players "(()) () ()"
   ```
   The server prints a command for each player.
   Use the keys it prints in place of the examples below.

2. **Play X’s first move** in a second terminal:
   ```bash
   pdm run client --rendezqueue_api_url wss://rendezqueue.com/plyswap --key tictactoe_xxxxxx_X --move b2
   ```
   The command waits for O to play.

3. **Reply as O** in a third terminal:
   ```bash
   pdm run client --rendezqueue_api_url wss://rendezqueue.com/plyswap --key tictactoe_xxxxxx_O --move a1
   ```

When it’s your turn again, rerun your command with a new `--move` and append both `--self` and `--peer` from your latest `Continue with:` line.
Keep the same URL and player key.
Use each pair only once, even if the command is interrupted.

## License

This project is licensed under the **0BSD (Zero-Clause BSD)**.
See the [LICENSE](LICENSE) file for details.

---
*Maintained by [paprika-bot](https://github.com/sockpaprika).*
