"""Run inside Hr-be: finds a working Haiku and Sonnet on your Portkey gateway and saves them to .env."""
import os, re
from pathlib import Path
from dotenv import load_dotenv
from portkey_ai import Portkey

load_dotenv(override=True)
client = Portkey(api_key=os.getenv("PORTKEY_API_KEY"),
                 base_url=os.getenv("PORTKEY_BASE_URL", "https://portkeygateway.perficient.com/v1"),
                 provider=os.getenv("PORTKEY_PROVIDER", "@aws-bedrock-use2"))

CANDIDATES = {
    "MODEL_FAST": ["us.anthropic.claude-haiku-4-5-20251001-v1:0", "us.anthropic.claude-haiku-5-5",
                   "global.anthropic.claude-haiku-4-5-20251001-v1:0"],
    "MODEL_SMART": ["us.anthropic.claude-sonnet-4-6", "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                    "us.anthropic.claude-sonnet-5-5", "us.anthropic.claude-sonnet-5"],
}

env = Path(".env")
text = env.read_text(encoding="utf-8")
for key, models in CANDIDATES.items():
    for model in models:
        try:
            client.chat.completions.create(model=model, max_tokens=20,
                                           messages=[{"role": "user", "content": "Say ok"}])
        except Exception as exc:
            print(f"FAIL  {model}\n      {str(exc)[:300]}")
            continue
        print(f"WORKS {model}")
        text = re.sub(rf"(?m)^{key}=.*$\n?", "", text).rstrip() + f"\n{key}={model}\n"
        break
    else:
        print(f"No working model found for {key}")
env.write_text(text, encoding="utf-8")