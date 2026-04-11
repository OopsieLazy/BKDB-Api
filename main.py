import uvicorn
import sqlite3
from fastapi import FastAPI
from fastapi import Depends
app = FastAPI()


_book_table_ = '''CREATE TABLE IF NOT EXISTS book_store ( 
                    book_id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    ddc_id INTEGER,
                    book_title TEXT NOT NULL, 
                    book_synopsis TEXT,
                    date_published DATE,
                    author_id,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME,
                    FOREIGN KEY (author_id) REFERENCES author_information(author_id),
                    FOREIGN KEY (ddc_id) REFERENCES dewie_catalog(ddc_id)
                    )'''

_images_table_ = '''CREATE TABLE IF NOT EXISTS images ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    image_path TEXT NOT NULL, 
                    book_id INTEGER NOT NULL,
                    FOREIGN KEY (book_id) REFERENCES book_store(book_id)
                    )'''

_author_table_ = '''CREATE TABLE IF NOT EXISTS author_information (
                    author_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    author_name TEXT NOT NULL
                    )'''

_dewie_table_ = '''CREATE TABLE IF NOT EXISTS dewie_catalog (
                    ddc_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ddc_class INTEGER NOT NULL, 
                    ddc_div INTEGER NOT NULL,
                    ddc_section TEXT NOT NULL,
                    ddc_label TEXT NOT NULL
                   )'''

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('bookshelf.db', check_same_thread=False, timeout=10)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute(_book_table_)
        self.cursor.execute(_dewie_table_)
        self.cursor.execute(_images_table_)
        self.cursor.execute(_author_table_)
        self.conn.commit()

    def insert_table(self, task, message):
        pass
        # insertion = '''INSERT INTO tasks (task, message) VALUES (?, ?)'''
        # self.cursor.execute(insertion, (task, message))
        # self.conn.commit()

    def add_book(self):
        pass

    def delete_book(self):
        pass

    def fetch_data(self):
        pass

    def get_all(self):
        pass
        # self.cursor.execute("SELECT id, task, message FROM tasks")
        # return self.cursor.fetchall()

    def close_func(self):
        self.conn.close()



def get_db():
    db = Database()
    return db

@app.get("/")
def root(db = Depends(get_db)):
    lines = db.get_all()
    return {f"message: {lines}"}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

# or use "python -m uvicorn main:app --reload" to run the server locally #