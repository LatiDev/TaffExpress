import random

import ollama
from django.conf import settings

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

MAIL_TONE = "Reformulate this text in casual and polite in belgian french"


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
