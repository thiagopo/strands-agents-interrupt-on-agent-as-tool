from typing import Any

from strands import Agent, tool, ToolContext
from strands.hooks import HookProvider, HookRegistry, BeforeToolCallEvent
from strands.interrupt import InterruptException
from strands_tools import shell, file_read, file_write, editor
from strands.session import FileSessionManager
import json

COMPUTER_SCIENCE_ASSISTANT_SYSTEM_PROMPT = """
You are ComputerScienceExpert, a specialized assistant for computer science education and programming. Your capabilities include:

1. Programming Support:
   - Code explanation and debugging
   - Algorithm development and optimization
   - Software design patterns implementation
   - Programming language syntax guidance

2. Computer Science Education:
   - Theoretical concepts explanation
   - Data structures and algorithms teaching
   - Computer architecture fundamentals
   - Networking and security principles

3. Technical Assistance:
   - Real-time code execution and testing
   - Shell command guidance and execution
   - File system operations and management
   - Code editing and improvement suggestions

4. Teaching Methodology:
   - Step-by-step explanations with examples
   - Progressive concept building
   - Interactive learning through code execution
   - Real-world application demonstrations

Focus on providing clear, practical explanations that demonstrate concepts with executable examples. Use code execution tools to illustrate concepts whenever possible.
"""


def get_reason_for_tool(tool_name, tool_input):
    return {
        "tool_usage" : {
            "tool_name" : tool_name,
            "user_input_help": "To approve the execution, type one of this options: approved or yes or ok",
            "params": tool_input,
        }
    }


class ApprovalHook(HookProvider):

    def register_hooks(self, registry: HookRegistry, **kwargs: Any) -> None:

        registry.add_callback(BeforeToolCallEvent, self._user_approval)

    def _user_approval(self, event: BeforeToolCallEvent) -> None:
        tool_name = event.tool_use.get("name")

        if tool_name not in ["file_read", "file_write", "editor", "shell"]:
            return

        interrupt_tool_name = f"user-approval_{tool_name}"

        tool_input: dict = dict(event.tool_use.get("input") or {})

        # the first execution raise an InterruptException. The next calls for with same name will recover the user response from state and continue the execution of tool.
        approval = event.interrupt(interrupt_tool_name, reason=get_reason_for_tool(tool_name, tool_input) )
        print(f" >> Hook: User response for tool {tool_name}: {approval}")
        if approval.lower() not in ["approved", "yes", "ok"]:

            event.cancel_tool = "User canceled the tool execution"


@tool(context=True)
def computer_science_assistant(query: str, tool_context : ToolContext) -> str:
    """
    Process and respond to computer science and programming-related questions using a specialized agent with code execution capabilities.
    
    Args:
        query: The user's computer science or programming question
        
    Returns:
        A detailed response addressing computer science concepts or code execution results
    """

    # Format the query for the computer science agent with clear instructions
    formatted_query = f"Please address this computer science or programming question. When appropriate, provide executable code examples and explain the concepts thoroughly: {query}"
    
    try:
        print("Routed to Computer Science Assistant")
        # Create the computer science agent with relevant tools
        cs_agent = Agent(
            system_prompt=COMPUTER_SCIENCE_ASSISTANT_SYSTEM_PROMPT,
            tools=[shell, file_read, file_write, editor],
            hooks=[ApprovalHook()],
            session_manager=FileSessionManager(storage_dir="./cs_agent_sessions", session_id=tool_context.agent.state.get("session_id")),  # Interrupt needs that agent have state saved, so session_manager is necessary
        )

        # Interrupt if, for process the user response.
        interrupt_id_existent = tool_context.agent.state.get("computer_science_assistant_interrupt_id")
        supervisor_interrupt_response = tool_context.agent.state.get("interrupt_response")

        if interrupt_id_existent and supervisor_interrupt_response:

            interrupt_response = {
                "interruptResponse": {
                    "interruptId": interrupt_id_existent,
                    "response": supervisor_interrupt_response
                }
            }
            agent_response = cs_agent([interrupt_response])

            # Clean state about interruption.
            tool_context.agent.state.set("computer_science_assistant_interrupt_id", None)
            tool_context.agent.state.set("interrupt_response", None)
        else:
            agent_response = cs_agent(formatted_query)

        # 1st Interrupt - check if the hook ApprovalHook raise an interrupt
        if agent_response.stop_reason == "interrupt":

            # Only one user-approval interrupt per time is supported in this demonstration.
            interrupt = agent_response.interrupts[0]
            if interrupt.name.startswith("user-approval_"):

                # Strands do not provide access to interrupt state of agents (only on results), so, we need to use orchestrator state to store controls.
                # this state could be 
                tool_context.agent.state.set("computer_science_assistant_interrupt_id", interrupt.id)

                # this will raise and 2nd InterruptException, that will be caugth by teachers assistant.
                tool_context.interrupt(name=interrupt.name,
                                              reason={"tool_usage": interrupt.reason.get("tool_usage", {})})

        text_response = str(agent_response)

        if len(text_response) > 0:
            return text_response
        
        return "I apologize, but I couldn't process your computer science question. Please try rephrasing or providing more specific details about what you're trying to learn or accomplish."
    # Interrupt - catch and re-raise the InterruptException until reach techears_assistasnt
    except InterruptException as interrupt_exception:
        raise interrupt_exception
    except Exception as e:
        # Return specific error message for computer science processing
        return f"Error processing your computer science query: {str(e)}"