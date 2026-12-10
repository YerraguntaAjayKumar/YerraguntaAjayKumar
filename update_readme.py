
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

USER = "YerraguntaAjayKumar"
BASE = "https://api.github.com"


# ==========================================
# GitHub API Request
# ==========================================

def request_api(url, starred=False):

    headers = {
        "Accept": (
            "application/vnd.github.star+json"
            if starred
            else "application/vnd.github+json"
        ),
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-profile-updater"
    }

    token = (
        os.getenv("GH_TOKEN")
        or os.getenv("GITHUB_TOKEN")
    )

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)

    try:
        with urlopen(request, timeout=30) as response:

            data = json.load(response)
            link = response.headers.get("Link", "")

            return data, link

    except HTTPError as error:

        print(f"GitHub API error: {error.code}")
        print(f"Request URL: {url}")
        raise


# ==========================================
# Fetch All Paginated Results
# ==========================================

def fetch(path, starred=False):

    url = BASE + path
    items = []

    while url:

        data, link = request_api(url, starred)

        items.extend(data)

        match = re.search(
            r'<([^>]+)>; rel="next"',
            link
        )

        url = match.group(1) if match else None

    return items


# ==========================================
# Fetch Single GitHub Object
# ==========================================

def get_object(path):

    data, _ = request_api(BASE + path)

    return data


# ==========================================
# Clean Markdown Table Content
# ==========================================

def clean(value):

    return (
        str(value or "—")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "&#124;")
        .replace("\n", " ")
        .replace("\r", " ")
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("`", "&#96;")
    )


# ==========================================
# ONLY MY STARRED REPOSITORIES
# ==========================================

def starred_repositories():

    stars = fetch(
        f"/users/{USER}/starred"
        "?sort=created&direction=desc&per_page=100",
        starred=True
    )

    repos = []

    for item in stars:

        repo = item.get("repo", item)

        owner = repo["owner"]["login"]

        # Include only repositories owned by me
        # and personally starred by me.

        if (
            owner.lower() == USER.lower()
            and not repo.get("private", False)
        ):
            repos.append(repo)

    print(f"All starred repositories: {len(stars)}")
    print(f"My starred repositories: {len(repos)}")

    if not repos:

        return (
            "No personal starred projects yet.\n\n"
            "Star one of your own public repositories "
            "to display it here automatically."
        )

    lines = [
        f"**Selected Projects: {len(repos)}**",
        "",
        "| Repository | Description | Language | ⭐ Stars |",
        "|---|---|---|---:|"
    ]

    # Display ALL personally starred repositories.
    # No maximum repository limit.

    for repo in repos:

        name = clean(repo["name"])

        url = repo["html_url"]

        description = clean(
            repo.get("description")
        )

        language = clean(
            repo.get("language")
        )

        star_count = repo["stargazers_count"]

        lines.append(
            f"| [{name}]({url}) | "
            f"{description} | "
            f"{language} | "
            f"{star_count:,} |"
        )

    return "\n".join(lines)


# ==========================================
# GitHub Statistics
# ==========================================

def github_analytics():

    user = get_object(
        f"/users/{USER}"
    )

    all_repos = fetch(
        f"/users/{USER}/repos"
        "?type=owner&per_page=100"
    )

    # Public, owned, non-fork repositories

    repos = [
        repo
        for repo in all_repos
        if not repo["fork"]
        and not repo.get("private", False)
        and repo["owner"]["login"].lower()
        == USER.lower()
    ]

    total_stars = sum(
        repo["stargazers_count"]
        for repo in repos
    )

    total_forks = sum(
        repo["forks_count"]
        for repo in repos
    )

    lines = [
        "### 📌 Profile Statistics",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| 📂 Public Repositories | {user['public_repos']} |",
        f"| 💻 Original Repositories | {len(repos)} |",
        f"| ⭐ Stars Earned | {total_stars} |",
        f"| 🍴 Forks Received | {total_forks} |",
        f"| 👥 Followers | {user['followers']} |",
        f"| 👤 Following | {user['following']} |",
        "",
        "_Stars and forks are counted from owned, "
        "public, non-fork repositories._",
        "",
        "### 💻 Most-Used Repository Languages",
        "",
        "| Language | Distribution | Percentage |",
        "|---|---|---:|"
    ]

    # ======================================
    # Calculate Language Distribution
    # ======================================

    languages = {}

    for repo in repos:

        full_name = repo["full_name"]

        print(f"Analyzing languages: {full_name}")

        data = get_object(
            f"/repos/{full_name}/languages"
        )

        for language, size in data.items():

            languages[language] = (
                languages.get(language, 0)
                + size
            )

    total_bytes = sum(languages.values())

    sorted_languages = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True
    )

    for language, size in sorted_languages:

        percentage = (
            size / total_bytes * 100
            if total_bytes
            else 0
        )

        filled = round(percentage / 5)

        bar = (
            "█" * filled
            + "░" * (20 - filled)
        )

        lines.append(
            f"| {clean(language)} | "
            f"`{bar}` | "
            f"{percentage:.2f}% |"
        )

    if not total_bytes:

        lines.append(
            "| No language data | — | — |"
        )

    lines.extend([
        "",
        "_Language percentages are calculated from "
        "code bytes in my public, non-fork repositories. "
        "They do not represent proficiency levels._"
    ])

    print(f"Analyzed repositories: {len(repos)}")
    print(f"Detected languages: {len(languages)}")

    return "\n".join(lines)


# ==========================================
# Update README Sections
# ==========================================

def replace_section(text, key, content):

    pattern = (
        rf"(<!-- {key}:START -->)"
        rf".*?"
        rf"(<!-- {key}:END -->)"
    )

    updated, count = re.subn(
        pattern,
        lambda match: (
            match.group(1)
            + "\n"
            + content
            + "\n"
            + match.group(2)
        ),
        text,
        flags=re.DOTALL
    )

    if count != 1:

        raise ValueError(
            f"Expected one {key} section, "
            f"found {count}"
        )

    return updated


# ==========================================
# Main Function
# ==========================================

def main():

    path = Path("README.md")

    original = path.read_text(
        encoding="utf-8"
    )

    print("Fetching my starred repositories...")

    stars = starred_repositories()

    print("Fetching GitHub analytics...")

    analytics = github_analytics()

    updated = replace_section(
        original,
        "STARS",
        stars
    )

    updated = replace_section(
        updated,
        "ANALYTICS",
        analytics
    )

    if updated != original:

        path.write_text(
            updated,
            encoding="utf-8"
        )

        print("README.md updated successfully!")

    else:

        print("No changes detected.")


if __name__ == "__main__":

    main()
