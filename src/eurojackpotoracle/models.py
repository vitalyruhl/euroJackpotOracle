from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class DrawRecord(BaseModel):
    """Validated Eurojackpot draw record in canonical representation."""

    model_config = ConfigDict(extra="ignore")

    draw_date: date
    main_numbers: list[int] = Field(min_length=5, max_length=5)
    euro_numbers: list[int] = Field(min_length=2, max_length=2)
    main_draw_order: list[int] | None = None
    euro_draw_order: list[int] | None = None
    jackpot_eur: float | None = None
    jackpot_winners: int | None = None

    @field_validator("main_numbers")
    @classmethod
    def validate_main_numbers(cls, value: list[int]) -> list[int]:
        if len(set(value)) != 5:
            raise ValueError("Main numbers must be unique.")
        if any(number < 1 or number > 50 for number in value):
            raise ValueError("Main numbers must be between 1 and 50.")
        return sorted(value)

    @field_validator("euro_numbers")
    @classmethod
    def validate_euro_numbers(cls, value: list[int]) -> list[int]:
        if len(set(value)) != 2:
            raise ValueError("Euro numbers must be unique.")
        if any(number < 1 or number > 12 for number in value):
            raise ValueError("Euro numbers must be between 1 and 12.")
        return sorted(value)

    @field_validator("main_draw_order")
    @classmethod
    def validate_main_draw_order(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return value
        if len(value) != 5:
            raise ValueError("Main draw order must contain 5 numbers when provided.")
        if len(set(value)) != 5:
            raise ValueError("Main draw order numbers must be unique.")
        return value

    @field_validator("euro_draw_order")
    @classmethod
    def validate_euro_draw_order(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return value
        if len(value) != 2:
            raise ValueError("Euro draw order must contain 2 numbers when provided.")
        if len(set(value)) != 2:
            raise ValueError("Euro draw order numbers must be unique.")
        return value


class OracleSuggestion(BaseModel):
    strategy: Literal[
        "uniform_random",
        "frequency_weighted",
        "inverse_frequency_weighted",
        "recency_weighted",
        "hybrid_score",
        "max_win_chance",
    ]
    main_numbers: list[int] = Field(min_length=5, max_length=5)
    euro_numbers: list[int] = Field(min_length=2, max_length=2)
    score: float
    explanation: str

    @model_validator(mode="after")
    def validate_numbers(self) -> "OracleSuggestion":
        if len(set(self.main_numbers)) != 5 or any(n < 1 or n > 50 for n in self.main_numbers):
            raise ValueError("Suggestion main_numbers invalid.")
        if len(set(self.euro_numbers)) != 2 or any(n < 1 or n > 12 for n in self.euro_numbers):
            raise ValueError("Suggestion euro_numbers invalid.")
        self.main_numbers = sorted(self.main_numbers)
        self.euro_numbers = sorted(self.euro_numbers)
        return self
