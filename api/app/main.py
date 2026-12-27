import csv
import dataclasses
import datetime
import hashlib
import json
import pathlib
import random
import shutil
import subprocess
import tempfile
import typing

import jinja2
import psycopg2
import psycopg2.extensions
import pymupdf
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

ASSETS = pathlib.Path(__file__).parent.parent / "assets"
RESUME_DATA = "resume.json"
RESUME_TEMPLATE = "resume.tex"
RESUME_PHOTO = "photo-resume.jpg"

app = FastAPI()

Variation = typing.Optional[typing.Callable[[], str]]
TexSafeUrl = typing.Annotated[str, Field(pattern=r"^[^\\{}^]*$")]


@dataclasses.dataclass
class Experience:
    title: str
    company: str
    date: str
    learnings: list[str]


@dataclasses.dataclass
class Hobby:
    title: str
    description: str
    link: TexSafeUrl
    technologies: list[str]


@dataclasses.dataclass
class TemplateParams:
    sidebar_bg_color: str
    title_block_color: str
    content_block_color: str
    contacts: dict[str, str]
    qualities: str
    skills: list[str]
    about: str
    fullname: str
    job: str
    experiences: list[Experience]
    trainings: list[Experience]
    hobbies: list[Hobby]

    def __post_init__(self) -> None:
        self.contacts = {key.title(): value for key, value in self.contacts.items()}


def parse_to_template(data: dict[str, typing.Any]) -> TemplateParams:
    return TemplateParams(
        sidebar_bg_color=data["sidebar_bg_color"],
        title_block_color=data["title_block_color"],
        content_block_color=data["content_block_color"],
        contacts=data["contacts"],
        qualities=data["qualities"],
        skills=data["skills"],
        about=data["about"],
        fullname=data["fullname"],
        job=data["job"],
        experiences=[Experience(**value) for value in data["experiences"]],
        trainings=[Experience(**value) for value in data["trainings"]],
        hobbies=[Hobby(**value) for value in data["hobbies"]],
    )


@dataclasses.dataclass
class CompanyDB:
    number: str
    name: str
    city: str
    classification: str
    size: int
    job: str
    email: str

@dataclasses.dataclass
class CompanyFindDTO:
    number: str

@dataclasses.dataclass
class CompanyFetchDTO:
    number: str

@dataclasses.dataclass
class CompanyInsertDTO:
    number: str
    name: str
    city: str
    classification: str
    size: int
    job: str
    email: str

@dataclasses.dataclass
class CompanyEnsureDTO:
    number: str
    name: str
    city: str
    classification: str
    size: int
    job: str
    email: str

@dataclasses.dataclass
class ApplicationDB:
    id_: int
    title: str
    mail: str
    sent_at: datetime.datetime
    company_id: str

@dataclasses.dataclass
class ApplicationInsertDTO:
    title: str
    mail: str
    sent_at: float
    company_id: str

@dataclasses.dataclass
class ApplicationHasSendDTO:
    company_id: str

@dataclasses.dataclass
class FileDB:
    id_: int
    filename: str
    hash_: str
    application_id: int

@dataclasses.dataclass
class FileInsertDTO:
    filename: str
    hash_: str
    application_id: int

@dataclasses.dataclass
class FetchCompanyException(Exception):
    number: str
    message: str

@dataclasses.dataclass
class InsertCompanyException(Exception):
    number: str
    message: str

@dataclasses.dataclass
class FindApplicationException(Exception):
    id_: str
    message: str

@dataclasses.dataclass
class InsertApplicationException(Exception):
    mail: str
    message: str

@dataclasses.dataclass
class LatestApplicationException(Exception):
    message: str

@dataclasses.dataclass
class InsertFileException(Exception):
    hash_: str
    message: str


class Health(BaseModel):
    status: str


class PdfResponse(Response):
    media_type = "application/pdf"


def latex_escape(value: object) -> str:
    repl = {
        '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_',
        '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}',
        '^': r'\textasciicircum{}', '\\': r'\textbackslash{}',
    }
    return ''.join(repl.get(c, c) for c in str(value))


def watermark_pdf(src: pathlib.Path, dst: pathlib.Path, text: str, fontsize: int) -> None:
    doc = pymupdf.open(src)
    tw = pymupdf.get_text_length(text, fontname="helv", fontsize=fontsize)
    step_x, step_y = tw + 40, fontsize + 90

    for page in doc:
        r = page.rect
        dm = page.derotation_matrix

        row = 0
        y = -r.height
        while y < r.height * 2:
            x = -r.width + (step_x / 2 if row % 2 else 0)
            while x < r.width * 2:
                p = pymupdf.Point(x, y) * dm
                page.insert_text(
                    p, text,
                    fontsize=fontsize, fontname="helv",
                    color=(0.5, 0.5, 0.5), fill_opacity=0.2,
                    morph=(p, pymupdf.Matrix(0)),
                    overlay=True,
                )
                x += step_x
            y += step_y
            row += 1

    doc.save(dst)


