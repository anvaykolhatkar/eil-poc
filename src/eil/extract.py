"""Deterministic, rule-based knowledge extraction with character-level provenance.

Three kinds of fact are recognised:

* Definitions:   ``- **Term** [Type]: definition``   -> Concept
* Relationships: ``A <verb phrase> B.``  (verbs from the ontology) -> Relationship
* Rules:         any sentence containing ``must`` or ``shall``     -> Rule
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

from .models import UNCLASSIFIED, Concept, Provenance, Relationship, Rule, SourceDocument, slugify
from .ontology import Ontology

EXTRACTOR = "rule-extractor"
EXTRACTOR_VERSION = "0.1.0"

DEFINITION_PATTERN = re.compile(
    r"^[ \t]*[-*][ \t]+\*\*(?P<term>[^*\n]+?)\*\*"
    r"(?:[ \t]*\[(?P<type>[^\]\n]+)\])?"
    r"[ \t]*:[ \t]*(?P<definition>[^\n]+?)[ \t]*$",
    re.MULTILINE,
)
SENTENCE_PATTERN = re.compile(r"[^.\n!?]+[.!?]?")
NAME = r"[A-Z][\w-]*(?: [A-Z][\w-]*)*"
LEADING_ARTICLE = re.compile(r"^(?:The|A|An) ")
RULE_MARKER = re.compile(r"\b(?:must|shall)\b")
BULLET_PREFIX = re.compile(r"^[-*][ \t]+")


@dataclass
class ExtractionResult:
    concepts: list[Concept] = field(default_factory=list)
    relationships: list[Relationship] = field(default_factory=list)
    rules: list[Rule] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)  # concept id -> label seen in this doc


def clean_name(raw: str) -> str:
    return LEADING_ARTICLE.sub("", raw.strip())


def _relation_pattern(ontology: Ontology) -> re.Pattern[str]:
    verbs = "|".join(re.escape(v) for v in sorted(ontology.verb_map, key=len, reverse=True))
    return re.compile(rf"(?P<source>{NAME}) (?P<verb>{verbs}) (?P<target>{NAME})")


def _provenance(doc: SourceDocument, start: int, end: int, excerpt: str) -> Provenance:
    return Provenance(
        doc_id=doc.doc_id,
        start=start,
        end=end,
        excerpt=excerpt.strip(),
        extractor=EXTRACTOR,
        extractor_version=EXTRACTOR_VERSION,
    )


def _rule_id(statement: str) -> str:
    normalized = " ".join(statement.lower().split())
    return "rule-" + hashlib.sha1(normalized.encode("utf-8")).hexdigest()[:10]


def extract_document(doc: SourceDocument, ontology: Ontology) -> ExtractionResult:
    result = ExtractionResult()

    # 1. Definitions -> concepts.
    for m in DEFINITION_PATTERN.finditer(doc.text):
        label = m.group("term").strip()
        concept_id = slugify(label)
        result.labels[concept_id] = label
        result.concepts.append(
            Concept(
                id=concept_id,
                label=label,
                concept_type=(m.group("type") or UNCLASSIFIED).strip(),
                definition=m.group("definition").strip(),
                provenance=[_provenance(doc, m.start(), m.end(), m.group(0))],
            )
        )

    # 2. Relationships between named things, using verbs declared in the ontology.
    for m in _relation_pattern(ontology).finditer(doc.text):
        source_label = clean_name(m.group("source"))
        target_label = clean_name(m.group("target"))
        source_id, target_id = slugify(source_label), slugify(target_label)
        predicate = ontology.verb_map[m.group("verb")]
        result.labels.setdefault(source_id, source_label)
        result.labels.setdefault(target_id, target_label)
        result.relationships.append(
            Relationship(
                id=f"rel:{source_id}:{predicate}:{target_id}",
                source=source_id,
                predicate=predicate,
                target=target_id,
                provenance=[_provenance(doc, m.start(), m.end(), m.group(0))],
            )
        )

    # 3. Rules: sentences with a normative marker, linked to the concepts they mention.
    for m in SENTENCE_PATTERN.finditer(doc.text):
        sentence = BULLET_PREFIX.sub("", m.group(0).strip())
        if not RULE_MARKER.search(sentence):
            continue
        lowered = sentence.lower()
        applies_to = sorted(
            cid for cid, label in result.labels.items() if label.lower() in lowered
        )
        result.rules.append(
            Rule(
                id=_rule_id(sentence),
                statement=sentence,
                applies_to=applies_to,
                provenance=[_provenance(doc, m.start(), m.end(), sentence)],
            )
        )

    return result
