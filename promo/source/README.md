# 홍보 영상 제작 소스

Blender(`bpy` 5.3) 스크립트로 만든 3D 애니메이션입니다. 이 폴더에서 실행합니다.

    pip install bpy numpy scipy pillow opencv-python-headless
    mkdir -p out/fr fonts      # fonts: Google Fonts의 GowunBatang-Bold, GowunDodum-Regular, DoHyeon-Regular (.ttf)
    python shots.py s1 --w 1280 --threads 0 --out out/fr      # s1 … s8 장면별 렌더
    python music.py $(python post.py --times)                 # 음악·효과음 → out/music.wav
    python post.py 0 99999 out/video.mp4                      # 편집·자막 (끝 프레임까지)
    ffmpeg -i out/video.mp4 -i out/music.wav -c:v copy -c:a aac -b:a 192k -shortest promo.mp4

인스타 릴스용 세로(1080×1920)는 카메라와 자막 배치가 따로 있고, 음악은 같은 파일을 씁니다.

    mkdir -p out/frv
    python shots.py s1 --port --w 1280 --out out/frv          # s1 … s8
    python post.py 0 99999 out/video-reels.mp4 --port

- `cafe.py`: 가게, 소품, 인물 모델  ·  `shots.py`: 장면별 연기와 카메라
- `post.py`: 자막 문구와 편집  ·  `music.py`: 직접 합성한 음악
- `textures.py`: 가게 사진에서 로고, 벽화, 메뉴판을 추출 (사진은 저장소에 없음, 결과물만 `tex/`에 있음)

## 두 손님 릴스 (`naeanui-coffee-duo-reels.mp4`)

    for s in d1 d2 d3 d4 d5; do python duo.py $s; done        # out/duo
    python duo_music.py $(python duo_post.py --times)         # out/music_duo.wav
    python duo_post.py 0 99999 out/duo.mp4                    # 편집·자막, 이후 음악 합치기는 위와 같음
