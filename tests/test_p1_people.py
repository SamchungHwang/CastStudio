"""1단계 실험의 요청 글. 호출하지 않는다."""
from __future__ import annotations

import importlib.util
import sys

from cast.production.claims_guard import ClaimsGuard
from cast.settings import ROOT

spec = importlib.util.spec_from_file_location("p1_people_check", ROOT / "scripts" / "p1_people_check.py")
p1 = importlib.util.module_from_spec(spec)
sys.modules["p1_people_check"] = p1
spec.loader.exec_module(p1)


def test_every_video_prompt_carries_the_people_rules_and_passes_the_claims_guard():
    doc = p1.load()
    videos = {k: v for k, v in doc["steps"].items() if v["kind"] == "video"}
    assert set(videos) == {"P01", "P02", "P03a", "P03b", "P05"}
    for name, step in videos.items():
        prompt = p1.video_prompt(doc, step)
        assert "clearly an adult" in prompt and "celebrity" in prompt, name
        assert ClaimsGuard().find(prompt, name) == [], name
        assert ("No speech" in prompt) != bool(step.get("speech")), name


def test_dry_run_is_the_default_and_first_frame_steps_send_the_image():
    doc = p1.load()
    argv = p1.video_argv(doc, doc["steps"]["P02"], run=False)
    assert argv[-1] == "--dry-run" and "--first-frame" in argv and argv[argv.index("--mode") + 1] == "image"
    assert "--dry-run" not in p1.video_argv(doc, doc["steps"]["P01"], run=True)
    assert "--first-frame" not in p1.video_argv(doc, doc["steps"]["P01"], run=False)


def test_no_real_person_is_named():
    doc = p1.load()
    text = doc["person"]["description_en"].lower()
    assert "fictional" in text and "looks like" not in text and "resembl" not in text
