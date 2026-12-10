
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

USER = "YerraguntaAjayKumar"
BASE = "https://api.github.com"


# GitHub API request
def request_api(url, starred=False):
    headers = {
        "Accept": (
            "application/vnd.github.star+json"
            if starred
            else "application/vnd.github+json"
        ),
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-readme-updater"
    }

    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)

    with urlopen(request, timeout=30) as response:
        data = json.load(response)
        link = response.headers.get("Link", "")

    return data, link


# Fetch paginated GitHub data
def fetch(path, starred=False):
    url = BASE + path
    items = []

    while url:
        data, link = request_api(url, starred)
        items.extend(data)

        match = re.search(
            r'<([^>]+)>; rel="next"', link
        )

        url = match.group(1) if match else None

    return items


# Fetch a single GitHub API object
def get_object(path):
    data, _ = request_api(BASE + path)
    return data


# Escape Markdown table characters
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


# Generate starred repositories table
def starred_repositories():
    stars = fetch(
        f"/users/{USER}/starred"
        "?sort=created&direction=desc&per_page=100",
        starred=True
    )

    repos = [
        item.get("repo", item)
        for item in stars
    ]

    lines = [
        f"**Total starred repositories: {len(repos)}**",
        "",
        "| Repository | Description | Language | ⭐ Stars |",
        "|---|---|---|---:|"
    ]

    for repo in repos[:15]:
        name = clean(repo["full_name"])
        url = repo["html_url"]
        description = clean(repo.get("description"))
        language = clean(repo.get("language"))
        count = repo["stargazers_count"]

        lines.append(
            f"| [{name}]({url}) | "
            f"{description} | {language} | {count:,} |"
        )

    if not repos:
        lines = ["No starred repositories yet."]

    lines.extend([
        "",
        f"[View all starred repositories]"
        f"(https://github.com/{USER}?tab=stars)"
    ])

    print(f"Fetched {len(repos)} starred repositories.")

    return "\n".join(lines)


# Generate GitHub statistics and language distribution
def github_analytics():
    user = get_object(f"/users/{USER}")

    all_repos = fetch(
        f"/users/{USER}/repos"
        "?type=owner&per_page=100"
    )

    repos = [
        repo for repo in all_repos
        if not repo["fork"]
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
        f"| Public Repositories | {user['public_repos']} |",
        f"| Followers | {user['followers']} |",
        f"| Following | {user['following']} |",
        f"| Stars Earned (Non-forks) | {total_stars} |",
        f"| Forks Received (Non-forks) | {total_forks} |",
        "",
        "### 💻 Most-Used Repository Languages",
        "",
        "| Language | Distribution | Percentage |",
        "|---|---|---:|"
    ]

    languages = {}

    for repo in repos:
        data = get_object(
            f"/repos/{repo['full_name']}/languages"
        )

        for language, size in data.items():
            languages[language] = (
                languages.get(language, 0) + size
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
            f"`{bar}` | {percentage:.2f}% |"
        )

    if not total_bytes:
        lines.append("| No language data | — | — |")

    lines.extend([
        "",
        "_Language percentages are calculated from code bytes "
        "in owned public, non-fork repositories._"
    ])

    print(f"Analyzed {len(repos)} repositories.")
    print(f"Detected {len(languages)} languages.")

    return "\n".join(lines)


# Replace content between README markers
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
            f"Expected one {key} section, found {count}"
        )

    return updated


# Main function
def main():
    path = Path("README.md")

    text = path.read_text(encoding="utf-8")

    stars = starred_repositories()
    analytics = github_analytics()

    text = replace_section(
        text,
        "STARS",
        stars
    )

    text = replace_section(
        text,
        "ANALYTICS",
        analytics
    )

    path.write_text(
        text,
        encoding="utf-8"
    )

    print("README.md updated successfully!")


if __name__ == "__main__":
    main()
