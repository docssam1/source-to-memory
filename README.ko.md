[English](README.md) | [한국어](README.ko.md)

# Evidence Circuit Skills

<p align="center">
  <img src="assets/evidence-gated-learning-pipeline-hero.png" alt="비공개 원본이 근거 회로와 독립 검수를 거쳐 학습 결과물이 되는 과정" width="100%">
</p>

> **AI에게 만드는 법만 가르치지 않습니다. 전문가의 판단을 명시하고, 검사하고, 되돌리고, 승인된 결과만 배포하게 합니다.**

이것은 또 하나의 프롬프트 모음이나 OCR 보관함이 아닙니다. 교육 전문가의 암묵지를 정확한 원본 위치, 분야별 정답 계약, validator 증거, 독립 검수, 회귀 검사, 실행 가능한 인수인계로 바꾸는 운영 스킬입니다.

## 개요

이 저장소는 비공개 원본 자료를 공개 저장소에 복사하지 않으면서, 출처에 근거한 학습 자료를 만들고 검토하기 위한 두 개의 설치형 에이전트 스킬을 제공합니다.

- `source-to-memory`는 원본 파일의 텍스트를 OCR로 추측하는 대신, 사람이 확인한 페이지 단위 사실과 위치 정보를 로컬 메모리로 기록합니다.
- `evidence-gated-learning-pipeline`은 그 근거를 교육용 콘텐츠로 발전시키는 과정을 단계별 원장으로 관리하고, 검토되지 않은 결과가 공개 단계로 넘어가지 않도록 차단합니다.

두 스킬은 Codex, Claude, 그리고 공통 `.agents/skills` 규칙을 읽는 에이전트에서 사용할 수 있습니다.

## 포함된 스킬

| 스킬 | 용도 | 로컬 상태 |
| --- | --- | --- |
| `source-to-memory` | 사람이 확인한 출처 사실, 지문, 위치 정보, 검증 상태를 기록하고 조회합니다. | 기본값: `.source-memory/` |
| `evidence-gated-learning-pipeline` | 수집, 근거 연결, 저작, 검토, 공개 준비 단계를 추적합니다. | 기본값: `.evidence-pipeline/` |

두 로컬 상태 디렉터리는 공개 Git 기록에 포함하지 않아야 합니다. 설치 프로그램도 스킬을 복사할 때 캐시와 로컬 데이터 파일을 제외합니다.

## 두 스킬의 연동 방식

1. `source-to-memory`로 원본 자료를 직접 확인하고, 출처 위치와 검증된 사실만 기록합니다.
2. 파이프라인 항목에서 해당 근거 레코드를 참조합니다.
3. `evidence-gated-learning-pipeline`으로 초안, 검토, 개인정보 확인, 공개 준비 상태를 관리합니다.
4. 자동 검사를 통과한 뒤에도 사람이 원본, 저작권, 정답, 개인정보를 직접 검토합니다.

메모리는 근거의 출처를 보존하고, 파이프라인은 그 근거가 공개 가능한 결과물로 변환되는 과정을 보존합니다.

![Evidence Circuit 로드맵](assets/evidence-circuit-roadmap.svg)

## 새로 만들기 전에 재사용

새 작업을 설계하기 전에 현재 저장소, 작업 폴더, Git 기록, 작업 원장, 인수인계서, 출처 메모리, 설치된 스킬에서 같은 기능과 별칭을 먼저 찾습니다. 같은 검증 work key가 있으면 재사용하고, 진행 중이면 이어받고, 오래된 작업이면 영향받은 gate만 다시 검사합니다.

실제 기능 공백이 있을 때만 외부 스킬을 찾습니다. 후보는 적합성, 기존 스킬과의 중복, 라이선스, 권한, 의존성, 유지 상태, 보안, 테스트를 비교해 먼저 추천합니다. 사용자 승인과 라이선스 확인 없이 제3자 스킬을 설치하거나 복사하지 않습니다.

## 설치

기본 설치는 두 스킬을 공통 사용자 스킬 루트에 설치합니다.

### 설치 대상

| 대상 | PowerShell | POSIX | 설치 위치 |
| --- | --- | --- | --- |
| 공통 에이전트 | `Common` | `common` | `$HOME/.agents/skills` |
| Claude 전용 | `Claude` | `claude` | `$HOME/.claude/skills` |
| Codex 호환 경로 | `CodexHome` | `codex-home` | `$CODEX_HOME/skills` |

