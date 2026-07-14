# @danahara0216 연세바로치과 게시물 검색

인스타그램 계정 [@danahara0216](https://www.instagram.com/danahara0216/) (권단아, 게시물 약 3,892개)에서
아래 조건에 해당하는 게시물을 전부 찾아주는 스크립트입니다.

- 캡션에 **연세바로치과, 백의선, 치아교정, 투명교정, 인비절라인** 키워드 포함
- 사진에 연세바로치과 계정 태그 (예: [@ysbaro_apgujeong](https://www.instagram.com/ysbaro_apgujeong/) — 백의선 대표원장의 압구정 연세바로치과)
- 캡션에서 연세바로치과 계정 멘션

## 실행 방법

```bash
pip install instaloader
cd instagram_search
python find_dental_posts.py --login 본인_인스타그램_아이디
```

- 비밀번호는 실행 중 안전하게 프롬프트로 입력받으며, 세션은 로컬에만 저장됩니다.
- `--login` 없이도 실행되지만 인스타그램이 비로그인 조회를 자주 차단하므로 로그인 사용을 권장합니다.
- 게시물 수가 많아 전체 검사에 수십 분가량 걸릴 수 있습니다. 인스타그램 요청 제한(rate limit)에
  걸리면 잠시 후 다시 실행하면 됩니다(instaloader가 자동으로 대기하기도 합니다).
- 일부만 빠르게 확인하려면: `python find_dental_posts.py --login 아이디 --max-posts 500`
  (최신 게시물부터 검사합니다.)

## 결과

- 발견된 게시물은 실행 중 즉시 화면에 출력됩니다 (날짜, 링크, 매칭된 키워드/태그, 캡션 미리보기).
- 전체 결과는 `danahara0216_dental_posts.csv` 파일로 저장되며 엑셀에서 바로 열 수 있습니다.
