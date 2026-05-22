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
                    ddc_div,
                    ddc_section TEXT,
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

        self.cursor.execute("SELECT COUNT(*) FROM dewie_catalog")
        if self.cursor.fetchone()[0] == 0:
            self.seed_dewie()

    def add_book(self, ddc_id, title, synop, date_published, auth_name):
        self.cursor.execute("SELECT author_id FROM author_information WHERE author_name = ?", (auth_name, ))
        row = self.cursor.fetchone()

        if row is not None:
            author_id = row[0]
        else:
            self.cursor.execute("INSERT INTO author_information (author_name) VALUES (?)", (auth_name, ))
            author_id = self.cursor.lastrowid

        self.cursor.execute("INSERT INTO book_store (ddc_id, book_title, book_synopsis, date_published, author_id) VALUES (?, ?, ?, ?, ?)",(ddc_id, title, synop, date_published, author_id))
        self.conn.commit()
        return self.cursor.lastrowid

    def delete_book(self):
        pass

    def fetch_data(self):
        self.cursor.execute("SELECT * FROM book_store")
        return self.cursor.fetchall()

    def fetch_book(self, book_title):
        self.cursor.execute("SELECT b.*, a.author_name FROM book_store b JOIN author_information a on b.author_id = a.author_id WHERE book_title = ?", (book_title, ))
        return self.cursor.fetchall()

    def get_all(self):
        self.cursor.execute('''SELECT ddc_class, ddc_label FROM dewie_catalog''')
        return self.cursor.fetchall()

    def seed_dewie(self):
        _dewie_seed_ = [(0, None, None, 'General Works'), (0, 0, None, 'Computer Science, Knowledge, and Systems'), (0, 10, None, 'Bibliographies'), (0, 20, None, 'Library and Information Sciences'), (0, 30, None, 'Encyclopedias and Books of Facts'), (0, 40, None, 'Unassigned'), (0, 50, None, 'Magazines, Journals and Serials'), (0, 60, None, 'Associations, Organizations and Museums'), (0, 70, None, 'News Media, Journalism and Publishing'), (0, 80, None, 'Quotations'), (0, 90, None, 'Manuscripts and Rare Books'),
                        (100, None, None, 'Philosophy and Psychology'), (100, 100, None, 'Philosophy'), (100, 110, None, 'Metaphysics'), (100, 120, None, 'Epistemology'), (100, 130, None, 'Parapsychology and Occultism'), (100, 140, None, 'Philosophical Schools of Thought'), (100, 150, None, 'Psychology'), (100, 160, None, 'Philosophical Logic'), (100, 170, None, 'Ethics'), (100, 180, None, 'Ancient, Medieval and Eastern Philosophy'), (100, 190, None, 'Modern Western Philosophy (19th-20th Century)'),
                        (200, None, None, 'Religion'), (200, 200, None, 'Religion'), (200, 210, None, 'The Bible and Christianity'), (200, 220, None, 'Classical Religion (Greek and Roman)'), (200, 230, None, 'Germanic Religion'), (200, 240, None, 'Religions of Indic Origin'), (200, 250, None, 'Zoroastrianism (Mazdaism, Parseeism)'), (200, 260, None, 'Judiasm'), (200, 270, None, 'Islam, Babism and Bahai Faith'), (200, 280, None, 'No Longer Used (Formerly Mormonism)'), (200, 290, None, 'Other Religions'),
                        (300, None, None, 'Social Sciences'), (300, 300, None, 'Social Sciences, Sociology nd Anthropology'), (300, 310, None, 'Statistics'), (300, 320, None, 'Political Science'), (300, 330, None, 'Economics'), (300, 340, None, 'Law'), (300, 350, None, 'Public Administration and Military Science'), (300, 360, None, 'Social Problems and Social Services'), (300, 370, None, 'Education'), (300, 380, None, 'Commerce, Communications and Transportation'), (300, 390, None, 'Customs, Etiquette and Folklore'),
                        (400, None, None, 'Language'), (400, 400, None, 'Language'), (400, 410, None, 'Linguistics'), (400, 420, None, 'English and Old English Languages'), (400, 430, None, 'German and Related Languages'), (400, 440, None, 'French and Related Languages'), (400, 450, None, 'Italian, Romanian and Related Languages'), (400, 460, None, 'Spanish, Portuguese and Galician'), (400, 470, None, 'Latin and Italic Languages'), (400, 480, None, 'Classical and Mordern Greek Languages'), (400, 490, None, 'Other Languages'),
                        (500, None, None, 'Science'), (500, 500, None, 'Science'),  (500, 510, None, 'Mathematics'), (500, 520, None, 'Astronomy'), (500, 530, None, 'Physics'), (500, 540, None, 'Chemistry'), (500, 550, None, 'Earth Sciences and Geology'), (500, 560, None, 'Fossils and Prehistoric Life'), (500, 570, None, 'Biology'), (500, 580, None, 'Plants'), (500, 590, None, 'Animals (Zoology)'),
                        (600, None, None, 'Technology'), (600, 600, None, 'Technology'), (600, 610, None, 'Medicine and Health'), (600, 620, None, 'Engineering'), (600, 630, None, 'Agriculture'), (600, 640, None, 'Home and Family Management'), (600, 650, None, 'Management and Public Relations'), (600, 660, None, 'Chemical Engineering'), (600, 670, None, 'Manufacturing'), (600, 680, None, 'Manufacture for Specific Uses'), (600, 690, None, 'Construction of Buildings'),
                        (700, None, None, 'Arts and Recreation'), (700, 700, None, 'Arts'), (700, 710, None, 'Area Planning and Landscape Architecture'), (700, 720, None, 'Architecture'), (700, 730, None, 'Sculpture, Ceramics and Metalwork'), (700, 740, None, 'Graphic Arts and Decorative Arts'), (700, 750, None, 'Painting'), (700, 760, None, 'Printmaking and Prints'), (700, 770, None, 'Photography, Computer Art, Film and Video'), (700, 780, None, 'Music'), (700, 790, None, 'Sports, Games and Entertainment'),
                        (800, None, None, 'Literature'), (800, 800, None, 'Literature, Rhetoric and Criticism'), (800, 810, None, 'American Literature In English'), (800, 820, None, 'English and Old English Literatures'), (800, 830, None, 'German and Related Literatures'), (800, 840, None, 'French Literature and Literatures of Related Romance Languages'), (800, 850, None, 'Italian, Romanian and Related Literatures'), (800, 860, None, 'Spanish, Portuguese and Galician Languages'), (800, 870, None, 'Latin and Italic Literatures'), (800, 880, None, 'Classical and Modern Greek Literatures'), (800, 890, None, 'Other Literatures'),
                        (900, None, None, 'History and Geography'), (900, 900, None, 'History'), (900, 910, None, 'Geography and Travel'), (900, 920, None, 'Biography and Genealogy'), (900, 930, None, 'History of Ancient World (To C. 499)'), (900, 940, None, 'History of Europe'), (900, 950, None, 'History of Asia'), (900, 960, None, 'History of Africa'), (900, 970, None, 'History of North America'), (900, 980, None, 'History of South America'), (900, 990, None, 'History of Other Areas')]

        self.cursor.executemany("INSERT INTO dewie_catalog (ddc_class, ddc_div, ddc_section, ddc_label) VALUES (?, ?, ?, ?)", _dewie_seed_)
        self.conn.commit()

    def close_func(self):
        self.conn.close()


def get_db():
    db = Database()
    return db

@app.get("/")
def root():
    return {f"message: {'The Beginning'}"}

@app.get("/dewie")
def root(db = Depends(get_db)):
    lines = db.get_all()
    return {f"message: {lines}"}

@app.get("/books")
def root(db = Depends(get_db)):
    lines = db.fetch_data()
    return {f"message: {lines}"}

@app.get("/books/{title}")
def root(title: str, db = Depends(get_db)):
    book = db.fetch_book(title)
    return {"book": book}

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)


# or use "python -m uvicorn main:app --reload" to run the server locally #

# ---- Code Snippets For Later ---- #

 # For app.get fetchall #
    # self.cursor.execute("SELECT id, task, message FROM tasks")
    # return self.cursor.fetchall()