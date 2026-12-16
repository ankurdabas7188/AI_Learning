import json, logging, os, random, time
from typing import Callable, Literal, Optional
from openai import (OpenAI, APIConnectionError, APITimeoutError,InternalServerError, RateLimitError)
from pydantic import BaseModel, ValidationError
from dotenv import load_dotenv


load_dotenv()

client = OpenAI()

# Logging setup
log = logging.getLogger("llm")
logging.basicConfig(level=logging.INFO)


PROVIDERS = {
"openai": {"base_url": None, "api_key": os.getenv("OPENAI_API_KEY"), "model": os.getenv("OPENAI_MODEL", "gpt-5.1")}
# "onprem": {"base_url": os.getenv("ONPREM_URL","http://localhost:11434/v1"), "api_key": "not-needed", "model": os.getenv("ONPREM_MODEL", "llama3.1:8b")},
}

PRICES = {"gpt-5.1": (0.15, 0.60)}

RETRYABLE = (RateLimitError, APIConnectionError, APITimeoutError, InternalServerError)

"""
####### SAMPLE CODE #######

user_query = input ("Ask your query : ")

message_history = [
    {"role": "user", "content": user_query}
    ]

response = client.chat.completions.create(
        model="gpt-6.2-astra",
        messages=message_history      
    )

print (response.model)    

"""

class LLMClient:

    # ------- Initialization --------
    def __init__(self, provider="openai", max_retries=4, timeout=30,daily_budget_usd=2.0):
        cfg = PROVIDERS[provider]
        self.provider, self.model = provider, cfg["model"]
        # max_retries=0 here: we do our own retries so we can log them
        self.client = OpenAI(base_url=cfg["base_url"], api_key=cfg["api_key"], timeout=timeout, max_retries=0)
        self.max_retries = max_retries
        self.daily_budget = daily_budget_usd
        self.spent = 0.0
        self.messages = [{"role": "system", "content": "You are a helpful AI assistant"}]


    # --------- Retry ---------
    def _retry(self, fn: Callable, **kwargs):
        for attempt in range(self.max_retries + 1):
            try:
               return fn(**kwargs)
            except RETRYABLE as e:
                if attempt == self.max_retries:
                    raise
                delay = min(30, 2 ** attempt) + random.random()
                log.warning("retry %d after %s (%.1fs)", attempt + 1, type(e).__name__, delay)
                time.sleep(delay)
    


    # ------- Cost --------
    def _track(self, usage, feature="unknown", model=None):
        if usage is None:
            return
        model = model or self.model
        pin, pout = PRICES.get(model, (0.0, 0.0)) 
        cost = (usage.prompt_tokens * pin + usage.completion_tokens * pout) / 1_000_000
        self.spent += cost
        log.info("feature=%s provider=%s model=%s in=%d out=%d cost=$%.6f total=$%.4f", feature, self.provider, model, usage.prompt_tokens, usage.completion_tokens, cost, self.spent)

    def _guard(self):
        if self.spent >= self.daily_budget:
            raise RuntimeError(f"Budget exceeded: ${self.spent:.2f}")   


    def _chat(self, feature="unknown", model=None, messages=None, use_history=True, **kwargs):
        self._guard()
        model = model or self.model
        if use_history:
            if messages:
                self.messages.extend(messages)
            request_messages = self.messages
        else:
            request_messages = messages
        kwargs["n"] = 1
        resp = self._retry(self.client.chat.completions.create, model=model, messages=request_messages, **kwargs)
        if use_history:
            self.messages.append({"role": "assistant", "content": resp.choices[0].message.content})
        self._track(resp.usage, feature, model=model)
        return resp

    # ---------- structured output with repair loop ----------
    def extract(self, text: str, schema: type[BaseModel], instructions: str, max_repairs=2, feature="extract"):
        messages = [
        {"role": "system", "content": instructions + "\nReturn ONLY JSON matching the schema. Use null when a value is not stated. Never guess."},
        {"role": "user", "content": text},
        ]

        response_format = {"type": "json_schema", "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema(), "strict": False}}
        for attempt in range(max_repairs + 1):
            resp = self._chat(feature=feature, messages=messages,
            use_history=False,
            temperature=1, max_completion_tokens=500, response_format=response_format)
            raw = resp.choices[0].message.content
            try:
                return schema.model_validate_json(raw)
            except ValidationError as err:
                log.warning("validation failed (attempt %d): %s", attempt + 1, err.errors()[:2]) 
                messages += [{"role": "assistant", "content": raw}, {"role": "user", "content": f"Your JSON failed validation: {err}. Return corrected JSON only."}]
        raise ValueError("Could not obtain valid structured output")

    # ---------- tool loop ----------
    def run_with_tools(self, messages, tools, registry, max_steps=10, feature="tools"):
        for _ in range(max_steps):
            resp = self._chat(feature=feature, messages=messages, use_history=False, tools=tools, temperature=0, max_completion_tokens=500)
            msg = resp.choices[0].message
            if not msg.tool_calls:
                return msg.content
            messages.append(msg.model_dump(exclude_none=True))
            for call in msg.tool_calls:
                try:
                    args = json.loads(call.function.arguments)
                    result = registry[call.function.name](**args)
                except Exception as e: # tool errors go back to the model
                    result = {"error": str(e)}
                messages.append({"role": "tool", "tool_call_id": call.id,
                "content": json.dumps(result)})
            print (messages)
        raise RuntimeError("Tool loop exceeded max_steps")


    # ---------- streaming ----------
    def stream(self, messages, feature="stream"):
        self._guard()
        t0, ttft, parts, usage = time.time(), None, [], None
        stream = self._retry(self.client.chat.completions.create,
        model=self.model,
        messages=messages, stream=True, n=1, max_tokens=400,
        stream_options={"include_usage": True})
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                if ttft is None:
                    ttft = time.time() - t0
                piece = chunk.choices[0].delta.content
                parts.append(piece)
                print(piece, end="", flush=True)
            if getattr(chunk, "usage", None):
                usage = chunk.usage
        print(f"\n[ttft={ttft:.2f}s total={time.time()-t0:.2f}s]")
        self._track(usage, feature)
        return "".join(parts)