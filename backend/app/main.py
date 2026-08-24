from langgraph.prebuilt import create_react_agent

from app.config import MODEL_BASE_URL, MODEL_NAME, MODEL_PROVIDER
from app.models.registry import ModelRegistry
from app.tools.calculator import calculator


model = ModelRegistry.get_model()

agent = create_react_agent(
    model=model,
    tools=[calculator],
)

print("=== MODEL CONFIGURATION ===")
print(f"Provider: {MODEL_PROVIDER}")
print(f"Model: {MODEL_NAME}")
print(f"URL: {MODEL_BASE_URL}")

print("\n=== STARTING AGENT TEST ===")

response = agent.invoke({
    "messages": [
        (
            "user",
            "Use the calculator tool to calculate 125 * 16. "
            "Do not calculate it yourself."
        )
    ]
})

print("\n=== MESSAGE TRACE ===")

for i, message in enumerate(response["messages"]):
    print(f"\n--- Message {i} ---")
    print(f"Type: {type(message).__name__}")
    print(f"Content: {message.content}")

    if hasattr(message, "tool_calls") and message.tool_calls:
        print(f"Tool calls: {message.tool_calls}")

    if hasattr(message, "name") and message.name:
        print(f"Tool name: {message.name}")

print("\n=== END ===")
