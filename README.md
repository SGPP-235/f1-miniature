# 2027 그랑프리 미니어처

틸트시프트 디오라마 느낌으로 F1 서킷을 보여주는 웹페이지입니다. 2027 시즌 캘린더 순서로 트랙을 고르고, 2025 그랑프리가 어떻게 진행됐는지 다시보기로 살펴볼 수 있습니다. 직접 주행은 보조 모드입니다.

- 게시 페이지: https://claude.ai/artifact/R7t6sxgKBcVbD5K1ruKtsG
- 완성된 트랙: 바레인(2025 바레인 GP 다시보기), 스즈카 R4(2025 일본 GP 다시보기)

## 실행

`index.html` 하나로 동작하는 정적 페이지입니다. Three.js 0.160은 importmap으로 jsdelivr에서 불러옵니다. `jp/*.json`을 fetch로 읽기 때문에 파일을 직접 열지 말고 정적 서버로 여세요.

```
python3 -m http.server 8000
# http://localhost:8000/#bahrain 또는 #suzuka
```

## 조작

- 시점 버튼 또는 C: 추적, 주변, 전체 조망. 마우스 드래그나 휠을 쓰면 자유 시점(F 켜고 끔, Z 이동 초기화)
- 낮/밤 버튼 또는 N, 스타일 버튼 또는 G(실사/로우폴리), M 미니어처 효과 끔/켬
- 햄버거 메뉴: 그래픽 스타일, 모드(다시보기/직접 주행), 주요 장면, 팀, 2027 캘린더

## 폴더

| 경로 | 내용 |
| --- | --- |
| `index.html` | 페이지 전체(트랙 데이터, 장면 생성, 다시보기, 후처리 셰이더, UI) |
| `tex/` | 노면, 잔디, 자갈 등 텍스처와 트랙 주변 위성사진 |
| `jp/bahrain.json`, `jp/suzuka.json` | 트랙별 지형(DEM), 고저, 나무·건물 배치 데이터 |
| `jp/*.py` | 위성사진, DEM 내려받기와 분류, 데이터 생성 스크립트(중간 산출물 .npy와 큰 원본 png는 저장소에서 제외) |
| `jp/race.json` | 2025 일본 GP 랩 데이터 |
| `work/` | 바레인 보조 코스 선형 추출(위키미디어 공용 SVG 기반) |
| `logos/`, `models/`, `env.jpg` | 팀 로고, 바위·관목 모델, 환경 조명 |
| `tools/` | Playwright 검사 스크립트(`npm install` 후 저장소 루트에서 `node tools/race.mjs` 등 실행) |

## 데이터 출처

- 서킷 중심선: bacinger/f1-circuits GeoJSON
- 랩 데이터: TracingInsights 2025
- 스즈카 항공사진과 DEM: 일본 국토지리원(GSI) 지리원 타일
- 바레인 위성사진: Sentinel-2 cloudless 2020 by EOX IT Services GmbH (CC BY 4.0, Copernicus Sentinel data 2020)
- 바레인 보조 코스: Wikimedia Commons `Bahrain_International_Circuit--Grand_Prix_Layout.svg`
- 텍스처와 모델: Poly Haven(CC0) 기반 재가공
- 트랙 광고 문구는 가상 브랜드입니다.