def filename_variation(company: str) -> str:
    version = lambda: str(random.randint(1, 10))
    date = lambda: str(26)
    enterprise = lambda: company.lower().strip().title().replace(" ", "_")

    examples: list[tuple[str, Variation, Variation]] = [
        ("cv.pdf", None, None),
        ("cvVXXYY.pdf", version, enterprise),
        ("cv_VXX_YY.pdf", version, enterprise),
        ("CV_VXX_YY.pdf", version, enterprise),
        ("cv_20XX_YY.pdf", date, enterprise),
        ("cv20XXYY.pdf", date, enterprise)
    ]
    
    template, ver_fn, enter_fn = examples[random.randint(0, len(examples) - 1)]

    if ver_fn:
        template = template.replace("XX", ver_fn())

    if enter_fn:
        template = template.replace("YY", enter_fn())

    return template

def title_variation(company: str, job: str) -> str:
    expertise = lambda: job.lower().strip().title()
    enterprise = lambda: company.lower().strip().title()

    examples: list[tuple[str, Variation, Variation]] = [
        ("Candidature spontanée – XX", expertise, None),
        ("Candidature spontanée – YY", None, enterprise),
        ("Candidature spontanée au sein de YY", None, enterprise),
        ("Candidature spontanée – Profil YY", None, enterprise),
        ("XX – Candidature spontanée", expertise, None),
        ("Recherche d’opportunité – XX", expertise, None),
        ("Profil XX disponible pour de nouvelles opportunités", expertise, None),
        ("À la recherche d’une opportunité en XX", expertise, None)
    ]

    template, exp_fn, enter_fn = examples[random.randint(0, len(examples) - 1)]

    if exp_fn:
        template = template.replace("XX", exp_fn())

    if enter_fn:
        template = template.replace("YY", enter_fn())

    return template

def hash_file(filename: str) -> str:
    return hashlib.sha256(open(filename, "rb").read()).hexdigest()

def smart_load(filepath: str | pathlib.Path) -> typing.Any:
    path = pathlib.Path(filepath)

    if not path.exists():
        return None

    if path.match("*.json"):
        return json.loads(path.read_text(encoding="UTF-8"))

    elif path.match("*.csv"):
        with open(path, 'r', encoding="UTF-8", newline='') as file:
            reader = csv.reader(file)
            next(reader)
            return [row for row in reader]

    elif path.match("*.txt"):
        return path.read_text(encoding="UTF-8")

    elif path.match("*.tex"):
        return path.read_text(encoding="UTF-8")

    else:
        raise NotImplementedError(f"{path} extension not supported")

def smart_loads(to: list[str | pathlib.Path]) -> tuple[list[typing.Any], list[typing.Any]]:
    success, fail = [], []
    
    for file in to:
        load = smart_load(file)
        if not load:
            fail.append(load)
            continue

        success.append(load)

    return success, fail

def find_company(
    cursor: psycopg2.extensions.cursor, 
    dto: CompanyFindDTO
) -> typing.Optional[CompanyDB]:
    try:
        cursor.execute(
            """
            SELECT *
            FROM company
            WHERE number = %s;
            """, 
            (
                dto.number,
            )
        )

        data = cursor.fetchone()
    except Exception:
        return None

    return CompanyDB(*data) if data else None

def fetch_company(
    cursor: psycopg2.extensions.cursor, 
    dto: CompanyFetchDTO
) -> CompanyDB:
    try:
        cursor.execute(
            """
            SELECT *
            FROM company
            WHERE number = %s;
            """, 
            (
                dto.number,
            )
        )

        data = cursor.fetchone()
    except psycopg2.Error as error:
        raise FetchCompanyException(
            dto.number, 
            f"database error while finding company {dto.number}"
        )  from error

    if not data:
        raise FetchCompanyException(
            dto.number, 
            f"company {dto.number} not found"
        )
    
    return CompanyDB(*data)
    

def insert_company(
    cursor: psycopg2.extensions.cursor, 
    dto: CompanyInsertDTO
) -> CompanyDB:
    try:
        cursor.execute(
            """
            INSERT INTO company (number, name, city, classification, size, job, email) 
            VALUES (%s, %s, %s, %s, %s, %s, %s) 
            RETURNING *;
            """, 
            (
                dto.number, 
                dto.name, 
                dto.city, 
                dto.classification,
                dto.size, 
                dto.job, 
                dto.email
            )
        )

        data = cursor.fetchone()
    except psycopg2.Error as error:
        raise InsertCompanyException(
            dto.number, 
            f"database error while inserting company {dto.number}"
        )  from error

    if not data:
        raise InsertCompanyException(
            dto.number, 
            f"couldn't insert company {dto.number}"
        )
    
    return CompanyDB(*data)

