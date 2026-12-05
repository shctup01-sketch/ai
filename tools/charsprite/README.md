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
