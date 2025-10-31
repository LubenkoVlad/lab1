import json
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import List, Optional, Dict, Any

#Исключения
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

#------------------------------------------------------------
#Человек
class Person:

    def __init__(self, name: str, person_id: int) -> None:
        self._name = name
        self._person_id = person_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def person_id(self) -> int:
        return self._person_id

    def __str__(self) -> str:
        return f"{self.__class__.__name__}: {self.name} (ID: {self.person_id})"


class Author(Person):

    def __init__(self, name: str, author_id: int, country: str = "Неизвестно") -> None:
        super().__init__(name, author_id)
        self._country = country

    @property
    def country(self) -> str:
        return self._country

    def to_dict(self) -> Dict[str, Any]:
        #Преобразование для JSON
        return {
            "name": self.name,
            "author_id": self.person_id,
            "country": self.country
        }


class Reader(Person):

    def __init__(self, name: str, reader_id: int, phone: str = "") -> None:
        super().__init__(name, reader_id)
        self._phone = phone
        self._borrowed_books: List['Book'] = []

    @property
    def phone(self) -> str:
        return self._phone

    @property
    def borrowed_books(self) -> List['Book']:
        return self._borrowed_books.copy()

    def borrow_book(self, book: 'Book') -> None:
        if book in self._borrowed_books:
            raise BookAlreadyBorrowedException(f"Книга '{book.title}' уже взята читателем")
        self._borrowed_books.append(book)

    def return_book(self, book: 'Book') -> None:
        if book not in self._borrowed_books:
            raise BookNotFoundException(f"Книга '{book.title}' не найдена у читателя")
        self._borrowed_books.remove(book)

    def to_dict(self) -> Dict[str, Any]:
        #Преобразование для JSON
        return {
            "name": self.name,
            "reader_id": self.person_id,
            "phone": self.phone,
            "borrowed_books_ids": [book.book_id for book in self._borrowed_books]
        }

#------------------------------------------------------------
class Book:

    def __init__(self, title: str, book_id: int, author: Author, year: int,
                 genre: str = "Неизвестно") -> None:
        if year < 0 or year > datetime.now().year:
            raise InvalidDataException(f"Неверный год издания: {year}")

        self._title = title
        self._book_id = book_id
        self._author = author
        self._year = year
        self._genre = genre
        self._is_available = True
        self._current_reader: Optional[Reader] = None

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
    def is_available(self) -> bool:
        return self._is_available

    @property
    def current_reader(self) -> Optional[Reader]:
        return self._current_reader

    def borrow(self, reader: Reader) -> None:
        if not self._is_available:
            raise BookAlreadyBorrowedException(f"Книга '{self.title}' уже выдана")
        self._is_available = False
        self._current_reader = reader

    def return_book(self) -> None:
        self._is_available = True
        self._current_reader = None

    def to_dict(self) -> Dict[str, Any]:
        #Преобразование для JSON
        return {
            "title": self.title,
            "book_id": self.book_id,
            "author": self.author.to_dict(),
            "year": self.year,
            "genre": self.genre,
            "is_available": self.is_available,
            "current_reader_id": self.current_reader.person_id if self.current_reader else None
        }


