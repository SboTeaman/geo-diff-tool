"""Abstract base class for all reporters."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from src.models import DiffResult


class BaseReporter(ABC):
    """Contract that every concrete reporter must satisfy."""

    @abstractmethod
    def generate(self, diff_result: DiffResult, output_path: Path) -> None:
        """Write the report to *output_path*.

        Implementations are responsible for creating parent directories
        and handling serialisation errors gracefully.
        """
