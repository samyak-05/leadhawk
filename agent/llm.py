import os
import json
import time
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ MODEL")

SYSTEM_PROMPT = (
    "You are a careful research assistant. Reply only in valid JSON."
    "Never invent names, numbers, emails or URLs."
    "If simething is not in the given text, use null"
)

def ask_llm(prompt, system = SYSTEM_PROMPT):
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model = MODEL,
                messages = [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt}
                ],
                response_format= {"type" : "json_object"},
                temperature = 0.0,
            )

            text = response.choices[0].message.content
            return json.loads(text)

        except json.JSONDecodeError:
            print(f"LLM returned invalid JSON. Attempt {attempt + 1}/3. Retrying...")

        except Exception as e:
            print(f"Error: {e}. Attempt {attempt + 1}/3. Retrying...")

        wait = 5 * (2 ** attempt)
        print(f"Retrying in {wait} seconds...")
        time.sleep(wait)

    print("LLM failed to return valid JSON after 3 attempts.")
    return None