#------------------------------------------------------------
class Library:

    def __init__(self, name: str) -> None:
        self._name = name
        self._books: List[Book] = []
        self._readers: List[Reader] = []
        self._authors: List[Author] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def books(self) -> List[Book]:
        return self._books.copy()

    @property
    def readers(self) -> List[Reader]:
        return self._readers.copy()

    @property
    def authors(self) -> List[Author]:
        return self._authors.copy()

    # CRUD операции для книг
    def add_book(self, book: Book) -> None:
        if book in self._books:
            raise InvalidDataException(f"Книга '{book.title}' уже есть в библиотеке")
        self._books.append(book)
        if book.author not in self._authors:
            self._authors.append(book.author)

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
            if reader.person_id == reader_id:
                return reader
        return None

    # Операции выдачи/возврата книг
    def borrow_book_to_reader(self, book_id: int, reader_id: int) -> None:
        book = self.find_book_by_id(book_id)
        reader = self.find_reader_by_id(reader_id)

        if not book:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")
        if not reader:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")

        book.borrow(reader)
        reader.borrow_book(book)

    def return_book_from_reader(self, book_id: int, reader_id: int) -> None:
        book = self.find_book_by_id(book_id)
        reader = self.find_reader_by_id(reader_id)

        if not book:
            raise BookNotFoundException(f"Книга с ID {book_id} не найдена")
        if not reader:
            raise ReaderNotFoundException(f"Читатель с ID {reader_id} не найден")

        book.return_book()
        reader.return_book(book)

    def get_available_books(self) -> List[Book]:
        return [book for book in self._books if book.is_available]

    def get_borrowed_books(self) -> List[Book]:
        return [book for book in self._books if not book.is_available]

    # Методы для работы с файлами
    def save_to_json(self, filename: str) -> None:
        #Сохранить данные библиотеки в JSON файл
        try:
            data = {
                "library_name": self.name,
                "books": [book.to_dict() for book in self._books],
                "readers": [reader.to_dict() for reader in self._readers],
                "authors": [author.to_dict() for author in self._authors]
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"Данные сохранены в JSON файл: {filename}")
        except Exception as e:
            raise LibraryException(f"Ошибка при сохранении в JSON: {e}")

    def load_from_json(self, filename: str) -> None:
        #Загрузить данные библиотеки из JSON файла
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self._books.clear()
            self._readers.clear()
            self._authors.clear()

            authors_dict = {}
            for author_data in data.get("authors", []):
                author = Author(
                    name=author_data["name"],
                    author_id=author_data["author_id"],
                    country=author_data.get("country", "Неизвестно")
                )
                authors_dict[author_data["author_id"]] = author
                self._authors.append(author)

            readers_dict = {}
            for reader_data in data.get("readers", []):
                reader = Reader(
                    name=reader_data["name"],
                    reader_id=reader_data["reader_id"],
                    phone=reader_data.get("phone", "")
                )
                readers_dict[reader_data["reader_id"]] = reader
                self._readers.append(reader)

            for book_data in data.get("books", []):
                author_id = book_data["author"]["author_id"]
                author = authors_dict.get(author_id)
                if not author:
                    continue

                book = Book(
                    title=book_data["title"],
                    book_id=book_data["book_id"],
                    author=author,
                    year=book_data["year"],
                    genre=book_data.get("genre", "Неизвестно")
                )

                reader_id = book_data.get("current_reader_id")
                if reader_id and reader_id in readers_dict:
                    reader = readers_dict[reader_id]
                    book.borrow(reader)
                    reader.borrow_book(book)

                self._books.append(book)

            print(f"Данные загружены из JSON файла: {filename}")
        except Exception as e:
            raise LibraryException(f"Ошибка при загрузке из JSON: {e}")

    def save_to_xml(self, filename: str) -> None:
        #Сохранить данные библиотеки в XML файл
        try:
            root = ET.Element("library")
            name_elem = ET.SubElement(root, "name")
            name_elem.text = self.name

            authors_elem = ET.SubElement(root, "authors")
            for author in self._authors:
                author_elem = ET.SubElement(authors_elem, "author")
                ET.SubElement(author_elem, "id").text = str(author.person_id)
                ET.SubElement(author_elem, "name").text = author.name
                ET.SubElement(author_elem, "country").text = author.country

            readers_elem = ET.SubElement(root, "readers")
            for reader in self._readers:
                reader_elem = ET.SubElement(readers_elem, "reader")
                ET.SubElement(reader_elem, "id").text = str(reader.person_id)
                ET.SubElement(reader_elem, "name").text = reader.name
                ET.SubElement(reader_elem, "phone").text = reader.phone

            books_elem = ET.SubElement(root, "books")
            for book in self._books:
                book_elem = ET.SubElement(books_elem, "book")
                ET.SubElement(book_elem, "id").text = str(book.book_id)
                ET.SubElement(book_elem, "title").text = book.title
                ET.SubElement(book_elem, "author_id").text = str(book.author.person_id)
                ET.SubElement(book_elem, "year").text = str(book.year)
                ET.SubElement(book_elem, "genre").text = book.genre
                ET.SubElement(book_elem, "is_available").text = str(book.is_available)
                if book.current_reader:
                    ET.SubElement(book_elem, "reader_id").text = str(book.current_reader.person_id)

            tree = ET.ElementTree(root)
            tree.write(filename, encoding='utf-8', xml_declaration=True)
            print(f"Данные сохранены в XML файл: {filename}")
        except Exception as e:
            raise LibraryException(f"Ошибка при сохранении в XML: {e}")

    def __str__(self) -> str:
        return (f"Библиотека '{self.name}': {len(self.books)} книг, "
                f"{len(self.readers)} читателей, {len(self.authors)} авторов")


