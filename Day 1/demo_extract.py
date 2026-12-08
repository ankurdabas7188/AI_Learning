from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator
from llm_client import LLMClient

class LoanApplication(BaseModel):
    applicant_name: str
    loan_amount_inr: float = Field(description="Amount in rupees as a plain number")
    tenure_months: int
    purpose: str
    employment_type: Literal["salaried", "self_employed", "unknown"]
    monthly_income_inr: Optional[float] = None


    @field_validator("loan_amount_inr")
    @classmethod
    def positive(cls, v):
        if v <= 0:
            raise ValueError("loan amount must be positive")
        return v
        
text = (f"Rahul Verma, a salaried software engineer earning about 1.4 lakh a month, wants a loan of 1400000 rupees over 5 years for home renovation.")
llm = LLMClient()
result = llm.extract(text, LoanApplication, "Extract loan application fields. 1 lakh = 100000. Convert years to months.")
print(result.model_dump())