# 캐릭터 스프라이트 도구 (드라엔)

3D 캐릭터를 게임에 들어가는 그림 시트(8방향 × 6동작)로 바꾸는 도구입니다.
기사와 같은 카메라·조명·크기로 찍기 때문에, 새 캐릭터도 게임 안에서 기사와 같은 크기와 위치로 보입니다.

## 파일
- `hero2.html` — 렌더러. 캐릭터 목록(`CH`)과 동작 목록(`CLIPS`)이 들어 있습니다.
- `h2run.js` — 렌더러를 브라우저(Playwright)로 실행해 PNG로 저장합니다.
- `c2all.sh` — 캐릭터마다 8방향 × 6동작을 모두 렌더링합니다(`CHARS="archer_m"` 처럼 골라서 실행 가능).
- `c2pack.py` — 렌더 결과를 192px 픽셀 시트로 줄여 `rpg/chars/<id>/0~5.webp`, `port.webp`로 저장하고, 걷기 보폭 값을 출력합니다.
- `pix2.py` — 기사와 같은 픽셀 보정.
- `assets/`, `c2/` — 기본 몸, 옷, 머리카락, 동작 모음(Quaternius, CC0). 텍스처는 1024px로 줄여 두었습니다.

## 이 저장소에 없는 동작 파일 두 개
레인저(`archer_m`, `archer_f`)와 드루이드(`druid_m`, `druid_f`)를 다시 구우려면 `c2/elf.glb`, `c2/dru.glb`가 필요합니다. Mixamo에서 옮겨 온 동작으로 보여 비공개 보관함 `draen-assets`의
`motions/charsprite-c2/`에 두었습니다. 두 파일을 `c2/`에 복사해서 쓰고, 커밋하지 않습니다(`.gitignore`에 있음). 다른 캐릭터와 몬스터는 이 파일 없이 구워집니다.

## 사용 순서
```
node h2run.js "?ch=archer_f&look=1&rows=idle,walk,atk" c2out/look.png   # 미리보기(4방향)
CHARS="archer_f" bash c2all.sh                                         # 전체 렌더
node h2run.js "?ch=archer_f&port=1" c2out/port_archer_f.png            # 초상화
python3 c2pack.py archer_f                                             # 게임 폴더로 저장 + 걷기 보폭 출력
```
그다음 `rpg/chars/chars.json`의 해당 항목(`dir`, `port`, `walk`)을 확인하고, `rpg/index.html`의 `V` 값을 올립니다.

## 직접 만든 3D 모델로 바꾸기
`hero2.html`의 `CH`에 한 줄을 추가합니다. 예시 `sample_model`을 참고하세요.
```
my_archer: { model: 'mine/archer.glb', weapon: 'bow', hand: 'hand_r', clips: { idle: 'Idle', walk: 'Walk', atk: 'Shoot', skill: 'Shoot', hit: 'Hit', death: 'Death' } }
```
- `model`: 리깅된 사람형 모델 1개(.glb 권장). 키 약 1.8m, 발이 바닥(y=0)에 닿게.
- `clips`: 모델에 동작이 들어 있으면 그 이름을 적습니다. 없으면 이 도구의 공용 동작을 쓰는데,
  그때는 뼈 이름이 Quaternius/언리얼 마네킹 방식(pelvis, spine_01, Head, hand_r …)이어야 합니다.
- `weapon`: `bow`, `staff` 또는 생략(모델에 무기가 붙어 있을 때). `hand`: 무기를 쥘 뼈 이름.
- `scale`: 크기가 맞지 않을 때만.

## 기사와 같은 픽셀 느낌으로 맞추기 (stylematch.py)

모든 캐릭터·몬스터 시트는 기사(rpg/kn)의 픽셀 강도에 맞춰요. `c2pack.py`가 자동으로 `stylematch.restyle()`을 불러요.
- 그대로 두는 것: 모델 고유의 색과 밝기
- 기사에 맞추는 것: 대비(밝고 어두운 차이)와 세부 디테일(픽셀 하나하나의 또렷함)
- 기준값은 `knight_style.json`(기사 시트에서 자동 측정). 기사 시트를 바꾸면 이 파일을 지우면 다시 측정해요.
- 이미 만든 시트에 직접 적용: `python3 stylematch.py ../../rpg/chars/<id>`

