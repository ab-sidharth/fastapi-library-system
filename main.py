from fastapi import FastAPI, Query, HTTPException, Response
from pydantic import BaseModel, Field
from typing import Optional, List

app = FastAPI()

# data
books = [
    {"id": 1, "title": "Learning Python Quickly", "author": "Arun Kumar", "genre": "Tech", "is_available": True},
    {"id": 2, "title": "Modern FastAPI Development", "author": "Neha Sharma", "genre": "Tech", "is_available": True},
    {"id": 3, "title": "Ancient Civilizations", "author": "Ravi Varma", "genre": "History", "is_available": True},
    {"id": 4, "title": "Fundamentals of Physics", "author": "Dr. Meera", "genre": "Science", "is_available": True},
    {"id": 5, "title": "Mystery of the Lost Island", "author": "Karan Patel", "genre": "Fiction", "is_available": True},
    {"id": 6, "title": "Introduction to AI", "author": "Sanjay Iyer", "genre": "Tech", "is_available": True},
    {"id": 7, "title": "Data Structures Simplified", "author": "Priya Nair", "genre": "Education", "is_available": True},
    {"id": 8, "title": "World Geography Basics", "author": "Anil Reddy", "genre": "Geography", "is_available": True}
]

borrow_records = []
queue = []
book_counter = 7
record_counter = 1

# models
class BorrowRequest(BaseModel):
    member_name: str = Field(..., min_length=2)
    member_id: str = Field(..., min_length=3)
    book_id: int = Field(..., gt=0)
    borrow_days: int = Field(..., gt=0, le=30)
    member_type: str = "regular"

class NewBook(BaseModel):
    title: str = Field(..., min_length=2)
    author: str = Field(..., min_length=2)
    genre: str = Field(..., min_length=2)
    is_available: bool = True

class UpdateBook(BaseModel):
    title: Optional[str]
    author: Optional[str]
    genre: Optional[str]
    is_available: Optional[bool]

def find_book(book_id: int):
    for book in books:
        if book["id"] == book_id:
            return book
    return None

def calculate_due_date(days: int):
    return f"Return in {days} days"

@app.get("/")
def home():
    return {"message": "Library Book System API"}

@app.get("/books")
def get_books():
    return {"total": len(books), "books": books}

@app.get("/books/summary")
def summary():
    available = len([b for b in books if b["is_available"]])
    return {
        "total": len(books),
        "available": available,
        "borrowed": len(books) - available
    }

@app.get("/borrow-records")
def get_records():
    return {"total": len(borrow_records), "records": borrow_records}

@app.get("/books/filter")
def filter_books(
    genre: Optional[str] = None,
    author: Optional[str] = None,
    is_available: Optional[bool] = None
):
    result = books
    if genre is not None:
        result = [b for b in result if b["genre"].lower() == genre.lower()]
    if author is not None:
        result = [b for b in result if b["author"].lower() == author.lower()]
    if is_available is not None:
        result = [b for b in result if b["is_available"] == is_available]
    return {"count": len(result), "books": result}

@app.get("/books/search")
def search(keyword: str):
    keyword = keyword.lower()
    return [
        b for b in books
        if keyword in b["title"].lower()
        or keyword in b["author"].lower()
        or keyword in b["genre"].lower()
    ]

@app.get("/books/sort")
def sort_books(sort_by: str = "title"):
    if sort_by not in ["title", "author", "genre"]:
        raise HTTPException(status_code=400, detail="Invalid sort field")
    return sorted(books, key=lambda x: x[sort_by])

@app.get("/books/page")
def paginate(
    page: int = Query(1, gt=0),
    limit: int = Query(3, gt=0, le=10)
):
    start = (page - 1) * limit
    return books[start:start + limit]

@app.get("/books/browse")
def browse(
    keyword: Optional[str] = None,
    page: int = Query(1, gt=0),
    limit: int = Query(3, gt=0, le=10)
):
    data = books
    if keyword:
        keyword = keyword.lower()
        data = [
            b for b in data
            if keyword in b["title"].lower()
            or keyword in b["author"].lower()
            or keyword in b["genre"].lower()
        ]
    start = (page - 1) * limit
    return data[start:start + limit]

@app.post("/books")
def add_book(data: NewBook, response: Response):
    global book_counter
    book = data.dict()
    book["id"] = book_counter
    books.append(book)
    book_counter += 1
    response.status_code = 201
    return book

@app.get("/books/{book_id}")
def get_book(book_id: int):
    book = find_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book

@app.put("/books/{book_id}")
def update_book(book_id: int, data: UpdateBook):
    book = find_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    for key, value in data.dict(exclude_unset=True).items():
        book[key] = value
    return book

@app.delete("/books/{book_id}")
def delete_book(book_id: int):
    book = find_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    books.remove(book)
    return {"message": "Deleted successfully"}

@app.post("/borrow")
def borrow(data: BorrowRequest):
    global record_counter
    book = find_book(data.book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    if not book["is_available"]:
        raise HTTPException(status_code=400, detail="Book not available")
    book["is_available"] = False
    record = {
        "record_id": record_counter,
        "member_name": data.member_name,
        "member_id": data.member_id,
        "book_id": data.book_id,
        "status": "borrowed",
        "due": calculate_due_date(data.borrow_days)
    }
    borrow_records.append(record)
    record_counter += 1
    return record

@app.post("/return/{book_id}")
def return_book(book_id: int):
    book = find_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    book["is_available"] = True
    for record in borrow_records:
        if record["book_id"] == book_id and record["status"] == "borrowed":
            record["status"] = "returned"
    return {"message": "Book returned successfully"}

@app.get("/history/{member_name}")
def history(member_name: str):
    return [
        r for r in borrow_records
        if member_name.lower() in r["member_name"].lower()
    ]

@app.post("/queue/add")
def add_queue(member_name: str, book_id: int):
    queue.append({"member": member_name, "book_id": book_id})
    return {"message": "Added to queue"}

@app.get("/queue")
def get_queue():
    return queue

@app.get("/stats")
def stats():
    return {
        "total_books": len(books),
        "total_borrowed": len([b for b in books if not b["is_available"]]),
        "queue_length": len(queue)
    }