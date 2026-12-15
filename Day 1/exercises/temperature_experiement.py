import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_client import LLMClient


llm = LLMClient("openai")
prompt = (
    "Suggest exactly one short, creative name for a savings account for students. "
    "Return only that single name. Do not give alternatives, a list, or an explanation."
)

for i in range (0,5):
    print (f"Iteration {i+1}:")
    answer = llm._chat(model="gpt-5.1", temperature=1, max_completion_tokens=30, messages=[{"role": "user", "content": prompt}])
    print (answer.choices[0].message.content)

for j in range (0,5):
    print (f"Iteration {j+1}:")
    answer = llm._chat(model="gpt-5.1", temperature=1, max_completion_tokens=30, messages=[{"role": "user", "content": prompt}])
    print (answer.choices[0].message.content)



