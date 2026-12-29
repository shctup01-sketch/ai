# 걸음 소리의 출처

`rpg/snd/step/*.mp3`는 아래의 진짜 녹음(모두 CC0)을 다듬고 겹쳐 만들었습니다. 섞는 값은 `rpg/audio.js`의 STB, STN, STW에 있습니다.

| 녹음 | 쓴 소리 | 권리 | 쪽 |
|---|---|---|---|
| steps-in-the-grass-slow-s1253 | grass | CC0 | https://bigsoundbank.com/steps-in-the-grass-slow-s1253.html |
| feet-in-leaves-s0137 | leaves | CC0 | https://bigsoundbank.com/feet-in-leaves-s0137.html |
| shoes-in-the-water-s0690 | water | CC0 | https://bigsoundbank.com/shoes-in-the-water-s0690.html |
| steps-in-the-mud-s0495 | wet | CC0 | https://bigsoundbank.com/steps-in-the-mud-s0495.html |
| step-shoe-on-stone-staircase-s0606 | stone, ice | CC0 | https://bigsoundbank.com/step-shoe-on-stone-staircase-s0606.html |
| footsteps-on-gravels-3-s3202 | dirt | CC0 | https://bigsoundbank.com/footsteps-on-gravels-3-s3202.html |
| R12-62-Bridle_and_Leather_Foley | gear_leather | CC0 | https://archive.org/details/Red_Library_Foley_Props_1 |
| R18-14-Heavy_Clothing_Movement_in_Room | gear_cloth | CC0 | https://archive.org/details/Red_Library_Foley_Props_2 |
| R26-19-Foley_Chains | gear_metal | CC0 | https://archive.org/details/Red_Library_Foley_Props_4 |
| R19-19-Slow_Footsteps_Deep_Dirt | grass, dirt, leaves, stone, water, snow, ice, ash, lava | CC0 | https://archive.org/details/Red_Library_Footsteps_4 |
| miscanthus-sinensis-1-s1811 | reeds | CC0 | https://bigsoundbank.com/miscanthus-sinensis-1-s1811.html |
| miscanthus-sinensis-2-s1812 | reeds | CC0 | https://bigsoundbank.com/miscanthus-sinensis-2-s1812.html |
| miscanthus-sinensis-3-s1813 | reeds | CC0 | https://bigsoundbank.com/miscanthus-sinensis-3-s1813.html |
| miscanthus-sinensis-4-s1814 | reeds | CC0 | https://bigsoundbank.com/miscanthus-sinensis-4-s1814.html |
| miscanthus-sinensis-5-s1815 | reeds | CC0 | https://bigsoundbank.com/miscanthus-sinensis-5-s1815.html |
| R30-17-Slow_Hard_Footsteps_in_Small_Room | grass, dirt, leaves, stone, water, snow, ice, ash, lava | CC0 | https://archive.org/details/Red_Library_Footsteps_4 |
| creaking-of-feets-s0769 | wood | CC0 | https://bigsoundbank.com/creaking-of-feets-s0769.html |
| footsteps-on-gravels-2-s1117 | gravel | CC0 | https://bigsoundbank.com/footsteps-on-gravels-2-s1117.html |
| steps-in-the-frozen-grass-s0882 | drygrass | CC0 | https://bigsoundbank.com/steps-in-the-frozen-grass-s0882.html |
| walk-on-pontoon-s1845 | wood | CC0 | https://bigsoundbank.com/walk-on-pontoon-s1845.html |
| fantozzis-footsteps-grasssand-stone | sand, ash | CC0 | https://opengameart.org/content/fantozzis-footsteps-grasssand-stone |
| footstep-in-the-snow-2-s2890 | snow | CC0 | https://bigsoundbank.com/footstep-in-the-snow-2-s2890.html |
| cracking-ice-1-s2205 | ice | CC0 | https://bigsoundbank.com/cracking-ice-1-s2205.html |
| cracking-ice-2-s2206 | ice | CC0 | https://bigsoundbank.com/cracking-ice-2-s2206.html |
| cracking-ice-3-s2207 | ice | CC0 | https://bigsoundbank.com/cracking-ice-3-s2207.html |
| cracking-ice-4-s2208 | ice | CC0 | https://bigsoundbank.com/cracking-ice-4-s2208.html |
| defrost-6-s2224 | ice | CC0 | https://bigsoundbank.com/defrost-6-s2224.html |
| fall-of-stone-s1022 | lava | CC0 | https://bigsoundbank.com/fall-of-stone-s1022.html |
| R10-35-Footsteps_in_Deep_Snow | snow, ash | CC0 | https://archive.org/details/Red_Library_Footsteps_2 |
| R11-01-Footsteps_on_Gravel | lava | CC0 | https://archive.org/details/Red_Library_Footsteps_3 |

