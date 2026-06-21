import uvicorn
import sqlite3
from fastapi import FastAPI
from fastapi import Depends

app = FastAPI()


_book_table_ = '''CREATE TABLE IF NOT EXISTS book_store ( 
                    book_id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    division_id INTEGER,
                    book_title TEXT NOT NULL, 
                    book_synopsis TEXT,
                    date_published DATE,
                    author_id,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME,
                    FOREIGN KEY (author_id) REFERENCES author_information(author_id),
                    FOREIGN KEY (division_id) REFERENCES ddc_division(division_id)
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

_dewie_class_ = '''CREATE TABLE IF NOT EXISTS ddc_class (
                    class_id INTEGER PRIMARY KEY,
                    class_label TEXT NOT NULL
                   )'''

_dewie_div_ = '''CREATE TABLE IF NOT EXISTS ddc_division (
                    division_id INTEGER PRIMARY KEY,
                    class_id INTEGER NOT NULL,        
                    division_label TEXT NOT NULL,      
                    FOREIGN KEY (class_id) REFERENCES ddc_class(class_id)
                   )'''

_dewie_section_ = '''CREATE TABLE IF NOT EXISTS ddc_section (
                    section_id INTEGER PRIMARY KEY, 
                    division_id INTEGER NOT NULL,      
                    section_code TEXT NOT NULL,    
                    section_label TEXT NOT NULL,        
                    FOREIGN KEY (division_id) REFERENCES ddc_division(division_id)
                   )'''

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('bookshelf.db', check_same_thread=False, timeout=10)
        self.cursor = self.conn.cursor()
        self.create_table()

    def create_table(self):
        self.cursor.execute(_book_table_)
        self.cursor.execute(_dewie_class_)
        self.cursor.execute(_dewie_div_)
        self.cursor.execute(_dewie_section_)
        self.cursor.execute(_images_table_)
        self.cursor.execute(_author_table_)
        self.conn.commit()

        self.cursor.execute("SELECT COUNT(*) FROM ddc_class")
        if self.cursor.fetchone()[0] == 0:
            self.seed_dewie()

    def add_book(self, division_id, title, synop, date_published, auth_name):
        self.cursor.execute("SELECT author_id FROM author_information WHERE author_name = ?", (auth_name, ))
        row = self.cursor.fetchone()

        if row is not None:
            author_id = row[0]
        else:
            self.cursor.execute("INSERT INTO author_information (author_name) VALUES (?)", (auth_name, ))
            author_id = self.cursor.lastrowid

        self.cursor.execute("INSERT INTO book_store (division_id, book_title, book_synopsis, date_published, author_id) VALUES (?, ?, ?, ?, ?)",(division_id, title, synop, date_published, author_id))
        self.conn.commit()
        return self.cursor.lastrowid

    def delete_book(self, book_title):
        self.cursor.execute("DELETE FROM book_store WHERE book_title =?", (book_title,))
        self.conn.commit()

    def fetch_data(self):
        self.cursor.execute("SELECT * FROM book_store")
        return self.cursor.fetchall()

    def fetch_book(self, book_title):
        self.cursor.execute("""SELECT b.book_id, b.book_title, b.book_synopsis, b.date_published, a.author_name, d.division_id, d.division_label, c.class_id, c.class_label
                            FROM book_store b
                            JOIN author_information a ON b.author_id = a.author_id
                            JOIN ddc_division d ON b.division_id = d.division_id
                            JOIN ddc_class c ON d.class_id = c.class_id
                            WHERE b.book_title = ?""", (book_title, ))
        return self.cursor.fetchall()

    def fetch_authors(self):
        self.cursor.execute("""SELECT author_name FROM author_information""",)
        return self.cursor.fetchall()

    def get_all(self):
        self.cursor.execute('''SELECT c.class_id, c.class_label, d.division_id, d.division_label FROM ddc_class c JOIN ddc_division d ON c.class_id = d.class_id ORDER BY c.class_id, d.division_id''')
        return self.cursor.fetchall()

    def seed_dewie(self):
        # Seed Dewey Classes (000–900)
        class_seed = [(0, "General Works"), (100, "Philosophy and Psychology"), (200, "Religion"), (300, "Social Sciences"), (400, "Language"),
                    (500, "Science"), (600, "Technology"), (700, "Arts and Recreation"), (800, "Literature"), (900, "History and Geography")]
        self.cursor.executemany("INSERT INTO ddc_class (class_id, class_label) VALUES (?, ?)", class_seed)

        # Seed Divisions: 10,20,30 etc #
        division_seed = [
            # 000s
            (0, 0, "Computer Science, Knowledge, and Systems"),
            (10, 0, "Bibliographies"),
            (20, 0, "Library and Information Sciences"),
            (30, 0, "Encyclopedias and Books of Facts"),
            (40, 0, "Unassigned"),
            (50, 0, "Magazines, Journals and Serials"),
            (60, 0, "Associations, Organizations and Museums"),
            (70, 0, "News Media, Journalism and Publishing"),
            (80, 0, "Quotations"),
            (90, 0, "Manuscripts and Rare Books"),

            # 100s
            (100, 100, "Philosophy"),
            (110, 100, "Metaphysics"),
            (120, 100, "Epistemology"),
            (130, 100, "Parapsychology and Occultism"),
            (140, 100, "Philosophical Schools of Thought"),
            (150, 100, "Psychology"),
            (160, 100, "Philosophical Logic"),
            (170, 100, "Ethics"),
            (180, 100, "Ancient, Medieval and Eastern Philosophy"),
            (190, 100, "Modern Western Philosophy"),

            # 200s
            (200, 200, "Religion"),
            (210, 200, "The Bible and Christianity"),
            (220, 200, "Classical Religion (Greek and Roman)"),
            (230, 200, "Germanic Religion"),
            (240, 200, "Religions of Indic Origin"),
            (250, 200, "Zoroastrianism"),
            (260, 200, "Judaism"),
            (270, 200, "Islam, Babism and Bahai Faith"),
            (280, 200, "Formerly Mormonism"),
            (290, 200, "Other Religions"),

            # 300s
            (300, 300, "Social Sciences, Sociology and Anthropology"),
            (310, 300, "Statistics"),
            (320, 300, "Political Science"),
            (330, 300, "Economics"),
            (340, 300, "Law"),
            (350, 300, "Public Administration and Military Science"),
            (360, 300, "Social Problems and Social Services"),
            (370, 300, "Education"),
            (380, 300, "Commerce, Communications and Transportation"),
            (390, 300, "Customs, Etiquette and Folklore"),

            # 400s
            (400, 400, "Language"),
            (410, 400, "Linguistics"),
            (420, 400, "English and Old English Languages"),
            (430, 400, "German and Related Languages"),
            (440, 400, "French and Related Languages"),
            (450, 400, "Italian, Romanian and Related Languages"),
            (460, 400, "Spanish, Portuguese and Galician"),
            (470, 400, "Latin and Italic Languages"),
            (480, 400, "Classical and Modern Greek Languages"),
            (490, 400, "Other Languages"),

            # 500s
            (500, 500, "Science"),
            (510, 500, "Mathematics"),
            (520, 500, "Astronomy"),
            (530, 500, "Physics"),
            (540, 500, "Chemistry"),
            (550, 500, "Earth Sciences and Geology"),
            (560, 500, "Fossils and Prehistoric Life"),
            (570, 500, "Biology"),
            (580, 500, "Plants"),
            (590, 500, "Animals (Zoology)"),

            # 600s
            (600, 600, "Technology"),
            (610, 600, "Medicine and Health"),
            (620, 600, "Engineering"),
            (630, 600, "Agriculture"),
            (640, 600, "Home and Family Management"),
            (650, 600, "Management and Public Relations"),
            (660, 600, "Chemical Engineering"),
            (670, 600, "Manufacturing"),
            (680, 600, "Manufacture for Specific Uses"),
            (690, 600, "Construction of Buildings"),

            # 700s
            (700, 700, "Arts"),
            (710, 700, "Area Planning and Landscape Architecture"),
            (720, 700, "Architecture"),
            (730, 700, "Sculpture, Ceramics and Metalwork"),
            (740, 700, "Graphic Arts and Decorative Arts"),
            (750, 700, "Painting"),
            (760, 700, "Printmaking and Prints"),
            (770, 700, "Photography, Computer Art, Film and Video"),
            (780, 700, "Music"),
            (790, 700, "Sports, Games and Entertainment"),

            # 800s
            (800, 800, "Literature, Rhetoric and Criticism"),
            (810, 800, "American Literature in English"),
            (820, 800, "English and Old English Literatures"),
            (830, 800, "German and Related Literatures"),
            (840, 800, "French Literature"),
            (850, 800, "Italian, Romanian and Related Literatures"),
            (860, 800, "Spanish, Portuguese and Galician Literatures"),
            (870, 800, "Latin and Italic Literatures"),
            (880, 800, "Classical and Modern Greek Literatures"),
            (890, 800, "Other Literatures"),

            # 900s
            (900, 900, "History"),
            (910, 900, "Geography and Travel"),
            (920, 900, "Biography and Genealogy"),
            (930, 900, "History of Ancient World"),
            (940, 900, "History of Europe"),
            (950, 900, "History of Asia"),
            (960, 900, "History of Africa"),
            (970, 900, "History of North America"),
            (980, 900, "History of South America"),
            (990, 900, "History of Other Areas")]
        self.cursor.executemany("INSERT INTO ddc_division (division_id, class_id, division_label) VALUES (?, ?, ?)", division_seed)

        # Add Section Later If Needed #
        section_seed = []
        if section_seed:
            self.cursor.executemany("INSERT INTO ddc_section (section_id, division_id, section_code, section_label) VALUES (?, ?, ?, ?)", section_seed)

        self.conn.commit()

    def close_func(self):
        self.conn.close()


def get_db():
    db = Database()
    return db

@app.get("/")
def root():
    return {f"message: {'Type Book/{title} or look at authors in the /authors section. Title is the book you wish to search for'}"}

@app.get("/dewie")
def root(db = Depends(get_db)):
    lines = db.get_all()
    return {"message": lines}

@app.get("/books")
def root(db = Depends(get_db)):
    lines = db.fetch_data()
    return {"message": lines}

@app.get("/authors")
def root(db = Depends(get_db)):
    lines = db.fetch_authors()
    return {"author": lines}

    # Searches and Deletions

# Type title after books to find book
@app.get("/books/{title}")
def root(title: str, db = Depends(get_db)):
    book = db.fetch_book(title)
    return {"book": book}

    # NEEDS REPAIRS --> POST METHOD AND FRONTEND TO BOOT: REACT TAILWIND? #
@app.get("/add/{division_id, title, synop, date_published, auth_name}")
def root(division_id: str, title, synop: str, date_published: str, auth_name: str, db = Depends(get_db)):
    db.add_book(division_id, title, synop, date_published, auth_name)
    return {f"Book added: {title}"}

# Type title name after delete to remove #
@app.get("/delete/{title}")
def root(title: str, db = Depends(get_db)):
    db.delete_book(title)
    return {"deleted": title}


if __name__ == "__main__":
    # db = Database()
    # db.add_book(510, 'Second book', 'test', '2023-03-01', 'Zash')
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)


# or use "python -m uvicorn main:app --reload" to run the server locally #

# ---- Code Snippets For Later ---- #

 # For app.get fetchall #
    # self.cursor.execute("SELECT id, task, message FROM tasks")
    # return self.cursor.fetchall()