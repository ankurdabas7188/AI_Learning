import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from llm_client import LLMClient

"""
This has the funtionality of storing the previous conversation in the form of messages,
which are passed in every subsequent LLM call, which increases the context window and also
increases the cost of every input token

"""
llm = LLMClient("openai")
answer = llm._chat(model="gpt-5.1",messages=[{"role": "user", "content": "My name is Ankur"}])
print (answer.choices[0].message.content)
print (answer.model)

print ("-------------")

second_answer = llm._chat(model="gpt-5.1", messages=[{"role": "user", "content": "What is my name ?"}])
print (second_answer.choices[0].message.content)
print (second_answer.model)



