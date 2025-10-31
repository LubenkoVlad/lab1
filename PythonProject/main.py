import json
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from enum import Enum


# Перечисления
class BookStatus(Enum):
    AVAILABLE = "доступна"
    BORROWED = "выдана"
    RESERVED = "зарезервирована"
    UNDER_REPAIR = "в ремонте"


class ReaderStatus(Enum):
    ACTIVE = "активен"
    INACTIVE = "неактивен"
    BLOCKED = "заблокирован"


# Исключения
class LibraryException(Exception):
    pass


class BookNotFoundException(LibraryException):
    pass


class ReaderNotFoundException(LibraryException):
    pass


class BookAlreadyBorrowedException(LibraryException):
    pass


class InvalidDataException(LibraryException):
    pass


class ReservationException(LibraryException):
    pass


class PaymentException(LibraryException):
    pass


# ------------------------------------------------------------
# Базовые классы
class Person:
    def __init__(self, name: str, person_id: int, email: str = "") -> None:
        self._name = name
        self._person_id = person_id
        self._email = email

    @property
    def name(self) -> str:
        return self._name

    @property
    def person_id(self) -> int:
        return self._person_id

    @property
    def email(self) -> str:
        return self._email

    def __str__(self) -> str:
        return f"{self.__class__.__name__}: {self.name} (ID: {self.person_id})"


class Author(Person):
    def __init__(self, name: str, author_id: int, country: str = "Неизвестно",
                 biography: str = "") -> None:
        super().__init__(name, author_id)
        self._country = country
        self._biography = biography

    @property
    def country(self) -> str:
        return self._country

    @property
    def biography(self) -> str:
        return self._biography

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "author_id": self.person_id,
            "country": self.country,
            "biography": self.biography
        }


class Publisher:
    def __init__(self, name: str, publisher_id: int, address: str = "") -> None:
        self._name = name
        self._publisher_id = publisher_id
        self._address = address

    @property
    def name(self) -> str:
        return self._name

    @property
    def publisher_id(self) -> int:
        return self._publisher_id

    @property
    def address(self) -> str:
        return self._address

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "publisher_id": self.publisher_id,
            "address": self.address
        }


# ------------------------------------------------------------
# Классы для книг
class BookCategory:
    def __init__(self, name: str, category_id: int, description: str = "") -> None:
        self._name = name
        self._category_id = category_id
        self._description = description

    @property
    def name(self) -> str:
        return self._name

    @property
    def category_id(self) -> int:
        return self._category_id

    @property
    def description(self) -> str:
        return self._description

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category_id": self.category_id,
            "description": self.description
        }


class Book:
    def __init__(self, title: str, book_id: int, author: Author, year: int,
                 genre: str = "Неизвестно", isbn: str = "", publisher: Optional[Publisher] = None,
                 category: Optional[BookCategory] = None) -> None:
        if year < 0 or year > datetime.now().year:
            raise InvalidDataException(f"Неверный год издания: {year}")

        self._title = title
        self._book_id = book_id
        self._author = author
        self._year = year
        self._genre = genre
        self._isbn = isbn
        self._publisher = publisher
        self._category = category
        self._status = BookStatus.AVAILABLE
        self._current_reader: Optional['Reader'] = None
        self._reservations: List['Reservation'] = []

    @property
    def title(self) -> str:
        return self._title

    @property
    def book_id(self) -> int:
        return self._book_id

    @property
    def author(self) -> Author:
        return self._author

    @property
    def year(self) -> int:
        return self._year

    @property
    def genre(self) -> str:
        return self._genre

    @property
    def isbn(self) -> str:
        return self._isbn

    @property
    def publisher(self) -> Optional[Publisher]:
        return self._publisher

    @property
    def category(self) -> Optional[BookCategory]:
        return self._category

    @property
    def status(self) -> BookStatus:
        return self._status

    @property
    def current_reader(self) -> Optional['Reader']:
        return self._current_reader

    @property
    def reservations(self) -> List['Reservation']:
        return self._reservations.copy()

    def borrow(self, reader: 'Reader') -> None:
        if self._status != BookStatus.AVAILABLE:
            raise BookAlreadyBorrowedException(f"Книга '{self.title}' недоступна для выдачи")
        self._status = BookStatus.BORROWED
        self._current_reader = reader

    def return_book(self) -> None:
        self._status = BookStatus.AVAILABLE
        self._current_reader = None

    def add_reservation(self, reservation: 'Reservation') -> None:
        self._reservations.append(reservation)
        if self._status == BookStatus.AVAILABLE:
            self._status = BookStatus.RESERVED

    def remove_reservation(self, reservation: 'Reservation') -> None:
        if reservation in self._reservations:
            self._reservations.remove(reservation)
        if not self._reservations and self._status == BookStatus.RESERVED:
            self._status = BookStatus.AVAILABLE

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "book_id": self.book_id,
            "author": self.author.to_dict(),
            "year": self.year,
            "genre": self.genre,
            "isbn": self.isbn,
            "publisher": self.publisher.to_dict() if self.publisher else None,
            "category": self.category.to_dict() if self.category else None,
            "status": self.status.value,
            "current_reader_id": self.current_reader.reader_id if self.current_reader else None
        }


