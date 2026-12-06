# mandate

다른 에이전트에게 일 하나를 맡기고 믿을 수 있는 상태를 돌려받습니다. 상태는 상대가 밝히고, 결과는 내가 검사하고, 위임장에 적은 행동은 사람이 승인합니다.

[English](README.md) | **한국어** | [日本語](README.ja.md) | [简体中文](README.zh.md)

![mandate: 설명용 도식이며 실제 앱 화면이 아닙니다](assets/ko/hero.png)

0.1.0 · MIT

## 왜 쓰나요

| | |
| --- | --- |
| 상태는 상대가 직접 밝힙니다 | 지시문마다 무작위 코드를 넣습니다. 답에는 그 코드와 네 가지 상태 낱말 중 하나를 담은 보고 블록이 정확히 하나 있어야 합니다. 블록이 없거나 둘이거나 "not completed"라고 적으면 상태는 unknown입니다. 침묵으로 추측하지 않습니다. |
| 되돌릴 수 없는 행동은 사람이 승인합니다 | 위임장에 승인이 필요한 행동(예: 결제)을 적습니다. 그러면 answer 명령은 에이전트를 거부하고, approve 명령은 터미널과 확인 코드를 요구합니다. 승인을 대신 전달하는 일을 막는 장치이며, 보안 경계는 아닙니다. |
| 주장은 결과가 아닙니다 | "완료" 보고를 받으면 상태는 claimed입니다. 내가 적은 셸 검사가 통과한 mandate verify만 상태를 verified로 바꿉니다. 검사가 없는 위임장은 verified가 될 수 없습니다. |

## 빠른 시작

macOS 또는 Linux, Python 3.9 이상(3.9.6과 3.13.7에서 실행), 그리고 표준 입력으로 지시를 받아 답을 출력하는 에이전트 프로그램 하나가 필요합니다. 예시는 Claude Code CLI(2.1.337 버전에서 확인)를 씁니다. 에이전트 프로그램의 사용 비용은 따로 듭니다. 명령은 셸에 입력합니다. 테스트는 macOS에서, 그리고 CI의 Ubuntu에서 실행합니다.

```text
git clone https://github.com/grow1023/mandate.git && cd mandate
python3 -m unittest discover -s tests
bin/mandate agent add reader --card "Text only. No tools." -- claude -p --safe-mode --model haiku --tools "" --no-session-persistence
echo '{"goal": "Write one haiku about an append-only ledger.", "report": "The haiku in three lines.", "evidence": ["lines: number of lines"]}' | bin/mandate new --file - --id first-task
bin/mandate run first-task --to reader
```

테스트는 OK로 끝납니다. 마지막 명령은 "state": "claimed"와 상대가 낸 근거가 담긴 JSON 한 줄을 출력합니다. 이 위임장에는 검사가 없으므로 상태는 claimed에 머뭅니다.

## 어떻게 작동하나요

명령줄 프로그램과 Claude Code 스킬로 이루어져 있습니다. 스킬은 위임장을 채우는 방법을 알려 주고, 프로그램은 지시문에 기대면 안 되는 부분을 맡습니다.

![어떻게 작동하나요: 설명용 도식이며 실제 앱 화면이 아닙니다](assets/ko/architecture.png)

### 쓰고 보냅니다

mandate new가 위임장을 검사합니다. mandate run은 보낼 내용을 원장에 먼저 적고, 에이전트 명령을 실행해 답에서 보고 블록 하나를 읽습니다. 같은 회차는 두 번 보내지 않습니다.

### 답하거나 승인합니다

상대가 물으면 작업은 기다립니다. 승인이 필요 없는 위임장은 에이전트가 답할 수 있고, 그 답은 어떤 행동도 승인하지 않습니다. 승인이 필요한 위임장은 터미널의 mandate approve만 결정을 기록합니다.

### 주장을 검사합니다

"완료" 보고가 오면 작업은 claimed가 됩니다. mandate verify가 내 셸 검사를 실행합니다. 모두 통과하면 verified, 하나라도 실패하면 refuted입니다. 검사는 상대의 답에서 가져오지 않습니다.

## 사용 예시

### 다른 에이전트에게 읽기 전용 검토 맡기기

읽기 전용 도구만 가진 상대에게 보고 형식과 "읽은 파일" 근거 항목을 적은 위임장을 보냅니다. 이 저장소도 첫 공개 전에 이 방식으로 두 번 검토했습니다.

