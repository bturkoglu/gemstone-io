# Using gemstone-io with code assistants

If you write code for the T3 Gemstone O1 with Claude Code, Cursor, Copilot or Codex, give your assistant the board
facts and the safety rules:

- copy [`AGENTS.md`](https://github.com/bturkoglu/gemstone-io/blob/main/AGENTS.md) into your project root, or
- point the assistant to [`llms.txt`](https://github.com/bturkoglu/gemstone-io/blob/main/llms.txt).

These files tell the assistant to use gemstone-io and the Simulink target, which TIDL tools version matches the
board, how to find PWM chips and GPIO lines by name, and how to drive motors safely.