`Common`은 Codex를 포함한 공통 `.agents` 규칙 지원 에이전트의 권장 대상입니다. Claude에 명시적으로 설치하려면 `Claude`를 함께 선택할 수 있습니다. `CodexHome`은 공통 대상 대신 사용하는 선택적 호환 경로이며, `CODEX_HOME`이 설정되어 있어야 합니다. 같은 스킬의 중복 복사를 피하기 위해 공통 대상과 Codex 호환 대상을 동시에 선택할 수 없습니다.

### Windows PowerShell

```powershell
# 변경 없이 설치 계획 확인
.\install-global.ps1 -DryRun

# 두 스킬을 공통 에이전트 위치에 설치
.\install-global.ps1

# 한 스킬을 공통 위치와 Claude 전용 위치에 설치
.\install-global.ps1 -Skill evidence-gated-learning-pipeline -Target Common,Claude

# CODEX_HOME 호환 위치와 Claude 전용 위치에 두 스킬 설치
.\install-global.ps1 -Skill all -Target CodexHome,Claude
```

### macOS와 Linux

```sh
# 변경 없이 설치 계획 확인
sh ./install-global.sh --dry-run

# 두 스킬을 공통 에이전트 위치에 설치
sh ./install-global.sh

# 한 스킬을 공통 위치와 Claude 전용 위치에 설치
sh ./install-global.sh --skill evidence-gated-learning-pipeline --target common --target claude

# CODEX_HOME 호환 위치와 Claude 전용 위치에 두 스킬 설치
CODEX_HOME="$HOME/.codex" sh ./install-global.sh \
  --skill all --target codex-home --target claude
```

### 설치 안전 장치

두 설치 프로그램은 다음 순서로 동작합니다.

1. 선택한 각 소스 디렉터리에 유효한 `SKILL.md`가 있고 선언된 스킬 이름이 맞는지 확인합니다.
2. 소스와 대상 경로에서 심볼릭 링크를 거부하며, Windows에서는 reparse point도 거부합니다.
3. 캐시, 로컬 원장, 환경 파일, 임시 파일을 제외한 뒤 대상 루트 안의 임시 디렉터리에 스킬을 준비합니다.
4. 준비된 복사본을 검증한 다음 기존 설치를 백업하고 새 설치로 교체합니다.
5. 설치된 `SKILL.md`를 다시 검증하고, 실패하면 기존 설치를 복원합니다.

`-DryRun` 또는 `--dry-run`은 소스, 대상, 충돌을 검사하지만 파일을 만들거나 바꾸지 않습니다.

## 빠른 시작

### 출처 메모리

Windows:

```powershell
py -3 skill/source-to-memory/scripts/source_memory.py init `
  .source-memory/source-memory.json `
  --name "검증된 프로젝트 원본" --root "D:/private/sources"

py -3 skill/source-to-memory/scripts/source_memory.py check `
  .source-memory/source-memory.json
```

macOS와 Linux:

```sh
python3 skill/source-to-memory/scripts/source_memory.py init \
  .source-memory/source-memory.json \
  --name "Verified project sources" --root "/private/sources"

python3 skill/source-to-memory/scripts/source_memory.py check \
  .source-memory/source-memory.json
```

원본 파일, 학생 정보, 정답지 또는 비공개 경로를 공개 저장소에 복사하지 마십시오. 메모리에는 필요한 최소한의 확인 사실, 지문, 위치 정보, 검증 상태만 기록하십시오.

### 파이프라인 원장

Windows:

```powershell
py -3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py init `
  .evidence-pipeline/pipeline.json `
  --id math-unit --title "수학 단원" --domain math `
  --objective "원본 구조, 정답, 화면, 공개 근거를 검증" `
  --learner-stage "초등 3학년, 2022 개정 교육과정" `
  --release-authority "교육과정 검수 책임자"

py -3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py check `
  .evidence-pipeline/pipeline.json
```

macOS와 Linux:

```sh
python3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py init \
  .evidence-pipeline/pipeline.json \
  --id science-unit --title "Science unit" --domain science \
  --objective "Verify claims, diagrams, and release evidence" \
  --learner-stage "Grade 5, 2022 curriculum" \
  --release-authority "science-lead"

python3 skill/evidence-gated-learning-pipeline/scripts/pipeline_gate.py check \
  .evidence-pipeline/pipeline.json
