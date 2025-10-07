from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Optional


class CopyStatus(Enum):
    IN_LIBRARY = "in_library"
    BORROWED = "borrowed"
    RESERVED = "reserved"
    OVERDUE = "overdue"
    REPAIR = "repair"


@dataclass(frozen=True)
class Author:
    name: str
    birth_date: date


@dataclass
class Book:
    title: str
    year: int
    author: Author


@dataclass
class Copy:
    identifier: str
    book: Book
    status: CopyStatus = CopyStatus.IN_LIBRARY
    borrower_id: Optional[str] = None
    due_date: Optional[date] = None

    def is_available(self) -> bool:
        return self.status == CopyStatus.IN_LIBRARY

    def borrow(self, reader_id: str, due: date) -> None:
        if not self.is_available() and self.status != CopyStatus.RESERVED:
            raise ValueError("Copia no disponible para préstamo")
        self.borrower_id = reader_id
        self.due_date = due
        self.status = CopyStatus.BORROWED

    def return_copy(self) -> None:
        self.borrower_id = None
        self.due_date = None
        self.status = CopyStatus.IN_LIBRARY

    def mark_overdue(self) -> None:
        if self.status == CopyStatus.BORROWED:
            self.status = CopyStatus.OVERDUE

    def reserve(self, reader_id: str) -> None:
        if self.status != CopyStatus.IN_LIBRARY:
            raise ValueError("Solo se puede reservar una copia que esté en la biblioteca")
        self.status = CopyStatus.RESERVED
        self.borrower_id = reader_id