## 모델만 받았을 때 (리깅 안 된 .glb/.fbx)
Meshy·Tripo에서 받은 리깅 없는 모델(T자 자세 사람, 네 발로 선 짐승, 둥근 몸)은 `tools/autorig`로 뼈와 동작을 넣은 뒤 같은 순서로 시트를 만듭니다.
처음 한 번만 `pip install bpy` (블렌더 5.x 파이썬 모듈)가 필요합니다. 자세한 설명은 `tools/autorig/README.md`.
```
# 1. 뼈 + 동작 6개(idle walk atk skill hit death) 넣기. --name 으로 등록되어 hero2.html을 고치지 않아도 렌더됩니다.
python3 tools/autorig/autorig.py 받은모델.fbx tools/autorig/models/<id>.glb --name <id> --kind auto --height 1.7
#    기사: --props sword,shield (오른손 검, 왼팔 방패 자리)   궁수: --style bow   마법사: --style staff   근접(기본): --style melee
#    치마·로브·머리카락·소매 흔들림(--sway auto 기본, none 끄기, skirt,hair,sleeve 골라서)은 모든 동작에 자동으로 들어감
# 2. 미리보기(4방향, 확대) — 무기·옷·머리카락이 제대로 따라오는지 확인
node tools/autorig/render.js "?ch=<id>&look=1&rows=idle,walk,atk&rk=0.6" look.png
# 3. 8방향 × 6동작 렌더 → 맨손 몸 시트 rpg/chars/<id>/0~5.webp, port.webp(기사와 같은 픽셀 느낌으로 보정) + 걷기 보폭
#    + 들 수 있는 무기마다 레이어 시트 w_<무기>_0~5.webp + rpg/chars/weapons.json
python3 tools/autorig/wsheets.py <id>
# 4. rpg/chars/chars.json 에 등록(걷기 보폭, 프레임 시간, 타격 프레임 자동)
python3 tools/autorig/register.py <id> --cls knight --sex f --name 기사
python3 tools/autorig/wsheets.py --manifest   # 새 id면 weapons.json 다시 쓰기
```

### 무기 레이어 (몸은 맨손, 무기는 따로)
- 몸 시트는 맨손입니다. 장착한 무기마다 같은 칸·프레임의 레이어 시트(`w_<무기id>_<0~5>.webp`, 투명 배경 무손실)를 몸 위에 그립니다.
  무기 뒤로 가려지는 부분은 이미 잘려 있고, 무기 그림자도 레이어에 들어 있습니다. 순서: 몸 → 방패(off) → 검·활·지팡이(main).
- 목록·기본 장비·캐릭터별로 있는 레이어는 `rpg/chars/weapons.json`.
- 새 무기 추가는 명령 하나(모델 정규화 → 등록 → 그 직업 캐릭터 모두 레이어 렌더 → weapons.json):
  `python3 tools/autorig/add_weapon.py 무기.glb --id <id> --name <이름> --cls knight --kind sword|club|shield|bow|staff [--default]`
- 몬스터 소품(플레이어 장비 아님, 레이어 없음): `--prop --hand right|left` → `tools/autorig/props/`, `tools/autorig/props.json`.
- 새 id라면 `server/shared/rules.js`의 `R.chars`에도 `<id>: '직업'`을 넣어야 온라인 접속이 됩니다(`cd server && npm test`로 확인).
- 크기는 기사(`rpg/kn`)와 화면에서 같은 키가 되도록 `--height 1.7` 안팎(여성 1.68, 남성 1.72)을 씁니다.
- 기존 id(예: `archer_m`)로 등록하면 그 캐릭터를 대신합니다.
- 모델이 뒤를 보고 있으면 자동으로 돌리지만, 틀렸으면 `--flip`. 짐승은 `--kind quad`, 슬라임·정령류는 `--kind blob`.
