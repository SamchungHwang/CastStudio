# CastStudio — Shorts-광고 스튜디오

사람이 나오는 Shorts 와 광고 영상을 만드는 제작 라인이다. ShortsStudio(ASS, 『Gemini Omni로 구축하는 Shorts 제작 스튜디오』의 시스템)에서 2026-12-03에 갈라져 나왔다.

> CastStudio 는 소재 요약 하나를 받아, 예산·표현·인물 규칙의 울타리 안에서 Shorts 나 광고 한 편과 그 근거 기록을 내놓는다.
> 누가 나올지, 무엇을 만들지, 공개할지는 사람이 정한다.

- 원본: https://github.com/SamchungHwang/ShortsStudio (이 저장소의 출발점. 명령 11개와 정책 파일을 그대로 가져왔다)
- ShortsStudio 와 다른 점: 얼굴에 관한 규칙이 고정값이 아니라 `configs/people_policy.yaml` 의 등급이다 (none · fictional · consented)
- 지금 상태 (2026-12-03): 기초 작업만 했다. 배포 기본값은 `mode: none` 이고 이때 ShortsStudio 와 같은 프롬프트가 나온다.
  `fictional` 과 `consented` 는 프롬프트, 연장 요청, 채점 문항, 조립 검토 항목까지만 연결했다. **사람이 나오는 장면을 실제로 호출한 적은 없다.**
- 문서의 자리: `C:\Book2\Shorts광고스튜디오` (작업계획서, 단계별 실행 순서, 프로젝트 지침). `docs/` 에는 그 사본이 있다
- 다음 할 일: `1단계_실행_순서.docx` (가상 인물 필터 확인)
- 정한 것 (2026-12-03): 첫 인물은 가상 인물, 첫 광고의 자리는 YouTube, 저장소는 GitHub 비공개
- 아래 본문의 “N장”은 ShortsStudio 의 책을 가리킨다. 견본(`examples/moalab_skincare/`)도 그 책의 것이다
- 하지 않는 것: 동의 없는 실존 인물, 유명인을 닮은 인물, 미성년자로 보이는 인물. 정책 값으로 켤 수 없다

## 사람에 관한 등급 (`configs/people_policy.yaml`)

| mode | 무엇이 나오는가 | 생성 전에 있어야 하는 것 |
|---|---|---|
| `none` | 제품, 손, 질감. 얼굴 없음 | 없음 |
| `fictional` | AI 로 만든 가상의 성인 한 사람 | 인물 레퍼런스, 닮은 실존 인물이 없는지 사람이 본 기록 |
| `consented` | 출연에 동의한 실존 성인 한 사람 | 인물 레퍼런스, 동의 기록(`consent.json`)과 서명 문서 |

조건을 점검하는 함수(`cast/production/people.py` 의 `blockers`)는 있으나 `render` 에는 아직 연결하지 않았다 (작업계획 3단계).

## 구성

```
          ┌──────── 가드: 비용 · 표현 · 사실 근거 · 사람 승인 ────────┐
 소재·대본  │ 소재 요약, 장면 사양, 프롬프트            3, 6장        │
 레퍼런스   │ 제품 바이블, 레퍼런스 시트                5, 7장        │
 장면 생성  │ 초안(360p), 채점, 본 생성(720p), 장면 연결  2, 4, 7~9장   │
 조립       │ 이어 붙이기, 자막 파일                    4, 11장       │
 오디오·업로드│ 내레이션, 배경 음악, 사람 승인, 업로드     10, 11장      │
          └──────────────────────────────────────────────────────┘
```

## 시작하기 (Windows, Anaconda Prompt)

CastStudio 는 전용 Anaconda 환경 `cast` 안에서 돌린다. ShortsStudio 의 `ass` 환경과 따로 둔다.

