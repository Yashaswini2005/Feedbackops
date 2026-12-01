import re
from pydantic import BaseModel, ConfigDict, Field, field_validator
from backend.config import CATEGORIES


class ComplaintInput(BaseModel):
    """Validate customer input before any database write or prediction."""
    model_config = ConfigDict(str_strip_whitespace=True)
    customer_name: str = Field(min_length=2, max_length=100)
    customer_email: str = Field(min_length=3, max_length=254)
    customer_id: str = Field(min_length=2, max_length=100)
    order_id: str = Field(min_length=2, max_length=100)
    complaint_text: str = Field(min_length=10, max_length=4000)
    amount: float | None = Field(default=None, ge=0, le=10000000, allow_inf_nan=False)
    selected_category: str | None = None

    @field_validator("customer_email")
    @classmethod
    def email_format(cls, value):
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Enter a valid email address.")
        return value.lower()

    @field_validator("selected_category")
    @classmethod
    def category_allowed(cls, value):
        if value is not None and value not in CATEGORIES:
            raise ValueError("Choose a supported category.")
        return value
