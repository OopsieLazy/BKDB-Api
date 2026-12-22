"""Dewey Decimal seed data (DDC 23 summary labels), loaded on first startup.

Each line is a tuple: (number, label) for classes, or
(division number, class number, label) for divisions. Data is grouped by
hundreds so it is easy to scan and extend later.

The original seed had the 290-299 *section* labels pasted into divisions
220-290. Those are corrected here: 220 is "The Bible", 290 is "Other
Religions", and so on. Sections stay empty until the M5 Dewey work.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import DeweyClass, DeweyDivision

DEWEY_CLASSES: list[tuple[int, str]] = [
    (0, "Computer Science, Information and General Works"),
    (100, "Philosophy and Psychology"),
    (200, "Religion"),
    (300, "Social Sciences"),
    (400, "Language"),
    (500, "Science"),
    (600, "Technology"),
    (700, "Arts and Recreation"),
    (800, "Literature"),
    (900, "History and Geography"),
]

DEWEY_DIVISIONS: list[tuple[int, int, str]] = [
    # 000s
    (0, 0, "Computer Science, Knowledge and Systems"),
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
    # 200s (corrected: divisions, not the old 29x section labels)
    (200, 200, "Religion"),
    (210, 200, "Philosophy and Theory of Religion"),
    (220, 200, "The Bible"),
    (230, 200, "Christianity and Christian Theology"),
    (240, 200, "Christian Practice and Observance"),
    (250, 200, "Christian Pastoral Practice and Religious Orders"),
    (260, 200, "Christian Organization, Social Work and Worship"),
    (270, 200, "History of Christianity"),
    (280, 200, "Christian Denominations"),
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
    (840, 800, "French and Related Literatures"),
    (850, 800, "Italian, Romanian and Related Literatures"),
    (860, 800, "Spanish, Portuguese and Galician Literatures"),
    (870, 800, "Latin and Italic Literatures"),
    (880, 800, "Classical and Modern Greek Literatures"),
    (890, 800, "Other Literatures"),
    # 900s
    (900, 900, "History"),
    (910, 900, "Geography and Travel"),
    (920, 900, "Biography and Genealogy"),
    (930, 900, "History of the Ancient World"),
    (940, 900, "History of Europe"),
    (950, 900, "History of Asia"),
    (960, 900, "History of Africa"),
    (970, 900, "History of North America"),
    (980, 900, "History of South America"),
    (990, 900, "History of Other Areas"),
]


def seed_dewey(db: Session) -> None:
    """Fill the Dewey tables if they are empty; safe to call on every startup."""
    # If classes already exist, assume the seed ran before and leave the data
    # alone (the owner may have edited labels or added sections later).
    if db.scalar(select(func.count()).select_from(DeweyClass)):
        return

    db.add_all(DeweyClass(id=class_id, label=label) for class_id, label in DEWEY_CLASSES)
    # Write classes first because every division points at one.
    db.flush()
    db.add_all(
        DeweyDivision(id=division_id, class_id=class_id, label=label)
        for division_id, class_id, label in DEWEY_DIVISIONS
    )
    db.commit()