```bat
conda create -n cast python=3.13 -y
conda activate cast
cd C:\AI\CastStudio
pip install -e ".[dev]"       :: cast 명령이 설치된다
copy .env.example .env        :: GEMINI_API_KEY 를 넣는다 (2장)
cast doctor                    :: 환경 점검. 빠진 것을 알려 준다
pytest                        :: API 없이 도는 단위 테스트
cast map --write               :: 여섯 단계 공정 지도와 명령의 상태 (비용 없음)
cast stack                     :: 기술 스택과 확인 상태 (비용 없음)
cast console                   :: 콘솔(화면)을 연다. Cast_console.bat 을 두 번 눌러도 된다
cast compile                   :: 세 장면을 프롬프트와 내레이션 대본으로 컴파일 (비용 없음)
cast render --dry-run          :: 첫 호출의 요청 확인 (비용 없음)
cast render --scene 1          :: 15초 초안 한 장면 (360p 추정 $0.34. 단가는 2차 자료)
cast score --scene 1           :: 초안 채점 (글 모델, $0.02쯤)
cast render --scene 1 --final  :: 통과한 장면을 720p 로 본 생성 (추정 $1.05)
```

새 창을 열 때마다 `conda activate cast` 를 먼저 한다. 프롬프트 앞이 `(cast)` 인지 확인한다.
환경을 처음부터 다시 만들려면 `conda remove -n cast --all` 뒤에 위 순서를 반복한다.

## 내 프로젝트와 입력

책의 예제(`examples/moalab_skincare`)는 견본이다. 고치지 않는다. 내가 만들 Shorts 의 내용은 내 프로젝트에 적는다.

```
cast init my_first          projects/my_first/ 를 만들고 현재 프로젝트로 삼는다
cast console                콘솔이 그 프로젝트로 열린다
```

콘솔의 [입력] 메뉴에서 차례로 적는다. 화면마다 [견본으로 채우기]가 있어 책의 모아랩 값을 넣고 따라 할 수 있다.

| 순서 | 화면 | 적는 것 | 만들어지는 파일 (projects/<이름>/ 아래) |
|---|---|---|---|
| ① | 제품 등록 | 이름, 외형, 라벨 글자, 사실과 출처, 써도 되는 표현, 쓰지 않는 표현, 사진 | `product_bible.yaml`, `assets/products/<제품>/photos/` |
| ② | 소재 입력 | 편 이름, 형식, 제목, 약속, 요점 3개, 원문(붙여 넣기 또는 파일) | `source_briefs/<편>.yaml`, `sources/<편>.txt` |
| ③ | 장면 작성 | 장면마다 장소, 소리, 구간별 화면·카메라·내레이션·자막·근거 | `episodes/<편>/scene_0N_<역할>.yaml` |

- 파일의 모양은 견본과 같다. 그래서 검사(`cast compile`), 생성, 조립은 그대로 쓴다. 산출물은 `projects/<이름>/outputs/` 에 쌓인다.
- 현재 프로젝트는 `cast project` 로 보고 `cast project 이름` 으로 바꾼다. 견본은 `cast project sample`. 한 번만 다른 곳에서 실행하려면 `cast --project 이름 명령`.
- 입력 화면은 값을 모아 `cast/authoring.py` 에 넘길 뿐이다. 6장의 `cast brief`, `cast script` 는 같은 모양의 초안을 `drafts/<편>/` 에 따로 만든다. 입력 화면의 [초안 불러오기]로 불러와 고친 뒤 저장해야 쓰인다.
- 입력 화면은 흐름만 테스트했다. 실제 창의 모습은 아직 확인하지 못했다.

## 콘솔

`cast console` 은 여섯 단계를 화면에서 실행하는 창이다. 편과 장면, 단계와 명령을 고르고 [실행]을 누른다.

- 콘솔은 `python -m cast <명령>` 을 대신 실행하고 출력을 보여 줄 뿐이다. 새 기능은 없다.
  콘솔에서 되는 일은 모두 명령줄에서도 되고, 가드와 예산 상한과 실행 기록도 똑같이 적용된다.
- 아직 없는 명령은 고를 수는 있지만 실행되지 않고, 어느 장에서 만드는지 알려 준다.
- “호출하지 않고 요청만 확인”이 기본으로 켜져 있다. 끄고 실행하면 추정 비용을 보여 주고 확인을 받는다.
  추정 비용이 실행 예산을 넘으면 묻지 않고 거절한다.
