#!/usr/bin/env python3
"""@danahara0216 계정에서 연세바로치과 관련 게시물을 찾는 스크립트.

다음 조건 중 하나라도 만족하는 게시물을 찾아 출력하고 CSV로 저장합니다.
  1. 캡션에 키워드 포함: 연세바로치과, 백의선, 치아교정, 투명교정, 인비절라인
  2. 사진에 연세바로치과 계정(ysbaro 포함 핸들, 예: @ysbaro_apgujeong) 태그
  3. 캡션에서 연세바로치과 계정 멘션(@ysbaro...)

사용법:
    pip install instaloader
    python find_dental_posts.py                      # 비로그인 (차단될 수 있음)
    python find_dental_posts.py --login 내인스타아이디  # 로그인 권장

비공개 계정이 아니어도 인스타그램이 비로그인 조회를 자주 차단하므로
--login 옵션 사용을 권장합니다. 비밀번호는 프롬프트로 입력받습니다.
"""

import argparse
import csv
import sys

import instaloader

TARGET = "danahara0216"
KEYWORDS = ["연세바로치과", "연세바로", "백의선", "치아교정", "투명교정", "인비절라인"]
CLINIC_HANDLE_SUBSTRING = "ysbaro"  # 연세바로치과 계열 계정 (예: ysbaro_apgujeong)
OUTPUT_CSV = "danahara0216_dental_posts.csv"


def tagged_usernames(post):
    """instaloader 버전에 따라 tagged_users가 str 또는 Profile 목록이므로 둘 다 처리."""
    try:
        users = post.tagged_users
    except Exception:
        return []
    names = []
    for u in users:
        names.append(u if isinstance(u, str) else getattr(u, "username", str(u)))
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", help="검색에 사용할 본인 인스타그램 아이디 (권장)")
    parser.add_argument("--max-posts", type=int, default=0,
                        help="검사할 최대 게시물 수 (0 = 전체, 기본값)")
    args = parser.parse_args()

    loader = instaloader.Instaloader(
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        save_metadata=False,
        post_metadata_txt_pattern="",
        quiet=True,
    )

    if args.login:
        try:
            loader.load_session_from_file(args.login)
            print(f"저장된 세션으로 로그인: {args.login}")
        except FileNotFoundError:
            loader.interactive_login(args.login)
            loader.save_session_to_file()

    profile = instaloader.Profile.from_username(loader.context, TARGET)
    total = profile.mediacount
    print(f"@{TARGET} 게시물 {total}개 검사 시작 (키워드: {', '.join(KEYWORDS)})")

    matches = []
    for i, post in enumerate(profile.get_posts(), 1):
        if args.max_posts and i > args.max_posts:
            break
        if i % 100 == 0:
            print(f"  진행: {i}/{total}, 현재까지 발견 {len(matches)}건")

        caption = post.caption or ""
        hit_keywords = [k for k in KEYWORDS if k in caption]
        hit_tags = [u for u in tagged_usernames(post)
                    if CLINIC_HANDLE_SUBSTRING in u.lower()]
        hit_mentions = [m for m in post.caption_mentions
                        if CLINIC_HANDLE_SUBSTRING in m.lower()]

        if hit_keywords or hit_tags or hit_mentions:
            url = f"https://www.instagram.com/p/{post.shortcode}/"
            row = {
                "date": post.date_local.strftime("%Y-%m-%d"),
                "url": url,
                "keywords": ", ".join(hit_keywords),
                "tagged": ", ".join(hit_tags),
                "mentions": ", ".join(hit_mentions),
                "caption_preview": caption[:200].replace("\n", " "),
            }
            matches.append(row)
            print(f"\n[발견] {row['date']} {url}")
            if hit_keywords:
                print(f"  키워드: {row['keywords']}")
            if hit_tags:
                print(f"  사진 태그: {row['tagged']}")
            if hit_mentions:
                print(f"  캡션 멘션: {row['mentions']}")
            print(f"  캡션: {row['caption_preview']}")

    print(f"\n검사 완료: 총 {len(matches)}건 발견")
    if matches:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(matches[0].keys()))
            writer.writeheader()
            writer.writerows(matches)
        print(f"결과 저장: {OUTPUT_CSV}")


if __name__ == "__main__":
    try:
        main()
    except instaloader.exceptions.LoginRequiredException:
        sys.exit("인스타그램이 비로그인 조회를 차단했습니다. --login 옵션으로 다시 실행하세요.")
    except instaloader.exceptions.ConnectionException as e:
        sys.exit(f"인스타그램 연결 오류(요청 제한 가능성): {e}\n잠시 후 다시 시도하세요.")