### 에이전트가 만든 파일을 내 검사로 확인하기

위임장에 파일 이름과 test -s report.md 같은 검사를 적습니다. 상대는 완료를 주장하고, 판정은 mandate verify가 합니다.

### 돈이 나갈 수 있는 일

needs_approval에 "payment"를 적습니다. 상대는 결제 전에 멈추고 물어야 합니다. 일을 보낸 에이전트는 사용자 대신 답할 수 없습니다. 결정은 사용자가 터미널에서 mandate approve로 내립니다.

![상태는 상대가 직접 밝힙니다: 설명용 도식이며 실제 앱 화면이 아닙니다](assets/ko/gallery-1.png)

![되돌릴 수 없는 행동은 사람이 승인합니다: 설명용 도식이며 실제 앱 화면이 아닙니다](assets/ko/gallery-2.png)

![주장은 결과가 아닙니다: 설명용 도식이며 실제 앱 화면이 아닙니다](assets/ko/gallery-3.png)

## 한계와 개인정보

- mandate는 묻지 않고 행동하는 상대를 막지 못합니다. 그런 상대에게는 권한을 줄이십시오. 읽기 전용 도구, 샌드박스, 결제할 수 없는 계정이 그 방법입니다.

- 사람 승인 장치는 터미널이 없는 셸에서 승인을 대신 전달하는 일을 막습니다. 자체적으로 의사 터미널(pty)을 만드는 프로그램은 통과할 수 있습니다. 이 장치는 보안 경계가 아닙니다.

- macOS와 Linux에서만 동작합니다. 파일 잠금, 프로세스 그룹, 제어 터미널, ps를 쓰기 때문입니다. 테스트는 macOS와 CI의 Ubuntu에서 통과합니다. 실제 에이전트 프로그램을 상대로 실행해 본 것은 macOS뿐입니다. Windows는 지원하지 않습니다.

- 원장은 위임장, 상대가 보낸 답 전문, 상대의 질문에 준 답변을 ~/.mandate(또는 MANDATE_HOME)에 평문으로 보관하며 권한은 0700과 0600입니다. mandate 자체는 네트워크로 아무것도 보내지 않습니다. 등록한 에이전트 프로그램은 지시문을 자기 서비스로 보냅니다.

- needs_approval 목록이 없는 위임장에는 사람이 승인하는 단계가 없습니다. 위험 검사는 과제 문장에 위험 낱말이 있으면 한도를 적으라고 요구합니다. 한국어와 영어 낱말을 찾는 방식이어서 돌려 말한 표현은 놓칩니다. 낱말을 놓쳤을 때 지켜지는 규칙은 지시문에 있습니다. 되돌릴 수 없는 행동은 needs_approval에 적혀 있지 않으면 금지된다는 규칙입니다. 이 규칙은 상대가 지시문을 따를 때만 효과가 있습니다.

- 화면 패널, 백그라운드 서비스, 호스팅형 비서용 어댑터는 없습니다. 에이전트는 표준 입력으로 지시문을 받아 답을 출력하는 명령이면 됩니다. run을 한 번 실행하면 그 명령이 한 번 실행되고, 그 비용은 사용자가 부담합니다.

## 검증 상태

- **실행 확인**: macOS의 Python 3.9.6과 Python 3.13.7에서 테스트 56개가 통과합니다. CI에서는 Ubuntu의 Python 3.9와 3.13, macOS의 Python 3.13에서 통과합니다.
- **실행 확인**: 방어 장치 41개를 코드 사본에서 하나씩 껐고, 그때마다 지정한 테스트가 실패했습니다. python3 tests/check_guards.py로 다시 확인할 수 있습니다.
- **실행 확인**: Claude Code CLI를 상대로 세 가지 흐름을 실행했습니다. 질문과 답변, 파일과 검사, 그리고 에이전트의 답변과 승인이 거부되는 승인 필요 작업입니다. 위의 빠른 시작도 새로 복제한 사본에서 실행했습니다.
- **문서 기준**: 공개 전에 독립 검토 한 번과 mandate 자체를 통한 검토 두 번을 받았습니다. 고친 항목에는 테스트가 있고, 남은 항목은 알려진 한계로 적어 두었습니다.
- **문서 기준**: 확인하지 않은 것: Linux에서 실제 에이전트 프로그램을 상대로 한 실행, 사람이 실제 터미널 창에서 mandate approve를 입력하는 경우, Claude Code CLI가 아닌 상대, 대화형 Claude Code 세션에서 스킬을 처음부터 끝까지 쓰는 경우, 그리고 일본어와 중국어 문장의 원어민 검토입니다.

