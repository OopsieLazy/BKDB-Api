"""Pydantic schemas: the shape of JSON going in and out of the API.

Input and output are deliberately separate:

  BookCreate - what a client sends to create a book (POST body)
  BookUpdate - what a client sends to change some fields (PATCH body)
  BookRead   - what the API sends back (every GET/POST/PATCH response)

FastAPI validates request bodies against these classes before your endpoint
runs. Bad input gets a 422 naming the field; a database column added later
never leaks into responses unless it is added here on purpose.
"""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

# --- Dewey (output only) ----------------------------------------------------


class DivisionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    class_id: int

    @computed_field
    @property
    def code(self) -> str:
        """Zero-padded display code: 10 -> "010", 0 -> "000"."""
        return f"{self.id:03d}"


class DeweyClassRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    divisions: list[DivisionRead]

    @computed_field
    @property
    def code(self) -> str:
        return f"{self.id:03d}"


# --- Authors (output only) --------------------------------------------------


class AuthorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


# --- Books ------------------------------------------------------------------


class BookCreate(BaseModel):
    """The body of POST /api/books."""

    model_config = ConfigDict(
        # Trim spaces from every string first, so "   " counts as empty.
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "title": "The Joy of x",
                "synopsis": "A guided tour of math, from one to infinity.",
                "date_published": "2012-10-02",
                "author_name": "Steven Strogatz",
                "division_id": 510,
            }
        },
    )

    title: str = Field(min_length=1, max_length=300)
    synopsis: str | None = Field(default=None, max_length=5000)
    date_published: date | None = None
    # The client sends an author NAME; crud.py finds or creates the row.
    author_name: str = Field(min_length=1, max_length=200)
    # 0..990 covers every real division; the router checks that the row exists.
    division_id: int = Field(ge=0, le=990)


class BookUpdate(BaseModel):
    """The body of PATCH /api/books/{id}; send only fields you want to change."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str | None = Field(default=None, min_length=1, max_length=300)
    synopsis: str | None = Field(default=None, max_length=5000)
    date_published: date | None = None
    author_name: str | None = Field(default=None, min_length=1, max_length=200)
    division_id: int | None = Field(default=None, ge=0, le=990)

    # Required fields can be omitted in a PATCH, but sending explicit null is
    # rejected: a book cannot lose its title, author, or division.
    @field_validator("title", "author_name", "division_id")
    @classmethod
    def _not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value


class BookRead(BaseModel):
    """What the API returns for a book: real keys, nested author/division."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    synopsis: str | None
    date_published: date | None
    author: AuthorRead
    division: DivisionRead
    created_at: datetime
    updated_at: datetime | None
