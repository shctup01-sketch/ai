# 무료 테스트 서버 배포 가이드 (Render)

휴대폰이나 PC 브라우저만 있으면 됩니다. 프로그램 설치는 필요 없어요.
다 하고 나면 친구들과 같은 마을에서 함께 늑대를 사냥할 수 있는 주소가 생깁니다.

> 한국 정식 서비스용(서울 서버, 유료)은 [DEPLOY_LIGHTSAIL_KO.md](DEPLOY_LIGHTSAIL_KO.md) 를 보세요.

---

## 0. 시작 전에 확인할 것

- GitHub 저장소 **shctup01-sketch/ai** 에 다음이 올라가 있어야 합니다.
  - `server/` 폴더 전체
  - `rpg/world/` 폴더 (서버가 읽는 땅)
- GitHub 계정에 로그인할 수 있어야 합니다.

## 1. Render 가입하기

1. 브라우저에서 **https://render.com** 을 엽니다.
2. 오른쪽 위 **Get Started** (또는 Sign Up) 를 누릅니다.
3. **GitHub** 버튼을 눌러 GitHub 계정으로 가입합니다. (이메일 인증 메일이 오면 눌러 주세요.)
4. 무료 웹 서비스는 카드 등록 없이 만들 수 있습니다. 혹시 결제 정보를 묻는 화면이 나오면 무료(Free) 플랜인지 다시 확인하세요.

## 2. 서버 만들기 (웹 서비스)

1. Render 대시보드에서 위쪽 **+ New** → **Web Service** 를 누릅니다.
2. **Git Provider → GitHub** 를 고르고, 처음이면 **Configure account / Connect** 를 눌러 권한을 줍니다.
   - "Only select repositories" 를 고르고 **ai** 저장소만 체크해도 됩니다.
3. 목록에서 **shctup01-sketch/ai** 옆의 **Connect** 를 누릅니다.
4. 설정 화면을 아래처럼 채웁니다. (모르는 칸은 그대로 두세요.)

   | 칸 | 입력 |
   |---|---|
   | Name | `draen-server` (원하는 이름. 주소에 들어갑니다) |
   | Region | **Singapore** (한국에서 가장 가까움) |
   | Branch | `main` (PR #1 을 합친 뒤) — 합치기 전이면 `ccr-7c6b1095-v7y1gf` |
   | Language (또는 Runtime) | **Docker** |
   | Root Directory | **비워 두기** |
   | Instance Type | **Free** |

5. 아래 **Advanced** 를 펼쳐서:

   | 칸 | 입력 |
   |---|---|
   | Dockerfile Path | `server/Dockerfile` |
   | Docker Build Context Directory | `.` (점 하나) |
   | Health Check Path | `/health` |

6. **Environment Variables** 에서 **Add Environment Variable** 을 눌러 추가합니다.

   | Key | Value |
   |---|---|
   | `TRUST_PROXY` | `1` |
   | `ORIGINS` (선택) | `https://shctup01-sketch.github.io` (이 사이트에서 연 게임만 접속 허용) |

7. 맨 아래 **Deploy Web Service** 를 누릅니다.
8. 로그 화면이 나옵니다. 몇 분 뒤 `[draen] listening on ...` 과 **Live** 표시가 보이면 성공입니다.

> 다른 방법 (Blueprint): **+ New → Blueprint** → 저장소 선택 → Blueprint 파일 경로에 `server/render.yaml` 입력.
> 위 설정이 파일에 다 들어 있습니다. 화면이 다르거나 경로 입력 칸이 없으면 위의 2번 방법을 쓰세요.

## 3. 서버 주소 확인하기

1. 서비스 화면 왼쪽 위 이름 아래에 주소가 있습니다. 예: `https://draen-server-abcd.onrender.com`
2. 그 주소 뒤에 `/health` 를 붙여 열어 봅니다: `https://draen-server-abcd.onrender.com/health`
   `{"ok":true, "players":0, ...}` 같은 글자가 보이면 서버가 살아 있는 것입니다.

## 4. 게임 열기

아래 주소에서 `<host>` 자리에 내 서버 주소(https:// 없이)를 넣어 엽니다.

```
https://shctup01-sketch.github.io/ai/rpg/?server=<host>
```

예: `https://shctup01-sketch.github.io/ai/rpg/?server=draen-server-abcd.onrender.com`

이 주소를 친구에게 보내면 같은 서버에서 만납니다. (`?server=` 가 없으면 지금처럼 혼자 하는 게임입니다.)

## 5. 무료 요금제에서 꼭 알아둘 점 (솔직하게)

- **잠들기**: 15분 동안 아무도 접속하지 않으면 서버가 잠듭니다. 다음 사람이 들어올 때 깨어나는데
  **첫 접속이 1분 정도 걸립니다.** 게임 화면이 "연결 중"에서 잠시 멈춰 있어도 기다리면 됩니다.
  `/health` 주소를 먼저 한 번 열어 두면 서버를 미리 깨울 수 있어요.
- **진행 저장이 초기화될 수 있음**: 무료 서버에는 영구 저장 디스크가 없습니다. 서버가 잠들었다 깨거나,
  다시 배포되면 **레벨/루엔/물약 같은 서버 저장 내용이 처음으로 돌아갈 수 있습니다.** 테스트용으로만 쓰세요.
- **성능**: 무료 서버는 CPU가 작습니다. 30~40명 테스트에는 충분하지만 그 이상은 보장하지 않습니다.
- **월 사용 시간**: 무료 웹 서비스는 한 달 사용 시간이 정해져 있습니다(계정당 약 750시간). 서비스 하나만 켜 두면 보통 넘지 않습니다.
- **업데이트**: GitHub `main` 에 새 코드가 올라가면 Render가 알아서 다시 배포합니다(몇 분 걸림, 그동안 접속이 끊깁니다).

## 6. 문제가 생기면

| 증상 | 확인할 것 |
|---|---|
| 배포 로그에 `Dockerfile` 을 못 찾음 | Dockerfile Path 가 `server/Dockerfile`, Build Context 가 `.` 인지 |
| 게임이 서버에 연결 안 됨 | `?server=` 뒤에 서버 주소가 맞게 들어 있는지. 첫 접속이면 1분 기다리기 |
| 접속이 거부됨 (403) | `ORIGINS` 값이 게임 주소(`https://shctup01-sketch.github.io`)와 정확히 같은지, 아니면 지우기 |
| 상태 보기 | Render 서비스 화면의 **Logs**, 또는 `/health` 주소 |