- 탭: 읽고 쓰는 파일, 프롬프트·내레이션 미리보기, 산출물 목록, 기술 스택, 실행 로그.
- “읽고 쓰는 파일” 탭은 고른 명령이 어떤 파일을 읽고 어디에 쓰는지를 실행 전에 보여 준다. 두 번 누르면 그 파일이 열린다.
- [작업] 메뉴: 환경 점검(`cast doctor`), 조립에 쓸 영상 고르기(`cast assemble --pick`), 비용 장부와 오류 기록 만들기(`cast cost`), 실제 청구액 적기(`cast cost --billed`). 4장의 일은 모두 콘솔에서 할 수 있다.
- 글자 크기: [보기] → 글자 크게/작게/기본 크기, 또는 Ctrl + / Ctrl - / Ctrl 0. 기본은 12이고 고른 크기는 `.cast_console.json`에 남아 다음에도 그대로 열린다.
  실행하면 로그 첫머리에도 읽는 파일 목록이 찍힌다.
- tkinter 가 들어 있는 Python 이 필요하다. `conda create` 로 만든 `cast` 환경에는 들어 있다.
- `Cast_console.bat` 은 `cast` 환경을 켠 다음 콘솔을 실행한다.
- 단계 “4. 장면 생성”에는 생성 모드(글만, 제품 레퍼런스), 본 생성(720p), 시안을 고르는 칸이 있다.

## 명령

워크플로의 명령은 열하나다. 모두 ShortsStudio 에서 그대로 가져왔다. 표의 “장”과 “상태”는 ShortsStudio 의 책과 그때의 기록이다.

| 명령 | 하는 일 | 장 | 상태 |
|---|---|---|---|
| `cast brief` | 아이디어, 본인 블로그 글, 본인 영상의 대본에서 소재 요약의 초안을 만듦 (글 모델) | 6 | 있음. 실제 호출 확인 |
| `cast script` | 소재 요약에서 장면 사양 셋의 초안을 만듦 (글 모델) | 6 | 있음. 실제 호출 확인 |
| `cast compile` | 장면 사양 → 프롬프트·내레이션 대본·장면 설계표. 형식·길이·표현·근거 검사. 비용 없음 | 3·6 | 있음 |
| `cast sheet` | 제품 레퍼런스 시트 후보를 만듦 (Nano Banana 2.1). `--select` 로 사람이 고른 것을 레퍼런스로 삼음 | 5 | 있음. 실제 호출 확인 |
| `cast render` | 장면을 Omni 로 생성하고 실행 기록을 남김. `--mode reference`, `--variant`, `--final`, `--resolution`, `--approved-by`, `--dry-run` | 2·4·7·8 | 있음. 글만 모드의 720p 와 360p 는 실제 호출 확인. 레퍼런스 모드와 본 생성은 아직 |
| `cast score` | 초안을 글 모델에게 보여 주고 통과·다시 뽑기·사람 검토를 판정 | 8 | 있음. 실제 호출 확인 (2026-11-28) |
| `cast assemble` | 본 생성 해상도의 장면 영상을 이어 붙여 한 편과 자막 파일(.srt), 조립 기록을 만듦. `--pick 장면=RUN_ID` | 4·11 | 있음 |
| `cast voice`, `cast music` | 내레이션(TTS)과 배경 음악(Lyria)을 만들어 조립한 한 편에 입힌다 | 10 | 있음 |
| `cast approve` | 올릴 한 편을 점검하고 사람의 승인을 기록. 승인은 파일의 sha256 에 묶인다 | 11 | 있음 |
| `cast publish` | 승인된 한 편을 YouTube 에 비공개로 올리고 발행 기록을 남김. `pip install google-api-python-client google-auth-oauthlib` 과 `client_secret.json` 이 필요 | 11 | 있음. 실제 업로드는 아직 |

워크플로 밖의 보조 명령:

| 명령 | 하는 일 | 장 |
|---|---|---|
| `cast console` | 콘솔(화면). 위 명령을 화면에서 실행 | 1 |
| `cast doctor` | 환경 점검(Python, 환경 이름, 패키지, API 키, FFmpeg) | 2 |
| `cast map`, `cast stack` | 여섯 단계 공정 지도와 명령의 상태, 기술 스택의 확인 상태 | 1 |
| `cast init`, `cast project` | 내 프로젝트를 만들고 고름 | 3 |
| `cast sample` | 견본의 편 하나(제품, 소재 요약, 장면)를 내 프로젝트로 가져옴. 덮어쓰지 않음 | 7 |
| `cast bible` | 제품 바이블 점검. 비용 없음 | 5 |
| `cast consistency` | 장면별 정지 화면을 레퍼런스와 나란히 놓고 사람이 적을 점검표를 만듦. 판정하지 않음 | 7 |
| `cast reuse` | 다른 프로젝트에서 같은 프롬프트로 이미 만든 영상을 가져옴. 비용 없음 | 4 |
| `cast cost` | 실행 기록을 모아 비용 장부와 오류 기록을 만듦 | 4 |

없는 명령은 `cast --help` 에 나오지 않는다. 빈 골격을 미리 두지 않고 해당 장에서 추가한다.

## 저장소

| 경로 | 내용 | 장 |
|---|---|---|
| `cast/cli.py` | `cast` 명령 진입점 | 전체 |
| `cast/workflow.py`, `cast/doctor.py` | 공정 지도와 기술 스택 표시, 환경 점검 | 1·2 |
| `cast/console.py`, `cast/console_model.py`, `cast/console_forms.py` | 콘솔의 화면, 판단 부분, 입력 화면 | 1·3 |
| `cast/authoring.py` | 입력 화면이 쓰는 저장·불러오기, 견본 가져오기 | 3·7 |
| `cast/production/source_brief.py`, `scene_spec.py`, `scene_compiler.py` | 소재 요약, 장면 사양, 프롬프트와 내레이션 대본 | 6 |
| `cast/production/text_client.py`, `drafting.py` | 글 모델 호출, 소재 요약과 장면의 초안 | 6 |
| `cast/production/claims_guard.py`, `grammar.py` | 제품 표현 가드, 유용한 Shorts 의 문법 검사 | 3·6 |
| `cast/production/product_bible.py`, `bible_lint.py`, `reference_sheet.py` | 제품 바이블과 점검, 레퍼런스 시트 | 5 |
| `cast/production/omni_client.py`, `run_record.py`, `retry.py` | Interactions API 호출, 실행 기록, 재시도 | 2·4 |
| `cast/production/gen_mode.py`, `consistency.py` | 생성 모드와 레퍼런스 배분, 일관성 점검표 | 7 |
| `cast/production/quality.py` | 초안 채점과 판정 | 8 |
| `cast/production/people.py` | 얼굴 등급에 따른 프롬프트 제약·연장 요청·채점 문항·조립 검토 항목, 조건 점검(`blockers`) | CastStudio 0단계 |
| `cast/production/assembler.py` | 조립과 자막 파일 | 4·11 |
| `cast/guards/cost_guard.py`, `cast/ledger.py` | 추정 비용, 실행 예산, 편 예산, 비용 장부 | 4·8 |
| `cast/policy/policy_loader.py` | 정책 로더와 policy_hash | 1 |
| `configs/models.yaml` | 기술 스택, 사양, 단가, 확인 상태 | 1·2, 부록 A |
| `configs/workflow.yaml` | 한 편이 만들어지는 여섯 단계 | 1 |
| `configs/production_spec.yaml` | 세 형식의 장면 뼈대, 길이, 초안과 본 생성의 해상도 | 3·6·8 |
| `configs/claims_lexicon.yaml`, `draft_policy.yaml` | 표현 가드 사전, 초안 만들기의 지시 | 6 |
| `configs/reference_sheet.yaml`, `generation_modes.yaml` | 레퍼런스 시트의 방향, 생성 모드와 방향 배분 | 5·7 |
| `configs/quality_policy.yaml`, `draft_variants.yaml` | 채점 항목과 판정 규칙, 시안 변주 | 8 |
| `configs/people_policy.yaml` | 얼굴 등급(none · fictional · consented)과 값으로 켤 수 없는 것 | CastStudio 0단계 |
| `configs/budget_policy.yaml`, `retry_policy.yaml`, `assemble_recipe.yaml` | 실행·편 예산, 단가 미확인 처리, 재시도, 조립 | 4·8 |
| `examples/moalab_skincare/` | 견본(읽기 전용): 제품 바이블, 세 편의 소재 요약과 장면 사양 | 3·5·6·7 |
| `projects/<이름>/` | 내 프로젝트. 입력과 산출물(`outputs/`) | 3~ |
| `experiments/` | 확인 실험 목록(P01~P05)과 기록. 1단계의 요청은 `p1_people.yaml` | CastStudio 1단계 |
| `scripts/p1_people_check.py` | 1단계의 요청을 하나씩 실행. `--run` 없이는 호출하지 않는다 | CastStudio 1단계 |
| `tests/` | 모델을 부르지 않는 단위 시험 268개 | — |