# ------------------------------------------------------------
# Классы для читателей
class Reader(Person):
    def __init__(self, name: str, reader_id: int, phone: str = "",
                 address: str = "", status: ReaderStatus = ReaderStatus.ACTIVE) -> None:
        super().__init__(name, reader_id)
        self._phone = phone
        self._address = address
        self._status = status
        self._borrowed_books: List[Book] = []
        self._reservations: List['Reservation'] = []
        self._fine_amount: float = 0.0

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def address(self) -> str:
        return self._address

    @property
    def status(self) -> ReaderStatus:
        return self._status

    @property
    def borrowed_books(self) -> List[Book]:
        return self._borrowed_books.copy()

    @property
    def reservations(self) -> List['Reservation']:
        return self._reservations.copy()

    @property
    def fine_amount(self) -> float:
        return self._fine_amount

    @property
    def reader_id(self) -> int:
        return self.person_id

    def borrow_book(self, book: Book) -> None:
        if book in self._borrowed_books:
            raise BookAlreadyBorrowedException(f"Книга '{book.title}' уже взята читателем")
        self._borrowed_books.append(book)

    def return_book(self, book: Book) -> None:
        if book not in self._borrowed_books:
            raise BookNotFoundException(f"Книга '{book.title}' не найдена у читателя")
        self._borrowed_books.remove(book)

    def add_reservation(self, reservation: 'Reservation') -> None:
        self._reservations.append(reservation)

    def remove_reservation(self, reservation: 'Reservation') -> None:
        if reservation in self._reservations:
            self._reservations.remove(reservation)

    def add_fine(self, amount: float) -> None:
        if amount < 0:
            raise InvalidDataException("Сумма штрафа не может быть отрицательной")
        self._fine_amount += amount

    def pay_fine(self, amount: float) -> None:
        if amount < 0:
            raise InvalidDataException("Сумма платежа не может быть отрицательной")
        if amount > self._fine_amount:
            raise PaymentException("Сумма платежа превышает задолженность")
        self._fine_amount -= amount

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "reader_id": self.reader_id,
            "phone": self.phone,
            "address": self.address,
            "status": self.status.value,
            "borrowed_books_ids": [book.book_id for book in self._borrowed_books],
            "fine_amount": self.fine_amount
        }


# ------------------------------------------------------------
# Классы для операций
class BorrowRecord:
    def __init__(self, record_id: int, book: Book, reader: Reader,
                 borrow_date: datetime, due_date: datetime) -> None:
        self._record_id = record_id
        self._book = book
        self._reader = reader
        self._borrow_date = borrow_date
        self._due_date = due_date
        self._return_date: Optional[datetime] = None

    @property
    def record_id(self) -> int:
        return self._record_id

    @property
    def book(self) -> Book:
        return self._book

    @property
    def reader(self) -> Reader:
        return self._reader

    @property
    def borrow_date(self) -> datetime:
        return self._borrow_date

    @property
    def due_date(self) -> datetime:
        return self._due_date

    @property
    def return_date(self) -> Optional[datetime]:
        return self._return_date

    def is_overdue(self) -> bool:
        if self._return_date:
            return self._return_date > self._due_date
        return datetime.now() > self._due_date

    def calculate_fine(self, fine_per_day: float = 10.0) -> float:
        if not self.is_overdue():
            return 0.0

        if self._return_date:
            overdue_days = (self._return_date - self._due_date).days
        else:
            overdue_days = (datetime.now() - self._due_date).days

        return max(overdue_days * fine_per_day, 0)

    def return_book(self) -> None:
        self._return_date = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "book_id": self.book.book_id,
            "reader_id": self.reader.reader_id,
            "borrow_date": self.borrow_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "is_overdue": self.is_overdue()
        }


