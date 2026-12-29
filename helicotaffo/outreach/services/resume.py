import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import jinja2
import pymupdf

from outreach.exceptions import MissingConfiguration, ResumeRenderError
from outreach.serializers import ResumeSerializer
from outreach.services.assets import asset_path, read_asset
from outreach.services.variations import RESUME_TONE, random_color, rephrase

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "latex" / "resume.tex"
PHOTO = "photo-resume.jpg"
RESUME_DATA = "resume.json"

TEX_ESCAPES = str.maketrans({
    "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
    "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}", "\\": r"\textbackslash{}",
})


def escape_tex(value: object) -> str:
    return str(value).translate(TEX_ESCAPES)


def load_default_resume() -> dict[str, Any]:
    serializer = ResumeSerializer(data=json.loads(read_asset(RESUME_DATA)))
    if not serializer.is_valid():
        raise MissingConfiguration(f"Invalid {RESUME_DATA}: {serializer.errors}")

    return serializer.validated_data


def vary_experience(experience: dict[str, Any]) -> dict[str, Any]:
    learnings = [rephrase(RESUME_TONE, learning) for learning in experience["learnings"]]

    return {**experience, "learnings": learnings}


def vary_resume(resume: dict[str, Any]) -> dict[str, Any]:
    color = random_color()

    return {
        **resume,
        "sidebar_bg_color": color,
        "title_block_color": color,
        "content_block_color": color,
        "about": rephrase(RESUME_TONE, resume["about"]),
        "experiences": [vary_experience(experience) for experience in resume["experiences"]],
        "trainings": [vary_experience(training) for training in resume["trainings"]],
    }


def render_tex(resume: dict[str, Any]) -> str:
    environment = jinja2.Environment(
        block_start_string=r"\BLOCK{",
        block_end_string="}",
        variable_start_string=r"\VAR{",
        variable_end_string="}",
        comment_start_string=r"\#{",
        comment_end_string="}",
        trim_blocks=True,
        autoescape=False,
    )
    environment.filters["tex"] = escape_tex
    template = environment.from_string(TEMPLATE_PATH.read_text(encoding="utf-8"))
    contacts = {key.title(): value for key, value in resume["contacts"].items()}

    return template.render({**resume, "contacts": contacts})


def render_resume(resume: dict[str, Any]) -> bytes:
    with tempfile.TemporaryDirectory() as folder:
        build = Path(folder)
        shutil.copy(asset_path(PHOTO), build / PHOTO)
        tex = build / "resume.tex"
        tex.write_text(render_tex(resume), encoding="utf-8")

        try:
            for _ in range(2):
                subprocess.run(
                    ["pdflatex", "-interaction=nonstopmode", tex.name],
                    cwd=build,
                    check=True,
                    timeout=60,
                    capture_output=True,
                )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            raise ResumeRenderError() from error

        return tex.with_suffix(".pdf").read_bytes()


def watermark_pdf(source: Path, text: str, fontsize: int) -> bytes:
    with pymupdf.open(source) as document:
        step_x = pymupdf.get_text_length(text, fontname="helv", fontsize=fontsize) + 40
        step_y = fontsize + 90

        for page in document:
            area = page.rect
            row = 0
            y = -area.height
            while y < area.height * 2:
                x = -area.width + (step_x / 2 if row % 2 else 0)
                while x < area.width * 2:
                    point = pymupdf.Point(x, y) * page.derotation_matrix
                    page.insert_text(
                        point,
                        text,
                        fontsize=fontsize,
                        fontname="helv",
                        color=(0.5, 0.5, 0.5),
                        fill_opacity=0.2,
                        morph=(point, pymupdf.Matrix(0)),
                        overlay=True,
                    )
                    x += step_x
                y += step_y
                row += 1

        return document.tobytes()