def main():

    library = Library("Центральная городская библиотека")

    try:
        author1 = Author("Лев Толстой", 1, "Россия")
        author2 = Author("Фёдор Достоевский", 2, "Россия")
        author3 = Author("Александр Пушкин", 3, "Россия")

        book1 = Book("Война и мир", 1, author1, 1869, "Роман")
        book2 = Book("Анна Каренина", 2, author1, 1877, "Роман")
        book3 = Book("Преступление и наказание", 3, author2, 1866, "Роман")
        book4 = Book("Евгений Онегин", 4, author3, 1833, "Поэма")

        library.add_book(book1)
        library.add_book(book2)
        library.add_book(book3)
        library.add_book(book4)

        reader1 = Reader("Иван Иванов", 1, "+7-926-456-78-90")
        reader2 = Reader("Мария Петрова", 2, "+7-918-654-32-10")

        library.add_reader(reader1)
        library.add_reader(reader2)

        print(library,"\n")
        print("Доступные книги:")
        for book in library.get_available_books():
            print(f"  - {book.title} ({book.author.name})")

        library.borrow_book_to_reader(1, 1)  # Выдаем "Войну и мир" Ивану
        library.borrow_book_to_reader(3, 2)  # Выдаем "Преступление и наказание" Марии

        print("\nКниги после выдачи:")
        print("Доступные:", len(library.get_available_books()))
        print("Выданные:", len(library.get_borrowed_books()))

        print("\n")

        library.save_to_json("library_data.json")
        library.save_to_xml("library_data.xml")

        print("\n")

        try:
            library.borrow_book_to_reader(999, 1)  # Несуществующая книга
        except BookNotFoundException as e:
            print(f"Поймано исключение: {e}")

        try:
            library.borrow_book_to_reader(1, 999)  # Несуществующий читатель
        except ReaderNotFoundException as e:
            print(f"Поймано исключение: {e}")

        try:
            library.borrow_book_to_reader(1, 2)  # Книга уже выдана
        except BookAlreadyBorrowedException as e:
            print(f"Поймано исключение: {e}")

        print("\n")
        library.return_book_from_reader(1, 1)
        print("Книга 'Война и мир' возвращена")

        print("\nИтоговое состояние библиотеки:")
        print(f"Всего книг: {len(library.books)}")
        print(f"Доступно: {len(library.get_available_books())}")
        print(f"Выдано: {len(library.get_borrowed_books())}")

        # Демонстрация загрузки из JSON
        print("\n")
        new_library = Library("Новая библиотека")
        new_library.load_from_json("library_data.json")
        print(new_library)

    except LibraryException as e:
        print(f"Произошла ошибка в библиотеке: {e}")


if __name__ == "__main__":
    main()