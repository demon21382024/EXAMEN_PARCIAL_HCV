from datetime import date, timedelta
from library.services import Library, Reader, MAX_LOAN_DAYS, PENALTY_DAYS_PER_LATE_DAY
from library.models import Author, Book, Copy

def setup_library_with_copy():
    lib = Library()
    author = Author("Ian Somerville", date(1950, 1, 1))
    book = Book("Software Engineering 10th Edition", 2024, author)
    lib.add_book(book)
    copy = Copy("copy-001", book)
    lib.add_copy(copy)
    r = Reader("r1", "r1@example.com")
    lib.register_reader(r)
    return lib

def test_loan_and_return_on_time():
    lib = setup_library_with_copy()
    today = date(2025, 1, 1)
    lib.loan_copy("r1", "copy-001", today)
    # return on due date -> no penalty
    due = today + timedelta(days=MAX_LOAN_DAYS)
    penalty = lib.return_copy("copy-001", due)
    assert penalty == 0
    assert lib.copies["copy-001"].status.name == "IN_LIBRARY"

def test_overdue_and_penalty():
    lib = setup_library_with_copy()
    today = date(2025, 1, 1)
    lib.loan_copy("r1", "copy-001", today)
    # return 3 days late
    return_day = today + timedelta(days=MAX_LOAN_DAYS + 3)
    penalty = lib.return_copy("copy-001", return_day)
    assert penalty == 3 * PENALTY_DAYS_PER_LATE_DAY
    reader = lib.readers["r1"]
    assert reader.blocked_until == return_day + timedelta(days=penalty)

def test_subscribe_and_notify_on_add_copy():
    lib = Library()
    a = Author("Ian Somerville", date(1950, 1, 1))
    book_title = "Software Engineering 10th Edition"
    # register reader and subscribe
    r = Reader("r2", "r2@example.com")
    lib.register_reader(r)
    lib.subscribe_to_book("r2", book_title)
    # add a new book and copy -> should notify (BioAlert not sending emails, but subscriptions cleared)
    book = Book(book_title, 2025, a)
    lib.add_book(book)
    copy = Copy("new-copy", book)
    lib.add_copy(copy)
    # After add_copy, subscribers for that title are cleared -> subscribing again would be empty list before subscribe
    assert lib.bioalert.subscriptions.get(book_title) == []

def test_max_loans_enforced():
    lib = Library()
    a = Author("A", date(1970,1,1))
    book = Book("B", 2020, a)
    # add 4 copies
    for i in range(4):
        lib.add_book(book)
        lib.add_copy(Copy(f"id{i}", book))
    r = Reader("r3", "r3@example.com")
    lib.register_reader(r)
    today = date(2025,2,1)
    # borrow 3 copies fine
    for i in range(3):
        lib.loan_copy("r3", f"id{i}", today)
    # fourth should raise
    try:
        lib.loan_copy("r3", "id3", today)
        assert False, "Should not allow more than 3 loans"
    except ValueError:
        assert True
