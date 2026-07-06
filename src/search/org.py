import json
import logging
from dataclasses import dataclass
import re
from pathlib import Path

import xapian

ORG_RE = re.compile(r"^\d{12}-.*\.org$")
HEADER_RE = re.compile(r"^#\+[A-Za-z]+:")

TYPES = ("connaissances", "projets", "journal", "aires", "archives", "litterature")

logger = logging.getLogger(__name__)

@dataclass
class OrgDocument:
    id: str
    type: str
    path: Path
    tags: list[str]
    title: str
    subtitle: str | None
    document_properties: list[tuple[str, str]]
    content: str

    def to_doc(self):
        return {
            "id": self.id,
            "type": self.type,
            "path": str(self.path.relative_to(self.path.parent.parent)),
            "title": self.title
        }


def extract_org_content(path: Path):
    with path.open() as fd:
        content = fd.readlines()

    for i, l in enumerate(content):
        if not HEADER_RE.match(l):
            break

    headers = [l[2:].split(":", 1) for l in content[:i]]
    content = "\n".join(content[i:]).strip()

    title = None
    subtitle = None
    properties = []
    tags = []
    for header, value in headers:
        if header == "TITLE":
            if title is not None:
                logger.warning(f"titre défini plusieurs fois dans \"{path}\"")
            else:
                title = value.strip()
        elif header == "SUBTITLE":
            if subtitle is not None:
                logger.warning(f"sous-titre défini plusieurs fois dans \"{path}\"")
            else:
                subtitle = value.strip()
        elif header == "FILETAGS":
            if value.strip(" :"):
                tags.extend(value.split(":"))
        elif header == "PROPERTY":
            properties.append(tuple(value.strip().split(maxsplit=1)))
        elif header in ["COLUMNS", "OPTIONS", "STARTUP", "LATEX_HEADER", "CATEGORY",
                        "URL"]:
            pass
        else:
            logger.warning(f'header {header} inconnu dans "{path}"')

    doc_id = path.name[:12]
    doc_type = path.parent.name

    return OrgDocument(
        id=doc_id,
        type=doc_type,
        path=path,
        tags=tags,
        title=title,
        subtitle=subtitle,
        document_properties=properties,
        content=content
    )


def index_org_document(database: xapian.WritableDatabase, document: OrgDocument):
    term_generator = xapian.TermGenerator()
    term_generator.set_stemmer(xapian.Stem("fr"))

    doc = xapian.Document()
    term_generator.set_document(doc)

    term_generator.index_text(document.title, 1, "S")
    if document.subtitle:
        term_generator.index_text(document.subtitle, 1, "S")

    for tag in document.tags:
        doc.add_boolean_term(f"K{tag.lower()}")

    term_generator.index_text(document.title)
    if document.subtitle:
        term_generator.index_text(document.subtitle)
    term_generator.increase_termpos()

    term_generator.index_text(document.content)
    doc.set_data(json.dumps(document.to_doc()))

    id_term = f"Q{document.id}"
    doc.add_boolean_term(id_term)
    doc.add_boolean_term(f"XT{document.type}")

    database.replace_document(id_term, doc)


def index_org_file(database: xapian.WritableDatabase, path: Path):
    document = extract_org_content(path)
    index_org_document(database, document)