class Reservation:
    def __init__(self, reservation_id: int, book: Book, reader: Reader,
                 reservation_date: datetime) -> None:
        self._reservation_id = reservation_id
        self._book = book
        self._reader = reader
        self._reservation_date = reservation_date
        self._expiry_date = reservation_date + timedelta(days=3)  # Резерв на 3 дня
        self._is_active = True

    @property
    def reservation_id(self) -> int:
        return self._reservation_id

    @property
    def book(self) -> Book:
        return self._book

    @property
    def reader(self) -> Reader:
        return self._reader

    @property
    def reservation_date(self) -> datetime:
        return self._reservation_date

    @property
    def expiry_date(self) -> datetime:
        return self._expiry_date

    @property
    def is_active(self) -> bool:
        return self._is_active

    def is_expired(self) -> bool:
        return datetime.now() > self._expiry_date

    def cancel(self) -> None:
        self._is_active = False
        self._book.remove_reservation(self)
        self._reader.remove_reservation(self)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "reservation_id": self.reservation_id,
            "book_id": self.book.book_id,
            "reader_id": self.reader.reader_id,
            "reservation_date": self.reservation_date.isoformat(),
            "expiry_date": self.expiry_date.isoformat(),
            "is_active": self.is_active,
            "is_expired": self.is_expired()
        }