```

명령 이름과 인수는 설치된 스킬의 `SKILL.md`와 각 명령의 `--help`를 기준으로 사용하십시오.

## 영역별 호출

### 수학

수학 작업에서는 문제, 공식 정답, 풀이 단계, 그림 또는 좌표를 각각 근거에 연결하십시오. 계산이나 OCR 추정만으로 출처 확인을 대체하지 말고, 정답이 원본과 맞는지 사람이 확인한 뒤 공개 단계로 이동하십시오.

예시 요청:

> 근거 게이트 학습 파이프라인을 사용해 이 수학 세트를 등록하고, 각 문항을 공식 정답에 연결한 뒤 검토되지 않은 문항의 공개를 차단해 주세요.

### 기하 호출

기하 자료는 도형, 표시, 좌표축, 단위, 방향이 문장만큼 중요합니다. 다음 호출은 기존 렌더러 재사용, 계산된 좌표, 실제 화면, 원본 구조와 단일 정답을 한 계약으로 묶습니다.

```text
$source-to-memory $gfield-single-answer-visibility $iterate-until-verified를 사용해.
기존 Geometry SVG 렌더러를 먼저 조사하고 재사용해. 좌표를 눈대중으로
그리지 말고 점·선분 모델에서 계산해 SVG를 생성해. PC·모바일·A4 렌더
화면을 검사하고 원본 구조, 시선, 단일 정답이 모두 확인될 때까지
완료라고 하지 마.
```

위 문구에 이름이 나온 보조 스킬은 선택 사항입니다. 실제 설치 위치와 `SKILL.md`를 먼저 확인하며, 이 저장소가 해당 보조 스킬을 자동 설치하거나 재배포하지는 않습니다. 없으면 이 스킬의 출처·단일답·가시성·반복 검증 규칙으로 같은 검수를 수행합니다.

### 영어

영어 작업에서는 지문, 문항, 선택지, 어휘 설명, 답의 근거를 구분하여 연결하고 학년·연령·교육과정·언어 숙달도에 맞는지 검증하십시오. 저작권이 있는 지문 전체를 원장이나 공개 결과물에 복사하지 말고, 필요한 최소한의 위치 정보와 사람이 확인한 파생 사실만 보존하십시오.

보호된 원문을 구할 수 없다는 이유로 합법적인 새 지문 창작까지 막지 않습니다. 잠그는 것은 원문 복원이나 근거 없는 원문 충실성 주장뿐입니다. 새 연습 지문이 허용된 작업은 표현·구성·사례를 독립적으로 창작하고 `authoring_mode: newly-authored`로 표시한 뒤, 해당 학년·리딩 그레이드·숙련도의 어휘·문장·배경지식·추론 수준과 정답 근거를 별도로 검증합니다. 새 지문은 원문 부재 때문이 아니라 자체 수준·정답 검수 결과에 따라 통과하거나 수정됩니다. `source-faithful`과 `licensed-adaptation`은 현재 검증된 출처 기록이 반드시 필요합니다.

예시 요청:

> 근거 게이트 학습 파이프라인으로 이 영어 독해 세트를 추적하고, 각 답의 근거 위치와 저작권 검토 상태를 기록해 주세요.

### 과학

과학 작업에서는 주장, 관찰, 실험 조건, 단위, 표나 그림, 정답 근거를 각각 추적하십시오. 과학적 타당성, 단위, 안전 관련 설명은 공개 전 사람이 검토해야 합니다.

예시 요청:

> 근거 게이트 학습 파이프라인으로 이 과학 활동을 준비하고, 모든 주장과 표를 출처에 연결한 뒤 단위와 안전 설명을 검토 대상으로 표시해 주세요.

### 절차형 개념·풀이 수업

개념의 핵심이 완성된 그림이 아니라 만들어 가는 순서라면 [절차형 개념 수업 계약](skill/evidence-gated-learning-pipeline/references/progressive-concept-lessons.md)을 추가로 적용합니다. 검증된 생성기 데이터에서 장면을 만들고, 한 단계마다 볼 곳을 하나만 두며, 좌표는 모델에서 계산합니다. 설명용·답안용 인쇄 화면은 움직임 없이도 풀이 순서를 설명해야 하지만 학생 시험지는 풀이와 정답이 보이지 않도록 분리합니다. PC·모바일·인쇄 화면, 조작, 시선, 정답 계약을 실제 증거로 남기고 자동 검사가 있는 경우에만 고장 유도 검사를 요구합니다. 정적인 사실에는 이 방식을 억지로 적용하지 않으며, 영어 듣기나 발음 수업에서는 소리와 시간이 학습 내용이 될 수 있으므로 영어 계약을 우선합니다.

## 개인정보와 공개

- 원본 문서, 학생 데이터, 접근 토큰, 비공개 저장소 주소, 로컬 절대 경로를 커밋하지 마십시오.
- `.source-memory/`와 `.evidence-pipeline/`은 로컬 작업 상태로 취급하십시오.
- 공개 산출물에는 필요한 최소한의 출처 식별자와 파생 정보만 포함하십시오.
- 이름, 이메일, 학생 번호, 파일명, 메타데이터, 이미지 배경에 개인정보가 남아 있는지 사람이 직접 확인하십시오.
- `check --public`과 그 밖의 공개 스캔은 흔한 위험 패턴을 찾는 휴리스틱 검사입니다. 개인정보 인증, 저작권 허가 또는 공개 승인으로 간주할 수 없습니다.
- 공개 전에는 원본, 공식 정답, 라이선스 또는 사용 권한, 개인정보, 시각 자료를 사람이 검토해야 합니다.

## 저장소 구조

```text
skill/
  source-to-memory/
    SKILL.md
    scripts/
    references/
  evidence-gated-learning-pipeline/
    SKILL.md
    scripts/
    references/
      math.md
      english.md
      science.md
      progressive-concept-lessons.md
      discovery-and-dedup.md
      model-routing.md
      skill-quality.md
