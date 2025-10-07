from datetime import date
from library.models import Author, Book, Copy, CopyStatus

def test_copy_borrow_and_return():
    a = Author("Ian Somerville", date(1950, 1, 1))
    b = Book("Software Engineering 10th Edition", 2020, a)
    c = Copy("C1", b)
    assert c.is_available()
    due = date(2025, 1, 1)
    c.borrow("reader1", due)
    assert c.status == CopyStatus.BORROWED
    assert c.borrower_id == "reader1"
    c.return_copy()
    assert c.status == CopyStatus.IN_LIBRARY
    assert c.borrower_id is None
