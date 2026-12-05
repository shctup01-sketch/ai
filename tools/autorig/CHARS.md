# 캐릭터 목록

| id | 이름 | 성별 | 공격 | 시트 |
| --- | --- | --- | --- | --- |
| knight_m | 기사 | 남 | 근거리(검) | `rpg/kn/` |
| knight_f | 기사 | 여 | 근거리(검) | `chars/knight_f/` |
| archer_m | 궁수 | 남 | 원거리(활, 8m) | `chars/archer_m/` |
| archer_f | 궁수 | 여 | 원거리(활, 8m) | `chars/archer_f/` |
| mage_m | 마법사 | 남 | 원거리(화염구, 7m) | `chars/mage_m/` |
| mage_f | 마법사 | 여 | 원거리(화염구, 7m) | `chars/mage_f/` |

knight_f·궁수·마법사는 Meshy로 만든 모델을 `tools/autorig`로 리깅해 만든 시트입니다(치마·로브·머리카락·소매 흔들림 포함).

## 시트 형식 (모든 캐릭터 공통)
- `0.webp` 대기, `1.webp` 걷기, `2.webp` 공격, `3.webp` 스킬, `4.webp` 피격, `5.webp` 사망
- 한 칸 192 × 192px, 가로 = 프레임, 세로 8줄 = 방향(0 아래쪽부터 45°씩)
- `port.webp` 초상화 256 × 256px(투명 배경)
- 몸 시트(`0~5.webp`)는 **맨손**입니다. 무기는 따로 레이어 시트 `w_<무기id>_<0~5>.webp`(몸 시트와 같은 크기·칸, 투명 배경)로 있고,
  장착한 무기의 레이어를 몸 위에 같은 칸으로 그립니다. 순서: 몸 → 방패(off) → 검·활·지팡이(main). 무기를 빼면 몸만 그리면 맨손입니다.
- `weapons.json`: 무기 목록(이름, 종류, 슬롯, 직업, 기본 장비), 파일 이름 규칙(`{dir}w_{item}_{sheet}.webp`), 캐릭터별로 있는 레이어와 기본 장비.
  기사 기본: 한손검(`sword_basic`) + 나무 원형 방패(`shield_wood_round`), 궁수: 활(`bow`), 마법사: 지팡이(`staff`).
- `chars.json`의 `ka`는 동작별 프레임 수·속도·타격 프레임, `walk`는 방향별 걷기 보폭(발 미끄러짐 방지)

새 모델을 시트로 만드는 도구와 방법은 `tools/charsprite/README.md`에 있습니다.
