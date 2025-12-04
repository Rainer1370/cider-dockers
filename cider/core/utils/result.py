from dataclasses import dataclass
from typing import Generic, Self, TypeVar

R = TypeVar("R")


@dataclass
class Result(Generic[R]):
    """
    A class to encapsulate the result of an operation, which can either be a
    success or a failure.

    The generic corresponds to the result's value. For example, Result[int]
    means Result.value is an int.
    """

    success: bool
    error: str | None = None
    value: R | None = None

    @classmethod
    def Fail(cls, error: str) -> Self:
        return cls(success=False, error=error)

    @classmethod
    def Ok(cls, value: R | None = None) -> Self:
        return cls(success=True, value=value)

    def is_success(self) -> bool:
        return self.success