## 옛 땅의 바닥

옛 땅은 0.5 m 칸마다 바닥의 재질을 알고 있습니다. 발밑의 재질에 따라 소리를 고릅니다(`rpg/index.html`의 FOOTM). 그래서 한 지역 안에서도 길에서는 흙, 풀밭에서는 풀 소리가 납니다.

| 바닥의 재질 | 소리 |
|---|---|
| 풀 | 풀 |
| 흙, 밭, 자갈 섞인 땅(litter), 모르는 것 | 흙 |
| 모래, 소금 | 모래 |
| 바위, 자갈돌 길, 판돌, 검은 판돌, 동굴과 던전의 바닥 | 돌 |
| 늪 | 젖은 흙 |
| 눈 | 눈 |
| 얼음 | 얼음 |
| 용암 | 용암 |
| 물가 | 물 |

옛 하르벤 마을 둘레(361 x 339 m)만 그림이 따로라서 지역으로 정합니다: 마을은 돌, 해안 모래밭은 모래, 나머지는 풀.

지역마다 걸을 수 있는 땅에서 어떤 소리가 얼마나 나는지(2%보다 적은 것은 뺌):

| 지역 | 소리 |
|---|---|
| 버려진 광산 | 풀 76%, 돌 14%, 흙 9% |
| 거미 숲 | 풀 88%, 돌 7%, 흙 5% |
| 회색 숲 | 풀 88%, 흙 8%, 돌 5% |
| 산적 야영지 | 풀 84%, 흙 9%, 돌 7% |
| 하르벤 마을 | 마을 안은 돌 (옛 그림을 따름), 둘레는 풀 |
| 바람결 초원 | 풀 87%, 흙 10%, 돌 3% |
| 언덕 목초지 | 풀 87%, 흙 9%, 돌 4% |
| 하르벤 성 | 풀 53%, 돌 43%, 흙 4% |
| 해안 모래밭 | 풀 79%, 모래 11%, 흙 6%, 돌 4% |
| 풍차 들판 | 풀 87%, 흙 12% |
| 버섯 골짜기 | 풀 90%, 흙 6%, 돌 4% |
| 폐허 마을 | 풀 77%, 돌 19%, 흙 3% |
| 갈대 늪지 | 풀 75%, 젖은 흙 13%, 모래 5%, 돌 4%, 흙 2% |
| 강변 갈대숲 | 풀 83%, 흙 8%, 돌 7%, 모래 2% |
| 독수리 절벽 | 흙 64%, 돌 26%, 풀 8% |
| 잿빛 협곡 | 흙 77%, 돌 21% |
| 거인의 언덕 | 흙 66%, 풀 24%, 돌 8% |
| 약탈자 요새 | 흙 68%, 풀 22%, 돌 9% |
| 재의 평원 | 흙 64%, 풀 27%, 돌 8% |
| 그라드 야영지 | 흙 68%, 풀 25%, 돌 6% |
| 굶주린 들판 | 풀 87%, 흙 9%, 돌 3% |
| 오크 전초기지 | 흙 69%, 풀 25%, 돌 6% |
| 유령 마을 | 풀 81%, 돌 15% |
| 망자의 묘지 | 풀 69%, 흙 22%, 돌 9% |
| 버려진 수도원 | 풀 82%, 돌 11%, 흙 7% |
| 늑대 기수 평원 | 풀 86%, 돌 7%, 흙 7% |
| 오크 보급로 | 흙 61%, 풀 26%, 돌 12% |
| 세이렌 해안 | 풀 80%, 돌 8%, 모래 6%, 흙 6% |
| 버려진 등대 | 풀 76%, 모래 10%, 돌 8%, 흙 6% |
| 거북 섬 | 풀 75%, 모래 14%, 흙 7%, 돌 4% |
| 은빛 갈대밭 | 풀 90%, 흙 4%, 젖은 흙 2%, 모래 2% |
| 리자드맨 습지 | 풀 64%, 젖은 흙 21%, 흙 10%, 돌 5% |
| 네벨 마을 | 풀 80%, 흙 11%, 돌 9% |
| 안개 호수 | 풀 84%, 흙 9%, 모래 6% |
| 수몰된 숲 | 젖은 흙 50%, 풀 43%, 흙 4% |
| 늪지 유적 | 풀 64%, 젖은 흙 24%, 돌 8%, 흙 4% |
| 안개 계곡 | 풀 63%, 돌 21%, 흙 16% |
| 운무 고원 | 풀 74%, 돌 15%, 흙 11% |
| 수정 들판 | 흙 49%, 풀 43%, 돌 8% |
| 얼어붙은 산맥 | 눈 80%, 돌 19% |
| 설인 계곡 | 눈 83%, 돌 13%, 얼음 4% |
| 서리 요새 폐허 | 눈 90%, 돌 6%, 얼음 4% |
| 북풍 고개 | 눈 81%, 돌 16%, 얼음 3% |
| 빙설 숲 | 눈 88%, 얼음 7%, 돌 5% |
| 거인 묘지 | 눈 90%, 얼음 7%, 돌 2% |
| 고대 왕의 계곡 | 모래 63%, 돌 27%, 흙 10% |
| 왕도 세리아 | 풀 35%, 흙 30%, 모래 26%, 돌 8% |
| 세리아 성 | 모래 63%, 돌 32%, 흙 4% |
| 전갈 협곡 | 모래 72%, 돌 19%, 흙 9% |
| 오아시스 외곽 | 풀 43%, 흙 27%, 모래 22%, 돌 8% |
| 붉은 사막 | 모래 87%, 돌 10%, 흙 3% |
| 모래 폭풍 평원 | 모래 91%, 돌 6%, 흙 3% |
| 소금 호수 | 모래 92%, 돌 5%, 흙 3% |
| 화산 분화구 | 돌 90%, 흙 10% |
| 불타는 협곡 | 돌 91%, 흙 9% |
| 용암 강 | 돌 90%, 흙 10% |
| 비룡 둥지 외곽 | 돌 89%, 흙 11% |
| 용암 동굴 | 돌 90%, 흙 10% |
| 잿더미 마을 | 흙 79%, 돌 21% |
| 피의 숲 | 풀 85%, 돌 8%, 흙 6% |
| 오르덴 성 | 풀 67%, 돌 27%, 흙 5% |
| 검은 가시밭 | 풀 81%, 흙 15%, 돌 4% |
| 저주받은 늪 | 풀 69%, 젖은 흙 22%, 모래 4%, 흙 3% |
| 베스카 마을 | 풀 84%, 흙 10%, 돌 4%, 모래 2% |
| 마녀의 숲 | 풀 88%, 흙 9%, 돌 2% |
| 타른 전초기지 | 흙 87%, 돌 12% |
| 성채 외성벽 | 흙 86%, 돌 13% |
| 용의 무덤 | 흙 88%, 돌 11% |
| 드라엔 성채 폐허 | 흙 88%, 돌 12% |
| 망각의 섬 | 흙 76%, 모래 13%, 돌 11% |
| 고블린 동굴 (모든 층) | 돌 97%, 모래 2% |
| 코볼트 심층 굴 (모든 층) | 돌 98% |
| 망자의 지하 묘실 (모든 층) | 돌 100% |
| 물안개 탑 (모든 층) | 돌 100% |
| 빙하 동굴 (모든 층) | 돌 98%, 얼음 2% |
| 용의 심장 동굴 (모든 층) | 돌 96%, 모래 4% |
| 성채 지하 감옥 (모든 층) | 돌 100% |
| 흑룡의 둥지 (모든 층) | 돌 99% |
| 드라엔 시장 | 흙 100% |
