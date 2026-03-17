
# Using Interrupts Inside Sub-Agents with Strands Agents

The Interrupt mechanism in Strands Agents works across many scenarios (swarms, graphs, tools, etc.), as described in the [official documentation](https://strandsagents.com/docs/user-guide/concepts/interrupts). However, the **Agent-as-Tool** pattern (an orchestrator agent delegating to sub-agents) is not covered by the current Interrupt implementation.

This repository demonstrates how to propagate an Interrupt from a hook (`BeforeToolCall`) back to the orchestrator, using the official multi-agent example (`teacher_assistant`) as a starting point.

> **Note:** The original multi-agent teachers example can be found here: https://github.com/strands-agents/docs/tree/main/docs/examples/python/multi_agent_example


# Scenario

**Pattern:** Agent-as-Tool

```
caller -> orchestrator -> (use tool) sub-agent -> use some tool that needs approval -> caller approves/rejects -> orchestrator -> .. and so on ..
```

## Making Interrupts Work

### Session Manager

A session manager is required for agents that need to receive a response during the interrupt flow, as it controls the agent's state.

The original multi-agent teachers example does not use a session manager.

### Access to Interrupt ID and User Response

Because Strands Agents does not expose the interrupt state of its agents, nor does it provide any mechanism to control the interrupt cascade, this example implements manual tracking of the Interrupt ID and the user's response.

Below is the ideal flow that would be desirable as a native feature in Strands:

```
1 - Orchestrator -> uses tool (sub-agent) -> uses another tool -> hook raises an Interrupt -> sub-agent receives the Interrupt in its result --> This Interrupt has its own ID (1st)
2 - Sub-agent (as tool) raises another Interrupt to redirect the flow to the orchestrator --> This Interrupt has its own ID (2nd)
3 - Orchestrator receives the result with the Interrupt and sends a message to the user.
4 - User types a response.
5 - The main routine receives the response and calls the orchestrator again using a special InterruptResponse type, passing the ID of the 2nd Interrupt and the user's response string.
6 - Orchestrator resolves the 2nd Interrupt and calls the sub-agent again with the same query value (stored in the session manager).
7 - Sub-agent extracts information about the received Interrupt, resolves the 1st Interrupt, and calls the tool again with the user's response.
8 - The final tool continues its execution.
``` 

However, in the current version of Strands, the information about the 1st Interrupt is not recognized by the orchestrator. Therefore, the 1st Interrupt ID and the user's response must be stored manually in the orchestrator's state.

The modified files are `teachers_assistant.py` and `computer_science_assistant.py`.

> **Important:** This project requires Linux or WSL (Windows Subsystem for Linux). The Strands tools used by `computer_science_assistant.py` are not compatible with Windows.

# How to Run

Install dependencies:

```bash
uv sync
```

Run the orchestrator:

```bash
uv run python teachers_assistant.py
```
