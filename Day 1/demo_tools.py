from llm_client import LLMClient


def calculate_emi(principal: float, annual_rate_percent: float, tenure_months: int):
    # validate untrusted args
    if principal <= 0 or tenure_months <= 0 or not (0 < annual_rate_percent < 50):
        raise ValueError("invalid inputs")
    r = annual_rate_percent / 12 / 100
    emi = principal * r * (1 + r) ** tenure_months / ((1 + r) ** tenure_months - 1)
    return {"emi": round(emi, 2)}


tools = [
    {
        "type": "function",
        "function": {
            "name": "calculate_emi",
            "description": "Compute the monthly EMI of a reducing-balance loan.",
            "parameters": {
                "type": "object",
                "properties": {
                    "principal": {"type": "number", "description": "Loan amount in INR"},
                    "annual_rate_percent": {
                        "type": "number",
                        "description": "Annual interest rate, e.g. 10.5",
                    },
                    "tenure_months": {"type": "integer"},
                },
                "required": ["principal", "annual_rate_percent", "tenure_months"],
            },
        },
    }
]
llm = LLMClient("openai")
answer = llm.run_with_tools( [{"role": "user", "content": "What is my monthly EMI for a 14,00,000 rupee loan at 10.5% for 5 years?"}], tools, {"calculate_emi": calculate_emi})
print (answer)