## 완성 기준

| 부 | 되어야 하는 것 |
|---|---|
| 1부 | 손으로 적은 소재에서 제품 설명 편 세 장면을 생성해 45초 초안 하나로 이어 붙인다. 실행 기록과 비용 장부가 남는다 |
| 2부 | 글 한 편에서 소재 요약과 장면 초안이 나오고, 채점을 통과한 본 생성으로 세 형식의 완성본이 만들어진다. 타사 제품 장면은 승인 없이는 생성되지 않는다. 승인 뒤 비공개로 업로드된다 |

## ShortsStudio 에서 가져온 상태 (2026-11-28 의 기록)

아래는 갈라져 나오기 전 ShortsStudio 의 기록이다. CastStudio 의 지금 상태는 맨 위에 있다.

- 실제 호출로 확인한 것: 720p 생성(4장), 레퍼런스 시트(5장), 소재 요약과 장면의 초안(6장), 360p 초안과 채점(8장).
- 아직 호출하지 않은 것: 레퍼런스 모드의 생성(7장), 본 생성 `--final`(8장), 9~11장의 기능 전부.
- 360p 의 단가는 2차 자료의 값이다. `budget_policy.yaml` 의 `on_unknown_price: warn` 으로 열어 두었다. 첫 청구액을 확인하면 확인된 단가로 옮기고 `block` 으로 되돌린다.
- 실패한 호출이 청구되는지는 확인하지 못했다(E04). 비용 장부와 편 예산은 실패한 시도도 쓴 것으로 친다.
- 채점하는 모델의 표시가 사람의 판단과 얼마나 맞는지는 재지 못했다(E18). 통과한 영상도 사람이 본다.
- 내레이션 모드는 `tts` 로 가정했다. 10장의 실험(E13) 뒤에 확정한다.
- `claims_lexicon.yaml` 은 초기 가정값이다. 통과했다고 광고 표현이 적법하다는 뜻이 아니다.
- 시험은 1~7장의 기준값(초안 720p, 단가를 모르면 막는다)에 고정해 돌린다(`tests/conftest.py`).

## 원칙

- 정책은 코드 밖(`configs/*.yaml`)에 둔다. 어떤 정책으로 실행했는지는 `policy_hash` 로 남긴다.
- 확인되지 않은 단가·사양은 확인된 값과 섞지 않는다. 단가를 모르는 호출은 비용 가드가 막고, 사람이 문을 열어야 2차 자료의 값으로 어림한다.
- 제품 사실은 `product_bible` 에서만 가져오고, 구간마다 근거를 연결한다.
- 타사 제품이 나오는 장면과 효능·비교 표현은 사람이 승인한다. 영상 공개도 사람이 승인한다.
- 모델은 본 것을 적고 판정은 정책의 규칙으로 프로그램이 낸다. 통과는 공개 승인이 아니다.
- “무인”, “완전 자동”, “자율”, “AI 에이전트”라고 하지 않는다. 예산 상한, 금지선, 사람 승인 지점 없이 도는 경로를 만들지 않는다.

## 이름에 대하여

프로젝트 이름은 “Shorts-광고 스튜디오”, 코드 이름은 CastStudio 다. 패키지와 명령의 이름은 `cast` 다. Cast 는 출연진이라는 뜻이다.
