# 일곱 캐릭터의 얼굴 그림

원본 모델의 얼굴 그림은 조각이 나뉘어 있어 가까이서 눈이 흐리고 입술이 가운데에서 어긋나 보인다. 얼굴 앞면만 정면에서 본 그림 한 장으로 바꾼다. 살색은 모델 자신의 그림에서 가져와 고르게 다듬고, 눈·눈썹·코·입술은 `faces.py`가 직접 그린다. 외부 그림이나 유료 생성은 쓰지 않는다. 얼굴 모양(면)은 그대로다.

순서 (`FACES`: 작업 폴더, `SKIN`: skin.py 결과 폴더. 둘 다 공개 저장소 밖에 둔다):

    node ../ranger/dump.mjs $FACES <원본 일곱 개의 .glb>
    python3 look.py ; python3 faces.py

그다음 `FACES`와 `SKIN`을 준 채 `hero.mjs`를 돌리면 얼굴이 따로 한 장으로 들어간다. 여자 레인저는 `../ranger/`에서 따로 만든다.

남자 기사만 한 단계 더: `OUT=<폴더> python3 fringe.py`. 앞머리 끝에 번진 살색을 머리색으로, 머리카락 사이와 콧구멍·턱끝을 그린 얼굴로 바꾼다. 나온 `knight-m_face.json`은 `FACES`에, `knight-m_c.png`는 `SKIN`에 넣고 `hero.mjs`를 돌린다.
