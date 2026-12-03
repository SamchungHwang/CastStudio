"""화면에 나오는 사람에 관한 정책 (configs/people_policy.yaml).

ShortsStudio 는 "얼굴 없음"을 프롬프트 제약, 연장 요청, 채점 문항, 조립 검토에 각각 적어 두었다.
CastStudio 는 그 네 자리를 이 모듈 하나로 모은다. 등급(mode)은 셋이다.

  none        얼굴 없음. ShortsStudio 와 같은 글이 나간다
  fictional   AI 로 만든 가상의 성인 한 사람
  consented   출연에 동의한 실존 성인 한 사람. 동의 기록이 있어야 한다

네트워크를 쓰지 않는다. 실제 호출에서 모델이 사람을 통과시키는지는 이 모듈이 알지 못한다.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from cast.policy import load_policy

FACE_MARKERS = ("no human faces", "no people's faces")     # 기존 설정에 적힌 '얼굴 없음' 문구


class PeopleError(Exception):
    """사람이 나오는 장면을 만들 조건이 갖춰지지 않았다."""


def load(policy: dict[str, Any] | None = None) -> dict[str, Any]:
    return policy if policy is not None else load_policy("people_policy").data


def mode(policy: dict[str, Any] | None = None) -> str:
    doc = load(policy)
    name = doc.get("mode", "none")
    if name not in doc["modes"]:
        raise PeopleError(f"people_policy.yaml 의 mode 는 {sorted(doc['modes'])} 가운데 하나다: {name}")
    return name


def shows_people(policy: dict[str, Any] | None = None) -> bool:
    return mode(policy) != "none"


def constraints(policy: dict[str, Any] | None = None) -> list[str]:
    """이 등급에서 프롬프트의 Constraints 에 들어가는 줄."""
    doc = load(policy)
    lines = [doc["modes"][mode(doc)]["constraint_en"]]
    if shows_people(doc):
        lines += list(doc.get("always_en", []))
    return lines


def apply_exclusions(exclusions: list[str], policy: dict[str, Any] | None = None) -> list[str]:
    """제외 지시 목록에서 '얼굴 없음' 줄을 이 등급의 줄로 바꾼다. 그런 줄이 없던 목록에는 넣지 않는다.

    none 이면 받은 목록을 그대로 돌려준다. ShortsStudio 와 같은 프롬프트가 나와야 하기 때문이다.
    """
    doc = load(policy)
    if not shows_people(doc):
        return list(exclusions)
    out: list[str] = []
    for line in exclusions:
        if line.strip().rstrip(".").lower() in FACE_MARKERS:
            out += constraints(doc)
        else:
            out.append(line)
    return out


def extend_line(text: str, policy: dict[str, Any] | None = None) -> str:
    """연장 요청의 글에서 '얼굴 없음' 문장을 이 등급의 문장으로 바꾼다."""
    doc = load(policy)
    if not shows_people(doc):
        return text
    return text.replace("No people's faces.", doc["modes"][mode(doc)]["extend_en"])


def score_items(items: list[dict[str, Any]], policy: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """채점 문항 '넣지 않을 것'의 '얼굴' 자리를 이 등급의 말로 바꾼다."""
    doc = load(policy)
    if not shows_people(doc):
        return items
    check = doc["modes"][mode(doc)]["check_en"]
    out = []
    for item in items:
        item = dict(item)
        if item.get("id") == "constraints":
            item["question_en"] = item["question_en"].replace("human faces", check)
        out.append(item)
    return out


def review_items(items: list[tuple[str, str]], policy: dict[str, Any] | None = None) -> list[tuple[str, str]]:
    """조립 검토 기록의 항목. 얼굴이 나오는 등급이면 '얼굴' 낱말을 빼고 인물 항목을 더한다."""
    doc = load(policy)
    if not shows_people(doc):
        return list(items)
    out = [(name, look.replace("얼굴, ", "레퍼런스에 없는 사람, ")) for name, look in items]
    return out + [(a, b) for a, b in doc["review"]["items_ko"]]


def always_human(policy: dict[str, Any] | None = None) -> bool:
    doc = load(policy)
    return shows_people(doc) and bool(doc["review"].get("always_human", True))


# ---------------------------------------------------------------- 조건 점검
def consent_problems(person_dir: Path, policy: dict[str, Any] | None = None) -> list[str]:
    """동의 기록에서 모자란 것. 빈 목록이면 갖춰졌다. 서명 문서의 내용이 유효한지는 사람이 본다."""
    doc = load(policy)
    path = person_dir / doc["consent"]["file"]
    if not path.is_file():
        return [f"동의 기록이 없다: {path.name}"]
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return [f"{path.name} 을 읽지 못했다"]
    problems = [f"{field} 가 비어 있다" for field in doc["consent"]["required_fields"] if not str(record.get(field) or "").strip()]
    signed = person_dir / str(record.get("signed_file") or "")
    if record.get("signed_file") and not signed.is_file():
        problems.append(f"서명한 문서가 없다: {record['signed_file']}")
    elif record.get("signed_file") and record.get("signed_file_sha256"):
        if hashlib.sha256(signed.read_bytes()).hexdigest() != record["signed_file_sha256"]:
            problems.append("서명한 문서가 기록한 뒤에 바뀌었다 (sha256 이 다르다)")
    return problems


def blockers(project_dir: Path, person_id: str | None, policy: dict[str, Any] | None = None) -> list[str]:
    """이 등급으로 생성하기 전에 갖춰야 하는데 없는 것."""
    doc = load(policy)
    name = mode(doc)
    needs = doc["modes"][name].get("requires", [])
    if not needs:
        return []
    if not person_id:
        return [f"등급 {name}: 나올 사람을 정하지 않았다 (인물 id)"]
    person_dir = project_dir / doc["character"]["dir"] / person_id
    out: list[str] = []
    if "character_reference" in needs and not (person_dir / "reference" / doc["character"]["manifest"]).is_file():
        out.append(f"인물 레퍼런스를 고르지 않았다: {person_id}")
    if "likeness_review" in needs and not (person_dir / "likeness_review.json").is_file():
        out.append(f"닮은 실존 인물이 없는지 사람이 본 기록이 없다: {person_id}")
    if "consent_record" in needs:
        out += consent_problems(person_dir, doc)
    return out
