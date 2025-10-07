from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, List, Optional
from .models import Author, Book, Copy, CopyStatus


MAX_LOANS_PER_READER = 3
MAX_LOAN_DAYS = 30
PENALTY_DAYS_PER_LATE_DAY = 2


@dataclass
class Reader:
    reader_id: str
    email: str
    loans: List[str] = field(default_factory=list)  # copy identifiers
    blocked_until: Optional[date] = None

    def can_borrow(self, today: date) -> bool:
        if self.blocked_until and today <= self.blocked_until:
            return False
        return len(self.loans) < MAX_LOANS_PER_READER


class BioAlert:
    """Singleton that registers subscriptions and notifies when a book becomes available."""
    _instance: Optional["BioAlert"] = None

    def __init__(self):
        if BioAlert._instance is not None:
            raise RuntimeError("Solo puede existir una instancia de BioAlert")
        self.subscriptions: Dict[str, List[str]] = {}  # book title -> list of emails
        BioAlert._instance = self

    @classmethod
    def get_instance(cls) -> "BioAlert":
        if cls._instance is None:
            cls._instance = BioAlert()
        return cls._instance

    def subscribe(self, book_title: str, email: str) -> None:
        self.subscriptions.setdefault(book_title, [])
        if email not in self.subscriptions[book_title]:
            self.subscriptions[book_title].append(email)

    def notify(self, book_title: str) -> List[str]:
        """Return list of notified emails and clear subscriptions for that title."""
        notified = self.subscriptions.get(book_title, []).copy()
        self.subscriptions[book_title] = []
        return notified


class Library:
    def __init__(self):
        self.books: Dict[str, Book] = {}  # key: title|year|author
        self.copies: Dict[str, Copy] = {}
        self.readers: Dict[str, Reader] = {}
        self.bioalert = BioAlert.get_instance()

    def add_book(self, book: Book) -> None:
        key = self._book_key(book)
        self.books[key] = book

    def add_copy(self, copy: Copy) -> None:
        if copy.identifier in self.copies:
            raise ValueError("Identificador de copia ya existe")
        self.copies[copy.identifier] = copy
        # notify subscribers since a copy appeared
        notified = self.bioalert.notify(copy.book.title)
        # In a real system we would send emails; here we just return or log
        # For testability we do nothing more.

    def register_reader(self, reader: Reader) -> None:
        self.readers[reader.reader_id] = reader

    def subscribe_to_book(self, reader_id: str, book_title: str) -> None:
        reader = self._get_reader(reader_id)
        self.bioalert.subscribe(book_title, reader.email)

    def loan_copy(self, reader_id: str, copy_id: str, today: date) -> None:
        reader = self._get_reader(reader_id)
        copy = self._get_copy(copy_id)
        if not reader.can_borrow(today):
            raise ValueError("Lector no puede tomar más préstamos o está bloqueado")
        if copy.status != CopyStatus.IN_LIBRARY:
            raise ValueError("Copia no disponible para préstamos")
        due = today + timedelta(days=MAX_LOAN_DAYS)
        copy.borrow(reader_id, due)
        reader.loans.append(copy_id)

    def return_copy(self, copy_id: str, today: date) -> Optional[int]:
        """
        Return copy and compute penalty days imposed on reader if overdue.
        Returns penalty days imposed (0 if none).
        """
        copy = self._get_copy(copy_id)
        if copy.borrower_id is None:
            raise ValueError("La copia no está prestada")
        reader = self._get_reader(copy.borrower_id)
        # check overdue
        penalty_days = 0
        if copy.due_date and today > copy.due_date:
            late_days = (today - copy.due_date).days
            penalty_days = PENALTY_DAYS_PER_LATE_DAY * late_days
            reader.blocked_until = today + timedelta(days=penalty_days)
        # remove loan
        if copy_id in reader.loans:
            reader.loans.remove(copy_id)
        copy.return_copy()
        # notify subscribers for that book title
        self.bioalert.notify(copy.book.title)
        return penalty_days

    def reserve_copy(self, reader_id: str, copy_id: str) -> None:
        reader = self._get_reader(reader_id)
        copy = self._get_copy(copy_id)
        copy.reserve(reader_id)

    def mark_overdues(self, today: date) -> List[str]:
        """Mark copies overdue if past due_date. Return list of copy ids marked."""
        marked = []
        for cid, c in self.copies.items():
            if c.due_date and today > c.due_date and c.status == CopyStatus.BORROWED:
                c.mark_overdue()
                marked.append(cid)
        return marked

    def _get_reader(self, reader_id: str) -> Reader:
        if reader_id not in self.readers:
            raise KeyError("Lector no registrado")
        return self.readers[reader_id]

    def _get_copy(self, copy_id: str) -> Copy:
        if copy_id not in self.copies:
            raise KeyError("Copia no encontrada")
        return self.copies[copy_id]

    @staticmethod
    def _book_key(book: Book) -> str:
        return f"{book.title}|{book.year}|{book.author.name}"
