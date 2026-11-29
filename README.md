# 만든 것들

2026년 가을에 만든 앱 일곱 개를 한 장에 모은 소개 페이지입니다. 빌드 도구 없이 정적 HTML·CSS·JS로만 돌아갑니다.

**라이브** · https://odol-apps.vercel.app

## 앱

| 앱 | 분류 | 상태 | 링크 |
| --- | --- | --- | --- |
| 인생 한 턴 | 게임 | App Store 출시 | https://life-turn-sim.vercel.app |
| 삼국 한 턴 | 게임 | App Store 출시 | https://dotsamguk.vercel.app |
| 릴스핀 (Reelspin) | 라이프 | App Store 심사 중 | https://reelpin.vercel.app |
| 더코 (Theko) | 게임 | 출시 예정 | https://deoco.vercel.app |
| 테이크원 (TakeOne) | 크리에이터 | 웹 서비스 | https://shorts-studio-navy.vercel.app |
| 꼬리핀 (ggoriPin) | 라이프 | 웹 서비스 | https://ggoripin.vercel.app |
| 속보이네 (Sokboine) | 라이프 | 웹 서비스 | https://sokboyne.vercel.app |

## 구성

- `index.html` — 페이지 한 장
- `styles.css` — 레이아웃·카드·반응형·모션
- `app.js` — 카테고리 필터, 화면 크게 보기(라이트박스)
- `assets/shots/` — 각 앱의 실제 라이브 화면을 390×844로 캡처한 이미지 (WebP)
- `assets/icons/` — 각 앱의 아이콘
- `assets/og.png` — 공유 카드 이미지
- `scripts/` — 캡처·검증에 쓴 스크립트

## 로컬에서 보기

```sh
python3 -m http.server 8000
# http://localhost:8000
```

## 배포

Vercel에 정적 사이트로 올라가 있습니다. 별도 빌드 설정이 필요 없습니다.

## 참고

- 앱 화면과 아이콘은 각 앱의 실제 화면·자산입니다. 앱을 고치면 `scripts/capture.py`로 화면을 다시 찍어 갱신합니다.
- 개인 연락처는 넣지 않았습니다.
