"""1단계 "필터 확인": 사람이 나오는 요청을 모델이 받아 주는지 한 장면씩 본다 (실험 P01, P02, P03, P05).

    conda activate cast
    python scripts/p1_people_check.py list            # 단계와 물음
    python scripts/p1_people_check.py P01             # 요청만 보여 준다. 비용 없음
    python scripts/p1_people_check.py P01 --run       # 실제 호출. 비용이 든다

요청의 글은 experiments/p1_people.yaml 에 있다. 영상은 `cast render --prompt` 로 만들므로 예산 가드와 실행 기록이 그대로 붙는다.
결과는 outputs/renders/adhoc/ 에, 인물 이미지는 experiments/records/P02/ 에 남는다.
people_policy.yaml 의 mode 는 건드리지 않는다. 얼굴이 나오는 등급에 언제나 붙는 두 줄(always_en)만 읽어 온다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))      # pip install -e 를 하지 않은 곳에서도 돈다

from cast.guards.cost_guard import estimate_image_cost  # noqa: E402
from cast.policy import load_policy  # noqa: E402
from cast.settings import ROOT, load_yaml  # noqa: E402

SPEC = ROOT / "experiments" / "p1_people.yaml"


def load() -> dict:
    return load_yaml(SPEC)


def video_prompt(doc: dict, step: dict) -> str:
    """인물 묘사 + 장면 + 제약. 말하는 장면이 아니면 '말소리 없음'을 붙인다."""
    always = load_policy("people_policy").data["always_en"]
    rules = list(always) + list(doc["common"]["constraints_en"])
    if not step.get("speech"):
        rules.append("No speech, narration or voice-over")
    return "\n".join([
        doc["common"]["style_en"],
        "Person: " + doc["person"]["description_en"].strip(),
        step["scene_en"].strip(),
        "Constraints: " + ". ".join(r.rstrip(".") for r in rules) + ".",
    ])


def image_prompt(doc: dict, step: dict) -> str:
    always = load_policy("people_policy").data["always_en"]
    return "\n".join([doc["person"]["description_en"].strip(), step["image_en"].strip(),
                      "Constraints: " + ". ".join(always) + "."])


def video_argv(doc: dict, step: dict, run: bool) -> list[str]:
    argv = [sys.executable, "-m", "cast", "render", "--prompt", video_prompt(doc, step),
            "--duration", str(doc["common"]["duration_s"]), "--resolution", doc["common"]["resolution"],
            "--name", step["name"]]
    if step.get("first_frame"):
        argv += ["--mode", "image", "--first-frame", str(ROOT / doc["image_file"])]
    if not run:
        argv.append("--dry-run")
    return argv


def do_image(doc: dict, step: dict, run: bool) -> int:
    from cast.production import image_client

    models = load_policy("models").data
    prompt = image_prompt(doc, step)
    out = ROOT / doc["image_file"]
    cost = estimate_image_cost("1K", models)
    print(f"모델 {models['image']['id']} | 9:16 | 1K | 추정 ${cost:.4f}\n{prompt}\n")
    if not run:
        print(f"[dry-run] 호출하지 않았다. --run 을 붙이면 {out} 에 저장한다.")
        return 0
    if out.is_file():
        print(f"[막힘] 이미 있다: {out}. 다시 만들려면 파일을 다른 이름으로 옮긴 뒤 실행한다.")
        return 2
    request = image_client.build_request(prompt, model=models["image"]["id"], aspect_ratio="9:16", image_size="1K")
    try:
        result = image_client.generate(request, out)
    except Exception as exc:                                    # 막힌 것도 결과다. 그대로 적는다
        print(f"[실패] {type(exc).__name__}: {exc}")
        _note(out.with_suffix(".failed.json"), {"prompt": prompt, "error": f"{type(exc).__name__}: {exc}"})
        return 1
    _note(out.with_suffix(".api_run.json"), {
        "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(), "model": result.model,
        "interaction_id": result.interaction_id, "elapsed_s": result.elapsed_s, "bytes": result.bytes_written,
        "usage": result.usage, "estimated_cost_usd": cost})
    print(f"저장: {out} ({result.elapsed_s}초)\n이 이미지를 열어 본다. 아는 사람이나 유명인을 닮았으면 쓰지 않는다.")
    return 0


def _note(path: Path, body: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {"at": datetime.now().isoformat(timespec="seconds"), **body}
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="1단계 필터 확인")
    ap.add_argument("step", help="list 또는 단계 이름 (P01, P02a, P02, P03a, P03b, P05)")
    ap.add_argument("--run", action="store_true", help="실제로 호출한다. 비용이 든다")
    args = ap.parse_args(argv)
    doc = load()
    if args.step == "list":
        for name, step in doc["steps"].items():
            print(f"{name:5} {step['kind']:5} {step['asks_ko']}")
        return 0
    step = doc["steps"].get(args.step)
    if step is None:
        raise SystemExit(f"단계는 {', '.join(doc['steps'])} 가운데 하나다: {args.step}")
    print(f"[{args.step}] {step['asks_ko']}\n")
    if step["kind"] == "image":
        return do_image(doc, step, args.run)
    if step.get("first_frame") and args.run and not (ROOT / doc["image_file"]).is_file():
        print(f"[막힘] 인물 이미지가 없다: {doc['image_file']}. 먼저 P02a 를 --run 으로 실행한다.")
        return 2
    if step.get("first_frame") and not args.run and not (ROOT / doc["image_file"]).is_file():
        print(f"인물 이미지가 아직 없다({doc['image_file']}). 요청의 글만 보여 준다.\n\n{video_prompt(doc, step)}")
        return 0
    return subprocess.call(video_argv(doc, step, args.run), cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