def ensure_company(
    cursor: psycopg2.extensions.cursor, 
    dto: CompanyEnsureDTO
) -> CompanyDB:
    company = find_company(
        cursor, 
        CompanyFindDTO(
            dto.number
        )
    )
    
    if company:
        return company

    company = insert_company(
        cursor, 
        CompanyInsertDTO(
            dto.number,
            dto.name,
            dto.city,
            dto.classification,
            dto.size,
            dto.job,
            dto.email
        )
    )

    return company

def insert_application(
    cursor: psycopg2.extensions.cursor, 
    dto: ApplicationInsertDTO
) -> ApplicationDB:
    try:    
        cursor.execute(
            """
            INSERT INTO application (title, mail, sent_at, company_id) 
            VALUES (%s, %s, %s, %s)
            RETURNING *;
            """,
            (
                dto.title, 
                dto.mail, 
                datetime.datetime.fromtimestamp(dto.sent_at, datetime.UTC), 
                dto.company_id
            )
        )

        data = cursor.fetchone()
    except psycopg2.Error as error:
        raise InsertApplicationException(
            dto.mail, 
            f"database error while inserting application at {dto.mail}"
        )  from error

    if not data:
        raise InsertApplicationException(
            dto.mail, 
            f"couldn't insert application at {dto.mail}"
        )
    
    return ApplicationDB(*data)

def has_send_application(
    cursor: psycopg2.extensions.cursor,
    dto: ApplicationHasSendDTO
) -> typing.Optional[ApplicationDB]:
    try:
        cursor.execute(
            """
            SELECT *
            FROM application
            WHERE company_id = %s;
            """, 
            (
                dto.company_id,
            )
        )

        data = cursor.fetchone()
    except Exception:
        return None

    return ApplicationDB(*data) if data else None

def latest_application(
    cursor: psycopg2.extensions.cursor, 
) -> typing.Optional[ApplicationDB]:
    try:
        cursor.execute(
            """
            SELECT *
            FROM application
            ORDER BY id DESC
            LIMIT 1;
            """
        )

        data = cursor.fetchone()
    except psycopg2.Error:
        return None

    return ApplicationDB(*data) if data else None

def insert_file(
    cursor: psycopg2.extensions.cursor,
    dto: FileInsertDTO
) -> FileDB:
    try:
        cursor.execute(
            """
            INSERT INTO file (filename, hash, application_id) 
            VALUES (%s, %s, %s)
            RETURNING *;
            """,
            (
                str(dto.filename), 
                dto.hash_, 
                dto.application_id,
            )
        )

        data = cursor.fetchone()
    except psycopg2.Error as error:
        raise InsertFileException(
            dto.hash_, 
            f"database error while inserting file {dto.filename}"
        )  from error

    if not data:
        raise InsertFileException(
            dto.hash_,
            f"database error while inserting file {dto.filename}"
        )
    
    return FileDB(*data)

def to_assets(filename: str | pathlib.Path) -> pathlib.Path:
    return ASSETS / filename


@app.get("/health")
def health() -> Health:
    return Health(status="ok")


def create_resume_pdf(params: TemplateParams) -> PdfResponse:
    env = jinja2.Environment(
        block_start_string=r'\BLOCK{',
        block_end_string='}',
        variable_start_string=r'\VAR{',
        variable_end_string='}',
        comment_start_string=r'\#{',
        comment_end_string='}',
        trim_blocks=True,
        autoescape=False,
    )
    env.filters['tex'] = latex_escape
    template = env.from_string((ASSETS / RESUME_TEMPLATE).read_text(encoding="utf-8"))

    with tempfile.TemporaryDirectory() as folder:
        build = pathlib.Path(folder)
        shutil.copy(ASSETS / RESUME_PHOTO, build)
        tex = build / "resume.tex"
        tex.write_text(template.render(dataclasses.asdict(params)), encoding="utf-8")

        try:
            for _ in range(2):
                subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", tex.name],
                    cwd=build,
                    check=True,
                    timeout=60,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
        except subprocess.CalledProcessError as error:
            raise HTTPException(status_code=422, detail="LaTeX compilation failed") from error

        return PdfResponse(tex.with_suffix(".pdf").read_bytes())


@app.post("/resumes", response_class=PdfResponse)
def create_default_resume() -> PdfResponse:
    data = json.loads((ASSETS / RESUME_DATA).read_text(encoding="utf-8"))

    return create_resume_pdf(parse_to_template(data))


@app.post("/resumes/custom", response_class=PdfResponse)
def create_custom_resume(params: TemplateParams) -> PdfResponse:
    return create_resume_pdf(params)
