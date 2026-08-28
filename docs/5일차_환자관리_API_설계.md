# 5일차 - 환자 관리 및 진료기록 API 설계

> 참고 문서: `5일차 - 진료기록 사용자 요구사항 정의서` (REQ-PTNT-001~005, REQ-MDR-001~003, NFR-PTNT-001, NFR-MDR-001)

## 0. 공통 사항

- Base path: `/api/v1`
- **DB 스키마**: 로컬/공유 DB(`ai_health`)에 `users`, `patients`, `medical_records`, `xray_images`, `ai_analysis_results` 테이블이 이미 마이그레이션되어 있었으나(alembic 리비전 `45d9d061825c`), 해당 마이그레이션 파일이 저장소에 커밋되어 있지 않았다. 팀원 간 merge 충돌을 피하기 위해 **새 스키마를 만들지 않고 기존 DB 구조를 그대로 반영**했고, 누락되어 있던 `alembic/versions/45d9d061825c_initial_schema.py`를 이번에 추가해 히스토리를 복원했다.
- PK는 모두 `bigint`(users는 `int`) `AUTO_INCREMENT`이며, 프런트엔드(`static/pages.js`)가 기대하는 대로 응답 필드명은 `id`로 노출한다. `patients.phone` 컬럼은 API 상에서 `phone_number`로 매핑한다.
- 인증/인가(로그인, 역할 기반 접근 제어, `REQ-USER-*`)는 별도 파트 담당이며 아직 백엔드에 구현되어 있지 않다. 프런트엔드는 `Authorization: Bearer <token>` 헤더를 이미 붙여 요청하므로, 인증 모듈이 준비되면 각 라우터에 `Depends(get_current_user)`만 얹으면 되도록 계층을 분리해 두었다.
- **X-Ray 이미지는 `medical_records`가 아닌 별도 `xray_images` 테이블**에 저장된다 (`record_id`, `uploader_id` FK, `image_url`, `shooting_datetime`). `uploader_id`는 NOT NULL로 로그인 사용자를 요구하는데, 인증이 아직 없어 `MedicalRecordService`에서 **임시로 users 테이블의 첫 번째 사용자를 업로더로 사용**한다 (`TODO(REQ-USER)` 주석 처리, 인증 완료 시 실제 로그인 사용자 ID로 교체 필요).
- 공통 오류 응답: `{"detail": "메시지"}` (FastAPI 기본 형식)
- 모든 API는 3초 이내 응답한다 (NFR-PTNT-001, NFR-MDR-001).

## 1. 환자 관리 API

| 요구사항 ID | Method | Path | 설명 |
|---|---|---|---|
| REQ-PTNT-001 | POST | `/api/v1/patients` | 환자 등록 |
| REQ-PTNT-002 | GET | `/api/v1/patients` | 환자 목록 조회 (검색/필터) |
| REQ-PTNT-003 | GET | `/api/v1/patients/{patient_id}` | 환자 상세 조회 |
| REQ-PTNT-004 | PATCH | `/api/v1/patients/{patient_id}` | 환자 정보 수정 |
| REQ-PTNT-005 | DELETE | `/api/v1/patients/{patient_id}` | 환자 정보 삭제 (진료기록·X-Ray 이미지 영구 삭제 포함) |

### REQ-PTNT-001 환자 등록
- Request Body (`application/json`)
  ```json
  { "name": "홍길동", "age": 42, "gender": "male", "phone_number": "01012345678" }
  ```
  - `gender`: `"male"` | `"female"`
  - `phone_number`: 숫자 9~11자리 (DB 컬럼 `varchar(11)`)
- Response `201 Created`
  ```json
  {
    "id": 1, "name": "홍길동", "age": 42, "gender": "male",
    "phone_number": "01012345678", "created_at": "2026-08-28T10:00:00", "updated_at": null
  }
  ```

### REQ-PTNT-002 환자 목록 조회
- Query Parameters: `name`(부분일치), `gender`, `min_age`, `max_age`
- Response `200 OK`: `PatientListItem[]` (id, name, age, gender, phone_number, created_at, updated_at)

### REQ-PTNT-003 환자 상세 조회
- Response `200 OK`: `{ "id": 1, "name": "홍길동", "gender": "male", "phone_number": "01012345678", "age": 42 }`
- `404 Not Found`: 존재하지 않는 환자

