from anthropic import Anthropic
from dotenv import load_dotenv
import os

load_dotenv()

client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Test different model names
models_to_test = [
    "claude-3-5-sonnet-20241022",
    "claude-opus-4-1-20250805",
    "claude-3-5-sonnet-20250514",
    "claude-3-5-haiku-20241022",
]

for model in models_to_test:
    try:
        print(f"Testing {model}...", end=" ")
        response = client.messages.create(
            model=model,
            max_tokens=10,
            messages=[{"role": "user", "content": "Hi"}],
        )
        print("✓ SUCCESS")
        break
    except Exception as e:
        print(f"✗ Error: {str(e)[:80]}")