# ------------------------------------------------------------
# Основной класс библиотеки
class Library:
    def __init__(self, name: str, address: str = "") -> None:
        self._name = name
        self._address = address
        self._books: List[Book] = []
        self._readers: List[Reader] = []
        self._authors: List[Author] = []
        self._publishers: List[Publisher] = []
        self._categories: List[BookCategory] = []
        self._borrow_records: List[BorrowRecord] = []
        self._reservations: List[Reservation] = []
        self._next_record_id = 1
        self._next_reservation_id = 1

    @property
    def name(self) -> str:
        return self._name

    @property
    def address(self) -> str:
        return self._address

    @property
    def books(self) -> List[Book]:
        return self._books.copy()

    @property
    def readers(self) -> List[Reader]:
        return self._readers.copy()

    @property
    def authors(self) -> List[Author]:
        return self._authors.copy()

    @property
    def publishers(self) -> List[Publisher]:
        return self._publishers.copy()

    @property
    def categories(self) -> List[BookCategory]:
        return self._categories.copy()

    # CRUD операции для книг
    def add_book(self, book: Book) -> None:
        if book in self._books:
            raise InvalidDataException(f"Книга '{book.title}' уже есть в библиотеке")
        self._books.append(book)
        if book.author not in self._authors:
            self._authors.append(book.author)
        if book.publisher and book.publisher not in self._publishers:
            self._publishers.append(book.publisher)
        if book.category and book.category not in self._categories:
            self._categories.append(book.category)

    def remove_book(self, book_id: int) -> None:
        book = self.find_book_by_id(book_id)
        if book:
            self._books.remove(book)
        else:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")

    def find_book_by_id(self, book_id: int) -> Optional[Book]:
        for book in self._books:
            if book.book_id == book_id:
                return book
        return None

    def find_books_by_title(self, title: str) -> List[Book]:
        return [book for book in self._books if title.lower() in book.title.lower()]

    # CRUD операции для читателей
    def add_reader(self, reader: Reader) -> None:
        if reader in self._readers:
            raise InvalidDataException(f"Читатель '{reader.name}' уже зарегистрирован")
        self._readers.append(reader)

    def remove_reader(self, reader_id: int) -> None:
        reader = self.find_reader_by_id(reader_id)
        if reader:
            self._readers.remove(reader)
        else:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")

    def find_reader_by_id(self, reader_id: int) -> Optional[Reader]:
        for reader in self._readers:
            if reader.reader_id == reader_id:
                return reader
        return None

    # Операции выдачи/возврата книг
    def borrow_book_to_reader(self, book_id: int, reader_id: int, days: int = 14) -> BorrowRecord:
        book = self.find_book_by_id(book_id)
        reader = self.find_reader_by_id(reader_id)

        if not book:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")
        if not reader:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")
        if reader.status != ReaderStatus.ACTIVE:
            raise LibraryException(f"Читатель {reader.name} не может брать книги (статус: {reader.status.value})")

        book.borrow(reader)
        reader.borrow_book(book)

        borrow_date = datetime.now()
        due_date = borrow_date + timedelta(days=days)
        record = BorrowRecord(self._next_record_id, book, reader, borrow_date, due_date)
        self._borrow_records.append(record)
        self._next_record_id += 1

        return record

    def return_book_from_reader(self, book_id: int, reader_id: int) -> None:
        book = self.find_book_by_id(book_id)
        reader = self.find_reader_by_id(reader_id)

        if not book:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")
        if not reader:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")

        # Находим запись о выдаче
        record = self.find_active_borrow_record(book_id, reader_id)
        if record:
            record.return_book()
            if record.is_overdue():
                fine = record.calculate_fine()
                reader.add_fine(fine)

        book.return_book()
        reader.return_book(book)

    def find_active_borrow_record(self, book_id: int, reader_id: int) -> Optional[BorrowRecord]:
        for record in self._borrow_records:
            if (record.book.book_id == book_id and
                    record.reader.reader_id == reader_id and
                    record.return_date is None):
                return record
        return None

    # Операции резервирования
    def reserve_book(self, book_id: int, reader_id: int) -> Reservation:
        book = self.find_book_by_id(book_id)
        reader = self.find_reader_by_id(reader_id)

        if not book:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")
        if not reader:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")
        if reader.status != ReaderStatus.ACTIVE:
            raise LibraryException(f"Читатель {reader.name} не может резервировать книги")

        # Проверяем, не зарезервирована ли уже книга этим читателем
        for reservation in self._reservations:
            if (reservation.book.book_id == book_id and
                    reservation.reader.reader_id == reader_id and
                    reservation.is_active):
                raise ReservationException("Книга уже зарезервирована этим читателем")

        reservation = Reservation(self._next_reservation_id, book, reader, datetime.now())
        self._reservations.append(reservation)
        book.add_reservation(reservation)
        reader.add_reservation(reservation)
        self._next_reservation_id += 1

        return reservation

    # Вспомогательные методы
    def get_available_books(self) -> List[Book]:
        return [book for book in self._books if book.status == BookStatus.AVAILABLE]

    def get_borrowed_books(self) -> List[Book]:
        return [book for book in self._books if book.status == BookStatus.BORROWED]

    def get_overdue_books(self) -> List[Book]:
        overdue_books = []
        for record in self._borrow_records:
            if record.is_overdue() and record.return_date is None:
                overdue_books.append(record.book)
        return overdue_books

    def get_readers_with_fines(self) -> List[Reader]:
        return [reader for reader in self._readers if reader.fine_amount > 0]

    # Методы для работы с файлами
    def save_to_json(self, filename: str) -> None:
        try:
            data = {
                "library_name": self.name,
                "library_address": self.address,
                "books": [book.to_dict() for book in self._books],
                "readers": [reader.to_dict() for reader in self._readers],
                "authors": [author.to_dict() for author in self._authors],
                "publishers": [publisher.to_dict() for publisher in self._publishers],
                "categories": [category.to_dict() for category in self._categories],
                "borrow_records": [record.to_dict() for record in self._borrow_records],
                "reservations": [reservation.to_dict() for reservation in self._reservations]
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Данные сохранены в JSON файл: {filename}")
        except Exception as e:
            raise LibraryException(f"Ошибка при сохранении в JSON: {e}")

    def save_to_xml(self, filename: str) -> None:
        try:
            root = ET.Element("library")
            ET.SubElement(root, "name").text = self.name
            ET.SubElement(root, "address").text = self.address

            # Сохраняем авторов
            authors_elem = ET.SubElement(root, "authors")
            for author in self._authors:
                author_elem = ET.SubElement(authors_elem, "author")
                ET.SubElement(author_elem, "id").text = str(author.person_id)
                ET.SubElement(author_elem, "name").text = author.name
                ET.SubElement(author_elem, "country").text = author.country

            # Сохраняем читателей
            readers_elem = ET.SubElement(root, "readers")
            for reader in self._readers:
                reader_elem = ET.SubElement(readers_elem, "reader")
                ET.SubElement(reader_elem, "id").text = str(reader.reader_id)
                ET.SubElement(reader_elem, "name").text = reader.name
                ET.SubElement(reader_elem, "phone").text = reader.phone
                ET.SubElement(reader_elem, "status").text = reader.status.value

            # Сохраняем книги
            books_elem = ET.SubElement(root, "books")
            for book in self._books:
                book_elem = ET.SubElement(books_elem, "book")
                ET.SubElement(book_elem, "id").text = str(book.book_id)
                ET.SubElement(book_elem, "title").text = book.title
                ET.SubElement(book_elem, "author_id").text = str(book.author.person_id)
                ET.SubElement(book_elem, "year").text = str(book.year)
                ET.SubElement(book_elem, "status").text = book.status.value

            tree = ET.ElementTree(root)
            tree.write(filename, encoding='utf-8', xml_declaration=True)
            print(f"Данные сохранены в XML файл: {filename}")
        except Exception as e:
            raise LibraryException(f"Ошибка при сохранении в XML: {e}")

    def __str__(self) -> str:
        return (f"Библиотека '{self.name}': {len(self.books)} книг, "
                f"{len(self.readers)} читателей, {len(self.authors)} авторов")


def main():
    library = Library("Центральная городская библиотека", "ул. Ленина, 1")

    try:
        # Создаем авторов
        author1 = Author("Лев Толстой", 1, "Россия", "Великий русский писатель")
        author2 = Author("Фёдор Достоевский", 2, "Россия", "Классик русской литературы")

        # Создаем издательства
        publisher1 = Publisher("Эксмо", 1, "Москва")
        publisher2 = Publisher("АСТ", 2, "Москва")

        # Создаем категории
        category1 = BookCategory("Русская классика", 1, "Классическая русская литература")
        category2 = BookCategory("Роман", 2, "Художественные романы")

        # Создаем книги
        book1 = Book("Война и мир", 1, author1, 1869, "Роман", "978-5-17-112948-3", publisher1, category1)
        book2 = Book("Преступление и наказание", 2, author2, 1866, "Роман", "978-5-04-106256-7", publisher2, category1)

        # Добавляем книги в библиотеку
        library.add_book(book1)
        library.add_book(book2)

        # Создаем читателей
        reader1 = Reader("Иван Иванов", 1, "+7-926-456-78-90", "ул. Пушкина, 10")
        reader2 = Reader("Мария Петрова", 2, "+7-918-654-32-10", "ул. Гоголя, 20")

        # Регистрируем читателей
        library.add_reader(reader1)
        library.add_reader(reader2)

        print(library)
        print("\nДоступные книги:")
        for book in library.get_available_books():
            print(f"  - {book.title} ({book.author.name})")

        # Выдаем книги
        print("\n")
        record1 = library.borrow_book_to_reader(1, 1, days=7)
        print(f"Книга '{book1.title}' выдана читателю {reader1.name} до {record1.due_date.strftime('%d.%m.%Y')}")

        # Резервируем книгу
        print("\n")
        reservation = library.reserve_book(2, 2)
        print(f"Книга '{book2.title}' зарезервирована читателем {reader2.name}")

        # Сохраняем данные
        library.save_to_json("library_data.json")
        library.save_to_xml("library_data.xml")

        # Демонстрация исключений
        print("\n")
        try:
            library.borrow_book_to_reader(999, 1)
        except BookNotFoundException as e:
            print(f"Поймано исключение: {e}")

        # Возвращаем книгу
        print("\n")
        library.return_book_from_reader(1, 1)
        print("Книга 'Война и мир' возвращена")

        print("\nИтоговое состояние библиотеки:")
        print(f"Всего книг: {len(library.books)}")
        print(f"Доступно: {len(library.get_available_books())}")
        print(f"Выдано: {len(library.get_borrowed_books())}")
        print(f"Читателей с задолженностью: {len(library.get_readers_with_fines())}")

    except LibraryException as e:
        print(f"Произошла ошибка в библиотеке: {e}")


if __name__ == "__main__":
    main()