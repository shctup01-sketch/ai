# 여자 레인저 얼굴과 옷 고치기

원본 모델(비공개 저장소의 archer-f.glb)은 얼굴이 삼각형 150개쯤이고 그림이 수천 조각으로 잘려 있어, 가까이서 얼굴과 옷이 깨져 보인다. 여기 도구가 고친 모델을 만든다. 새로 만든 외부 모델이나 유료 생성은 쓰지 않는다.

- 얼굴: 우리 여자 마법사 얼굴의 굴곡을 본으로 새 얼굴 면(삼각형 약 7,700개)을 앞머리 아래에 놓고, 직접 그린 얼굴 그림을 입힌다. 머리뼈에 붙어 움직인다.
- 옷: 조각마다 방향이 어긋난 요철 그림을 빼고, 같은 자리의 면 방향을 부드럽게 잇는다. `cloth.py`는 그림의 점마다 몸 위 자리를 찾아, 바랜 얼룩을 둘레 천 색으로 되돌리고 16mm 둘레의 면 방향을 이어 각진 면이 보이지 않게 한다.

순서 (`RANGER`: 작업 폴더, `SKIN`: skin.py 결과 폴더. 둘 다 공개 저장소 밖에 둔다):

    node dump.mjs $RANGER <characters>/archers/archer-f.glb <characters>/mages/mage-f.glb
    python3 mask.py ; python3 paint.py ; python3 fit.py ; python3 cloth.py $RANGER/archer-f_col.png $SKIN/archer-f_orm.png
    node mend.mjs <characters>/archers/archer-f.glb $RANGER/fit.json $RANGER/face_c.png $RANGER/cloth_c.png <고친 archer-f.glb> $RANGER/cloth_n.json

그다음 cloth_c.png를 `SKIN`의 archer-f_c.png로 두고 `hero.mjs`를 돌린다. 이 캐릭터는 그림 조각 때문에 면을 줄이면 옷이 깨져서 줄이지 않는다(`whole`).
