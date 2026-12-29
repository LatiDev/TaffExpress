import random

import ollama
from django.conf import settings
from django.utils import timezone

COLORS = [
    "5F9EA0", "4682B4", "6495ED", "00BFFF", "1E90FF", "4169E1", "0000FF", "0000CD",
    "00008B", "000080", "191970", "A52A2A", "A0522D", "8B4513", "000000", "2F4F4F",
    "708090", "778899", "006400", "008000", "228B22",
]

FILENAMES = [
    "cv.pdf",
    "cvV{version}{company}.pdf",
    "cv_V{version}_{company}.pdf",
    "CV_V{version}_{company}.pdf",
    "cv_{year}_{company}.pdf",
    "cv{year}{company}.pdf",
]

TITLES = [
    "Candidature spontanée – {job}",
    "Candidature spontanée – {company}",
    "Candidature spontanée au sein de {company}",
    "Candidature spontanée – Profil {company}",
    "{job} – Candidature spontanée",
    "Recherche d’opportunité – {job}",
    "Profil {job} disponible pour de nouvelles opportunités",
    "À la recherche d’une opportunité en {job}",
]

RESUME_TONE = "In a resume context, reformulate this text in professional/polite in belgian french"
MAIL_TONE = "Reformulate this text in casual and polite in belgian french"


def random_color() -> str:
    return random.choice(COLORS)


def filename_variation(company: str) -> str:
    slug = company.strip().title().replace(" ", "_").replace("/", "-").replace("\\", "-")

    return random.choice(FILENAMES).format(
        company=slug,
        version=random.randint(1, 10),
        year=timezone.localdate().strftime("%y"),
    )


def title_variation(company: str, job: str) -> str:
    return random.choice(TITLES).format(company=company.strip().title(), job=job.strip().title())


def rephrase(instruction: str, text: str) -> str:
    prompt = (
        f"{instruction} : {text}.\n"
        "Output only the text and nothing else.\n"
        "This text is meant for direct use, do not output a template to be filled."
    )
    response = ollama.Client(host=settings.OLLAMA_URL, timeout=120).chat(
        model=settings.OLLAMA_MODEL,
        messages=[{"role": "user", "content": prompt}],
        options={"num_thread": 1},
    )

    return response.message.content.strip()
