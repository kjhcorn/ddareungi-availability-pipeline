# 설정 가이드 (직접 하셔야 하는 일)

코드는 다 준비돼 있습니다. 아래 다섯 단계는 계정과 인증키가 필요해서 직접 하셔야 합니다. 30~40분 걸립니다.

## 1. 서울 열린데이터광장 인증키

1. [서울 열린데이터광장](https://data.seoul.go.kr)에 가입하고 로그인합니다.
2. "서울시 공공자전거 실시간 대여정보" 데이터셋 페이지에서 Open API 인증키를 신청합니다(일반 인증키).
3. 받은 키를 메모해 둡니다. **GitHub 코드나 README에 절대 붙여 넣지 마세요.** 4단계의 Secrets에만 넣습니다.

확인: 브라우저 주소창에 아래 주소를 넣고(`인증키` 자리에 본인 키) JSON이 나오면 성공입니다.

```
http://openapi.seoul.go.kr:8088/인증키/json/bikeList/1/5/
```

## 2. BigQuery 프로젝트와 데이터셋

1. [Google Cloud 콘솔](https://console.cloud.google.com)에서 새 프로젝트를 만듭니다(예: `ddareungi-pipeline`). 프로젝트 ID를 메모합니다.
2. BigQuery 화면으로 가면 결제 정보 없이 **샌드박스**로 쓸 수 있습니다.
3. 데이터셋을 만듭니다. 이름 `ddareungi`, 위치 `asia-northeast3 (서울)`.

샌드박스의 제약은 알고 시작하세요.
- 테이블과 파티션이 **60일 뒤 자동 삭제**됩니다. 이 프로젝트는 수집 시각으로 파티션을 나눠 두어서, 늘 "최근 60일"이 남는 구조로 동작합니다.
- 60일보다 길게 모으고 싶으면 결제 계정을 연결해 샌드박스를 벗어나면 됩니다. 이 규모(하루 약 6만 행)는 무료 한도(저장 10GB, 조회 월 1TB) 안이지만, 결제 계정을 연결하는 건 본인 판단으로 하세요.

## 3. 서비스 계정 키

GitHub Actions가 BigQuery에 쓰려면 전용 계정이 필요합니다.

1. 콘솔 → IAM 및 관리자 → 서비스 계정 → 서비스 계정 만들기 (이름 예: `github-collector`)
2. 역할 두 개를 줍니다: **BigQuery 데이터 편집자**, **BigQuery 작업 사용자**
3. 만든 계정 → 키 → 키 추가 → JSON. 파일이 내려받아집니다.
4. 이 파일도 **GitHub에 올리면 안 됩니다.** 4단계에서 내용을 Secrets에 붙여 넣은 뒤 파일은 안전한 곳에 두거나 지우세요.

## 4. GitHub 저장소와 Secrets

1. GitHub에서 새 저장소를 만듭니다. 이름 예: `ddareungi-availability-pipeline` (Public 권장. Public 저장소는 Actions 실행 시간이 무료입니다)
2. 이 폴더의 파일을 올립니다(저장소를 만들고 알려주시면 제가 올려 드릴 수 있습니다).
3. 저장소 → Settings → Secrets and variables → Actions → New repository secret 으로 세 개를 등록합니다.

| 이름 | 값 |
| --- | --- |
| `SEOUL_API_KEY` | 1단계 인증키 |
| `GCP_PROJECT` | 2단계 프로젝트 ID |
| `GCP_SA_KEY` | 3단계 JSON 파일 내용 전체 |

## 5. 첫 실행과 확인

1. 저장소 → Actions → `collect` → Run workflow 로 한 번 수동 실행합니다.
2. 초록색으로 끝나면 BigQuery에 `raw_snapshots` 테이블이 생깁니다. 로그에 "대여소 N곳 수집"이 찍힙니다.
3. 이후에는 매시간 자동으로 돕니다. 하루 한 번 `build-marts`가 집계 테이블을 다시 만듭니다.
4. 2주 정도 쌓이면 분석을 시작합니다(재배치 후보 쿼리는 평일 10일 이상 데이터를 씁니다).

## 문제가 생기면

- `SEOUL_API_KEY 환경변수가 없습니다` → Secrets 이름 오타 확인
- `API 오류: INFO-100` → 인증키 오류. 키를 다시 확인
- `데이터 검사 실패` → 의도한 동작입니다. 그 회차는 적재하지 않았습니다. 같은 오류가 계속되면 로그를 보여주세요
- GitHub의 예약 실행은 몇 분씩 늦거나 가끔 건너뛸 수 있습니다. `sql/02_collection_health.sql`로 빠진 시간을 확인합니다