assets/
  evidence-gated-learning-pipeline-hero.png
  evidence-circuit-roadmap.svg
install-global.ps1
install-global.sh
README.md
README.ko.md
```

## 검증

변경 사항을 공개하기 전에 저장소에 포함된 테스트와 두 설치 프로그램의 dry-run을 실행하십시오. 실제 설치를 검사할 때는 격리된 임시 `HOME` 또는 `CODEX_HOME`을 사용하고 다음을 확인하십시오.

- 두 스킬 설치와 단일 스킬 설치가 모두 동작합니다.
- 공통 대상, Claude 대상, Codex 호환 대상이 올바른 루트로 해석됩니다.
- 캐시와 로컬 상태가 설치 복사본에서 제외됩니다.
- 기존 설치를 교체한 뒤 `SKILL.md`가 검증됩니다.
- 심볼릭 링크 또는 reparse point 대상이 거부됩니다.
- 실패한 교체가 이전 설치를 복원합니다.

자동 검증은 원본과 결과물에 대한 사람의 검토를 대체하지 않습니다.

## 이 스킬도 틀릴 수 있습니다

파이프라인은 진실을 보장하는 권위가 아니라 오류를 드러내고 추적하기 위한 운영 규칙입니다. 규칙이 오래되거나, 정상 작업을 잘못 막거나, 오류를 놓치거나, 한 프로젝트의 가정을 보편 규칙처럼 만들 수 있습니다.

따라서 중요한 스킬 변경은 gate와 validator 버전을 기록하고, 반드시 통과해야 하는 사례·실패해야 하는 사례·판단 불가로 잠겨야 하는 사례·과거 회귀 사례를 함께 검사합니다. 규칙 작성자가 보지 않은 보류 표본, 독립 검수, 여러 운영체제의 설치 검사, 되돌리기 지점도 필요합니다. 테스트가 모두 통과했다는 사실은 검사한 계약만 통과했다는 뜻이며, 모든 원본·정답·공개가 옳다는 증명은 아닙니다.

현재의 제한된 독립 검수 기록은 [audits/2026-08-30-independent-review.md](audits/2026-08-30-independent-review.md)에 있습니다. 수학·영어·과학의 통과·실패·잠금 정책 사례는 [tests/fixtures/domain-holdout.json](tests/fixtures/domain-holdout.json)에, 실제 validator 실행 회귀검사는 [tests/test_pipeline_gate.py](tests/test_pipeline_gate.py)에 보존합니다.

## 라이선스

이 저장소의 코드와 문서는 [MIT License](LICENSE)에 따라 제공됩니다.

MIT 라이선스는 입력 원본, 문제 은행, 답안, 학생 데이터, 제3자 콘텐츠에 대한 권리를 부여하지 않습니다. 해당 자료와 로컬 메모리, 파이프라인 원장, 생성된 결과물은 각 소유권, 개인정보, 저작권, 라이선스 제한을 그대로 따릅니다.
