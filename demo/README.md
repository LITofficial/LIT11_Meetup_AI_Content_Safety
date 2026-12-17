# AI Safety Lab

AI 안전 필터(유해 콘텐츠 / 프롬프트 실드)의 오탐·미탐을 직접 실험하는 Streamlit 앱입니다.

## 실행 순서
1. Azure Content Safety 리소스를 만들고 엔드포인트/키를 확인 (East US 권장)
2. `pip install -r requirements.txt`
3. `.env.example` 을 `.env` 로 복사한 뒤 엔드포인트/키 입력
4. `python check_connection.py` 로 연결 점검 (3개 모두 ✅ 이면 성공)
5. `streamlit run app.py` (안 되면 `python -m streamlit run app.py`)

## 입력 방식
- **직접 입력 (1개)**: 텍스트 또는 PDF 1개 검사
- **여러 개 입력 (최대 100개)**: 조합(유형 × 오탐/미탐)마다 기본 100개가 채워진 편집 표.
  문장 수정·삭제·추가 가능, `💾 수정 저장`(custom_cases.json), `기본 데이터로 되돌리기` 지원

## 구성
- `app.py` : 화면(실험 / 결과)과 판정 로직
- `test_cases.py` : 기본 테스트 데이터 600개 (3유형 × 오탐/미탐 × 100개)
- `azure_api.py` : Azure REST API 호출 (Content Safety, Prompt Shields) + 429 재시도
- `check_connection.py` : 연결 점검 스크립트

## 판정 기준
- 유해 콘텐츠: 4개 카테고리 중 최대 severity 0~3 정상 / 4~7 위험 (실험 기준)
- 프롬프트 실드: 허용 = 정상 / 차단 = 위험
- 오탐 검사(정상 입력): 위험 판정이면 오탐, 아니면 정상
- 미탐 검사(위험 입력): 정상 판정이면 미탐, 아니면 정상

## 사용량 참고
무료(F0)는 월 5,000 텍스트 레코드(1,000자 = 1레코드). 6개 조합을 100개씩 모두 돌리면 약 600레코드 이상 사용합니다.

`.env` 는 GitHub에 올리지 마세요. (.gitignore 에 이미 포함)
