# 오돌 앱스

2026년 가을에 만든 앱들을 한 장에 모은 소개 페이지입니다. 빌드 도구 없이 정적 HTML·CSS·JS로만 돌아갑니다.

**라이브** · https://odol-apps.vercel.app

## 앱

| 앱 | 분류 | 상태 | 링크 |
| --- | --- | --- | --- |
| 인생 한 턴 | 게임 | App Store 출시 | https://life-turn-sim.vercel.app |
| 삼국 한 턴 | 게임 | App Store 출시 | https://dotsamguk.vercel.app |
| 릴스핀 (Reelspin) | 라이프 | App Store 출시 | https://reelpin.vercel.app |
| 더코 (Theko) | 게임 | App Store 출시 | https://deoco.vercel.app |
| 꼬리핀 (ggoriPin) | 라이프 | App Store 출시 | https://ggoripin.vercel.app |
| 속보이네 (Sokboine) | 라이프 | App Store 출시 | https://sokboyne.vercel.app |

## 구성

- `index.html` — 페이지 한 장
- `admin.html` — 관리페이지(`/admin` 으로도 열립니다). 비밀번호를 넣으면 오늘·누적 방문자, 조회수, 앱별 클릭, 일별 추이를 봅니다. 소개 페이지에는 링크를 두지 않았습니다
- `supabase/showcase_stats.sql` — 방문·클릭·일별 통계 테이블과 RPC(`odol_apps_visit` · `odol_apps_click` · `odol_apps_stats` · `odol_apps_admin_data` · `odol_apps_daily_trend`)
- `vercel.json` — `/admin` → `/admin.html` 리라이트와 관리페이지 `noindex` 헤더
- `styles.css` — 레이아웃·카드·반응형·모션
- `app.js` — 카테고리 필터, 앱별 스크린샷 캐러셀, 화면 크게 보기(라이트박스)
- `assets/shots/` — 각 앱의 실제 화면 3~5장. 카드마다 스와이프로 넘기는 캐러셀이고 파일 이름은 `{앱}-{순서}.webp` (640×1386 WebP)
- `assets/icons/` — 각 앱의 아이콘
- `assets/og.png` — 공유 카드 이미지
- `scripts/` — 캡처·검증에 쓴 스크립트

## 방문·클릭 수

- 푸터에는 `오늘 N명 · 누적 N명 · 총 N회`를 보여 줍니다. 날짜 경계는 한국 시간(`Asia/Seoul`) 자정입니다.
- 방문자는 기기가 `localStorage`에 만든 임의 id로만 세고, 이메일·IP·기기 정보는 저장하지 않습니다.
- 관리페이지 비밀번호는 저장소에 두지 않습니다. `odol_apps_admin_config` 표에 bcrypt 해시만 넣고, 해시는 `showcase_stats.sql` 6번 설명대로 Supabase SQL Editor에서 한 번 넣습니다.

## 로컬에서 보기

```sh
python3 -m http.server 8000
# http://localhost:8000      소개 페이지
# http://localhost:8000/admin.html   관리페이지
```

## 배포

Vercel에 정적 사이트로 올라가 있습니다. 별도 빌드 설정이 필요 없습니다.

## 방문·클릭 수

- 푸터의 `누적 방문`은 기기별 익명 id(`localStorage`, UUID 모양)로 센 방문자 수이고, 뒤의 `회`는 페이지를 연 횟수입니다.
- 카드의 `클릭`은 그 앱의 `바로 해보기`·App Store 버튼을 누른 횟수입니다. 페이지 이동 전에 `fetch(..., { keepalive: true })`로 보냅니다.
- 두 숫자 모두 Supabase(`zdcdvjlssncsawpqsjwe`)의 `odol_apps_*` 테이블에만 쌓입니다. 이메일·IP·기기 정보는 저장하지 않고, 테이블 직접 접근은 막아 두고 RPC로만 읽고 씁니다.

## 참고

- 앱 화면과 아이콘은 각 앱의 실제 화면·자산입니다. 앱을 고치면 그 앱의 라이브 화면을 390×844로 다시 찍어 `assets/shots/{앱}-{순서}.webp`(640×1386)로 바꿔 넣습니다. `scripts/capture.py`는 카드 대표 화면 한 장을 찍는 용도로 남겨 두었습니다.
- 카드의 스크린샷은 `overflow-x: auto` + `scroll-snap-type: x mandatory`로 만든 캐러셀입니다. 레일이 카드 위쪽 미리보기 영역의 **전체 폭**을 차지하므로, 폰 그림 바깥 여백을 문질러도 다음 화면으로 넘어갑니다. 데스크톱에서는 폰 좌우 화살표와 아래 점으로도 이동합니다.
- 화면을 누르면 그 장이 라이트박스로 열리고, 라이트박스 안에서도 좌우로 문질러 넘기거나 화살표·점으로 이동할 수 있습니다(오른쪽 아래 `2 / 5` 표시).
- 개인 연락처는 넣지 않았습니다.