### REQ-PTNT-004 환자 정보 수정
- Request Body: `{ "name": "홍길동", "phone_number": "01099998888" }` (부분 수정 허용)
- Response `200 OK`: 수정된 환자 목록 항목 형태

### REQ-PTNT-005 환자 정보 삭제
- Response `204 No Content`
- 처리: 환자 row 삭제 시 `ON DELETE CASCADE`로 연관된 `medical_records`·`xray_images` row가 함께 삭제되고, 서비스 계층에서 로컬 저장소의 X-Ray 이미지 파일도 함께 제거한다.

## 2. 진료기록 API

| 요구사항 ID | Method | Path | 설명 |
|---|---|---|---|
| REQ-MDR-001 | POST | `/api/v1/medical-records` | 진료기록 등록 (X-Ray 이미지 업로드) |
| REQ-MDR-002 | GET | `/api/v1/patients/{patient_id}/medical-records` | 환자별 진료기록 목록 조회 |
| REQ-MDR-003 | GET | `/api/v1/medical-records/{record_id}` | 진료기록 상세 조회 |

### REQ-MDR-001 진료기록 등록
- Request: `multipart/form-data`
  - `patient_id` (int, 환자 고유 ID)
  - `chart_number` (str, 진료 차트 넘버 — **전체 환자 공통으로 UNIQUE**)
  - `symptoms` (str, 진료된 증상)
  - `xray_image` (file, 흉부 X-Ray 이미지 — jpeg/png)
- 처리:
  1. `patient_id`로 환자 존재 여부 확인 (없으면 `404`)
  2. 이미지 MIME 타입 검증 (jpeg/png 외 `400`)
  3. `medical_records` row 생성 — `chart_number` 중복 시 `409 Conflict`
  4. 이미지를 서버 로컬 저장소(`media/xray/`)에 저장하고, `xray_images` row 생성 (`record_id`, `uploader_id`(임시 placeholder), `image_url`, `shooting_datetime`=등록 시각)
- Response `201 Created`
  ```json
  {
    "id": 1, "patient_id": 1, "chart_number": "C-0001",
    "symptoms": "기침, 발열", "xray_image_url": "/media/xray/xxx.jpg",
    "created_at": "2026-08-28T10:10:00"
  }
  ```

### REQ-MDR-002 진료기록 목록 조회
- Response `200 OK`: `MedicalRecordListItem[]` (id, chart_number, symptoms — 100자 초과 시 말줄임, created_at)
- `404`: 존재하지 않는 환자

### REQ-MDR-003 진료기록 상세 조회
- Response `200 OK`: id, patient_id, chart_number, symptoms(전체), xray_image_url, created_at
- `404`: 존재하지 않는 진료기록

## 3. 데이터 모델 (기존 DB 반영)

- `patients(id PK, name, age, gender NULL, phone, created_at, updated_at)`
- `medical_records(id PK, patient_id FK→patients.id ON DELETE CASCADE, chart_number UNIQUE, symptoms, created_at, updated_at)`
- `xray_images(id PK, record_id FK→medical_records.id ON DELETE CASCADE, uploader_id FK→users.id ON DELETE RESTRICT, image_url, shooting_datetime, created_at)`
- `users`, `ai_analysis_results`: 타 파트(REQ-USER-*, REQ-PRED-*) 소유 테이블. FK 참조·alembic 스키마 동기화 목적으로만 모델을 함께 정의했다.

## 4. 계층 구조

`apis`(라우팅/요청검증) → `services`(비즈니스 로직, 파일 저장, 예외 처리) → `repositories`(DB 접근) → `models`(SQLAlchemy ORM)

## 5. 남은 과제 / 팀 공유 필요 사항

- `MedicalRecordService`의 업로더 placeholder(`UserRepository.get_first()`)는 REQ-USER 인증 파트가 완료되면 `Depends(get_current_user)`로 교체해야 한다.
- `alembic/versions/45d9d061825c_initial_schema.py`는 이미 적용된 스키마를 뒤늦게 기록한 것이므로, 다른 팀원이 이 리비전을 직접 만든 적이 있다면 충돌 여부를 확인해야 한다.
