# 배경 음악 (rpg/snd/bgm)

게임 주인이 직접 만들어(Suno) 게임에 넣어 달라고 한 9곡입니다. 크기 맞춤(-18 LUFS)과 앞뒤 무음 자르기만 했습니다.

| 파일 | 쓰는 곳 |
|---|---|
| title | 로딩 화면부터 캐릭터 선택 화면까지 |
| town_harben · town_grad · town_nebel · town_seria · town_veska · town_tarn | 각 마을 (성·시장은 가까운 마을 곡) |
| field | 필드와 던전 |
| battle | 전투 중 |

## 체인 바인드 효과음 (rpg/snd/ch1–ch4)

실제 쇠사슬 녹음을 겹쳐 만들었습니다(`tools/fx/chain.py`). 재료는 모두 freesound.org의 CC0(퍼블릭 도메인) 소리이고 각 페이지에서 라이선스를 확인했습니다.

| 번호 | 제목 | 올린 사람 |
|---|---|---|
| 386174 | Chain pulley 750kg - Chain pull | ldezem |
| 386218 | Steel - Combination drop short | ldezem |
| 849963 | Metal Chain Crash | wordwiz1 |
| 797655 | Metal Chain Moving | SecureSubset |
| 611671 | DRAGGING CHAIN | genel |
| 453301 | chains thick drop fall | kyles |
| 167913 | Steel chain soft drop | ani_music |

ch1 던지기 · ch2 박히기 · ch3 끌기 · ch4 감아 조이기.

## 루엔 소리 (rpg/snd/cn1–cn3, cd1–cd3)

실제 동전 녹음을 낮고 묵직하게 다듬어 겹쳤습니다(`tools/fx/coin.py`). 재료는 Kenney의 RPG Audio(kenney.nl, CC0)의 handleCoins, handleCoins2, dropLeather, handleSmallLeather입니다. cn은 집어서 주머니에 넣기, cd는 바닥에 떨어지기.
