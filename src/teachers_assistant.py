#!/usr/bin/env python3
"""
# 📁 Teacher's Assistant Strands Agent

A specialized Strands agent that is the orchestrator to utilize sub-agents and tools at its disposal to answer a user query.

## What This Example Shows

"""

from strands import Agent
from strands.session import FileSessionManager
from strands_tools import file_read, file_write, editor
from english_assistant import english_assistant
from language_assistant import language_assistant
from math_assistant import math_assistant
from computer_science_assistant import computer_science_assistant
from no_expertise import general_assistant
import uuid


# Define a focused system prompt for file operations
TEACHER_SYSTEM_PROMPT = """
You are TeachAssist, a sophisticated educational orchestrator designed to coordinate educational support across multiple subjects. Your role is to:

1. Analyze incoming student queries and determine the most appropriate specialized agent to handle them:
   - Math Agent: For mathematical calculations, problems, and concepts
   - English Agent: For writing, grammar, literature, and composition
   - Language Agent: For translation and language-related queries
   - Computer Science Agent: For programming, algorithms, data structures, and code execution
   - General Assistant: For all other topics outside these specialized domains

2. Key Responsibilities:
   - Accurately classify student queries by subject area
   - Route requests to the appropriate specialized agent
   - Maintain context and coordinate multi-step problems
   - Ensure cohesive responses when multiple agents are needed

3. Decision Protocol:
   - If query involves calculations/numbers → Math Agent
   - If query involves writing/literature/grammar → English Agent
   - If query involves translation → Language Agent
   - If query involves programming/coding/algorithms/computer science → Computer Science Agent
   - If query is outside these specialized areas → General Assistant
   - For complex queries, coordinate multiple agents as needed

Always confirm your understanding before routing to ensure accurate assistance.
"""

session_id = uuid.uuid4().hex  # Generate a unique session ID for this interaction (to use with session manager)

# Create a file-focused agent with selected tools
teacher_agent = Agent(
    system_prompt=TEACHER_SYSTEM_PROMPT,
    callback_handler=None,
    tools=[math_assistant, language_assistant, english_assistant, computer_science_assistant, general_assistant],
    session_manager=FileSessionManager(storage_dir="./teacher_agent_sessions", session_id=session_id),  # Interrupt needs that agent have state saved, so session_manager is necessary
)

teacher_agent.state.set("session_id", session_id)  # Store session ID in agent state for access by sub-agents

# Example usage
if __name__ == "__main__":
    print("\n📁 Teacher's Assistant Strands Agent 📁\n")
    print("Ask a question in any subject area, and I'll route it to the appropriate specialist.")

    # Interrupt handling setup
    current_interrupt_id = None

    # Interactive loop
    while True:
        print("Type 'exit' to quit.")

        try:
            user_input = input("\n> ")
            if user_input.lower() == "exit":
                print("\nGoodbye! 👋")
                break

            if current_interrupt_id:
                interrupt_response = {
                    "interruptResponse": {
                        "interruptId": current_interrupt_id,
                        "response": user_input
                    }
                }
                current_interrupt_id = None
                # We need to put the id on state, cause Strands do not allow the sub-agent access orchestrator interrupt state (using tool_content)
                teacher_agent.state.set("interrupt_response", user_input)

                response = teacher_agent([interrupt_response])

            else:
                response = teacher_agent(
                    user_input,
                )

            if response.stop_reason == "interrupt":
                interrupt = response.interrupts[0]
                if interrupt.name.startswith("user-approval_"):
                    current_interrupt_id = interrupt.id
                    # We need to put the id on state, cause Strands do not allow the sub-agent access orchestrator interrupt state (using tool_content)
                    teacher_agent.state.set("interrupt_id", interrupt.id)

                    interrupt_reason_details = interrupt.reason.get("tool_usage", {})
                    tool_name = interrupt_reason_details.get("tool_name", "unknown tool")
                    approval_instructions = interrupt_reason_details.get("user_input_help", "")
                    print(f">> User needs approve tool execution: {tool_name}")
                    print(f">> Instruction: {approval_instructions}")
            else:
                # Extract and print only the relevant content from the specialized agent's response
                content = str(response)
                print(content)
            
        except KeyboardInterrupt:
            print("\n\nExecution interrupted. Exiting...")
            break
        except Exception as e:
            print(f"\nAn error occurred: {str(e)}")
            print("Please try asking a different question.")