## 다음 단계

상태 전이, 보고 블록, 사람 승인 장치의 한계는 docs/DESIGN.md에 있습니다. Claude Code에서는 claude --plugin-dir 뒤에 이 저장소의 경로를 적어 스킬을 불러옵니다. 결함을 알릴 때는 실행한 명령과 출력된 JSON 한 줄을 그대로 적어 주십시오. mandate는 fivetaku의 oheasy(MIT)를 분석하면서 시작했습니다. 이 저장소에 oheasy의 코드는 들어 있지 않습니다.

<details>
<summary>근거 목록</summary>

[JSON](docs/showcase/sources.json)

- `ev-problem`: `docs/DESIGN.md`, L3–L15 (문서 기준)
- `ev-sources`: `docs/DESIGN.md`, L17–L25 (문서 기준)
- `ev-states`: `docs/DESIGN.md`, L27–L61 (문서 기준)
- `ev-report-block`: `docs/DESIGN.md`, L63–L72 (문서 기준)
- `ev-gate-design`: `docs/DESIGN.md`, L74–L84 (문서 기준)
- `ev-claims`: `docs/DESIGN.md`, L86–L90 (문서 기준)
- `ev-stop`: `docs/DESIGN.md`, L92–L98 (문서 기준)
- `ev-review`: `docs/DESIGN.md`, L144–L146 (문서 기준)
- `ev-limits`: `docs/DESIGN.md`, L148–L159 (문서 기준)
- `ev-lint`: `mandate/contract.py`, L76–L107 (실행 확인)
- `ev-render`: `mandate/contract.py`, L124–L175 (실행 확인)
- `ev-parse`: `mandate/contract.py`, L182–L218 (실행 확인)
- `ev-gate-code`: `mandate/gate.py`, L14–L45 (실행 확인)
- `ev-answer-refusal`: `mandate/cli.py`, L59–L71 (실행 확인)
- `ev-run`: `mandate/runner.py`, L118–L193 (실행 확인)
- `ev-verify`: `mandate/runner.py`, L213–L237 (실행 확인)
- `ev-ledger`: `mandate/ledger.py`, L61–L106 (실행 확인)
- `ev-tests`: `tests/test_mandate.py`, L1–L5 (실행 확인)
- `ev-guards`: `tests/check_guards.py`, L2–L7 (실행 확인)
- `ev-verification`: `docs/VERIFICATION.md`, L10–L36 (실행 확인)
- `ev-not-verified`: `docs/VERIFICATION.md`, L42–L48 (문서 기준)
- `ev-skill`: `skills/mandate/SKILL.md`, L6–L17 (문서 기준)
- `ev-version`: `mandate/__init__.py`, L2–L2 (코드 확인)
- `ev-license`: `LICENSE`, L1–L3 (코드 확인)
- `ev-ci`: `docs/VERIFICATION.md`, L18–L22 (실행 확인)

- `declared-state` → `ev-parse`, `ev-report-block`, `ev-tests`
- `human-gate` → `ev-gate-code`, `ev-answer-refusal`, `ev-gate-design`
- `claim-not-result` → `ev-verify`, `ev-claims`, `ev-tests`
- `send` → `ev-lint`, `ev-run`, `ev-ledger`
- `answer` → `ev-answer-refusal`, `ev-gate-code`, `ev-render`
- `verify` → `ev-verify`, `ev-claims`, `ev-states`
- `review` → `ev-verification`, `ev-review`
- `file` → `ev-verification`, `ev-verify`
- `money` → `ev-verification`, `ev-gate-design`
- `cooperative` → `ev-gate-design`, `ev-limits`
- `gate-scope` → `ev-gate-design`
- `platform` → `ev-ci`, `ev-not-verified`
- `privacy` → `ev-ledger`
- `lint` → `ev-lint`, `ev-gate-design`
- `scope` → `ev-limits`
- `tests` → `ev-tests`, `ev-verification`, `ev-ci`
- `guards` → `ev-guards`, `ev-verification`
- `real-runs` → `ev-verification`
- `reviews` → `ev-review`, `ev-limits`
- `not-verified` → `ev-not-verified`
- `quickstart` → `ev-verification`, `ev-tests`

</details>
