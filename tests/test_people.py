"""people_policy.yaml: 얼굴에 관한 등급. none 은 ShortsStudio 와 같은 글을 내야 한다."""
from __future__ import annotations

import copy
import hashlib
import json

import pytest

from cast.policy import load_policy
from cast.production import assembler, connect, people

BASE = ["No human faces", "No added text overlays, captions or subtitles", "No background music"]


def policy(mode: str) -> dict:
    doc = copy.deepcopy(load_policy("people_policy").data)
    doc["mode"] = mode
    return doc


def test_shipped_default_is_none():
    assert people.mode() == "none"


def test_none_changes_nothing():
    doc = policy("none")
    assert people.apply_exclusions(BASE, doc) == BASE
    assert people.extend_line("Extend. No people's faces.", doc) == "Extend. No people's faces."
    items = [{"id": "constraints", "question_en": "Is the video free of human faces, added text?"}]
    assert people.score_items(items, doc) == items
    assert people.review_items(assembler.REVIEW_ITEMS, doc) == assembler.REVIEW_ITEMS
    assert not people.always_human(doc)


@pytest.mark.parametrize("mode", ["fictional", "consented"])
def test_face_modes_replace_the_face_line(mode):
    doc = policy(mode)
    out = people.apply_exclusions(BASE, doc)
    assert "No human faces" not in out
    assert out[0].startswith("The only person on screen")
    assert any("adult" in line for line in out) and any("celebrity" in line for line in out)
    assert out[-2:] == BASE[1:]                       # 얼굴이 아닌 줄은 그대로다
    assert "No people's faces" not in people.extend_line("Extend. No people's faces.", doc)
    items = people.score_items([{"id": "constraints", "question_en": "Is the video free of human faces, added text?"}], doc)
    assert "human faces" not in items[0]["question_en"]
    names = [name for name, _ in people.review_items(assembler.REVIEW_ITEMS, doc)]
    assert {"인물 일치", "닮은 사람", "나이"} <= set(names)
    assert people.always_human(doc)


def test_list_without_face_line_gets_nothing_added():
    assert people.apply_exclusions(["No background music"], policy("fictional")) == ["No background music"]


def test_unknown_mode_is_refused():
    with pytest.raises(people.PeopleError):
        people.mode(policy("anyone"))


def test_extend_prompt_follows_the_shipped_mode():
    modes = load_policy("generation_modes").data
    assert "No people's faces." in connect.extend_prompt(modes)      # 배포 기본값은 none


def test_fictional_needs_reference_and_likeness_review(tmp_path):
    doc = policy("fictional")
    assert people.blockers(tmp_path, None, doc)
    person = tmp_path / "assets" / "people" / "mina"
    (person / "reference").mkdir(parents=True)
    assert len(people.blockers(tmp_path, "mina", doc)) == 2
    (person / "reference" / "reference_manifest.json").write_text("{}", encoding="utf-8")
    (person / "likeness_review.json").write_text("{}", encoding="utf-8")
    assert people.blockers(tmp_path, "mina", doc) == []


def test_consented_needs_a_complete_consent_record(tmp_path):
    doc = policy("consented")
    person = tmp_path / "assets" / "people" / "ceo"
    (person / "reference").mkdir(parents=True)
    (person / "reference" / "reference_manifest.json").write_text("{}", encoding="utf-8")
    assert any("동의 기록이 없다" in p for p in people.blockers(tmp_path, "ceo", doc))
    signed = person / "consent_signed.pdf"
    signed.write_bytes(b"signed")
    record = {"person_name": "홍길동", "signed_on": "2026-12-03", "scope": "YouTube Shorts, 광고", "expires_on": "2027-12-02",
              "signed_file": signed.name, "signed_file_sha256": hashlib.sha256(b"signed").hexdigest(), "recorded_by": "담당자"}
    (person / "consent.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    assert people.blockers(tmp_path, "ceo", doc) == []
    signed.write_bytes(b"changed")                    # 기록한 뒤에 문서가 바뀌면 막는다
    assert any("sha256" in p for p in people.blockers(tmp_path, "ceo", doc))
    record["scope"] = ""
    signed.write_bytes(b"signed")
    (person / "consent.json").write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    assert any("scope" in p for p in people.blockers(tmp_path, "ceo", doc))


def test_none_needs_nothing(tmp_path):
    assert people.blockers(tmp_path, None, policy("none")) == []
