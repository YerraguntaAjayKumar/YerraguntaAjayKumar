import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

USER = 'YerraguntaAjayKumar'
BASE = 'https://api.github.com'

def fetch(path, starred=False):
    url = BASE + path
    items = []
    while url:
        headers = {'Accept': 'application/vnd.github.star+json' if starred else 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'profile-readme-updater'}
        if os.getenv('GH_TOKEN'):
            headers['Authorization'] = 'Bearer ' + os.environ['GH_TOKEN']
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            items.extend(json.load(response))
            match = re.search(r'<([^>]+)>; rel="next"', response.headers.get('Link', ''))
            url = match.group(1) if match else None
    return items

def clean(value):
    return str(value or '—').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('|', '&#124;').replace('\n', ' ').replace('\r', ' ').replace('[', '&#91;').replace(']', '&#93;').replace('`', '&#96;')

def table(repos, starred=False):
    lines = ['| Repository | Description | Language | Stars |', '| --- | --- | --- | ---: |']
    for r in repos:
        lines.append(f"| [{clean(r['full_name'] if starred else r['name'])}]({r['html_url']}) | {clean(r.get('description'))} | {clean(r.get('language'))} | {r['stargazers_count']} |")
    if not repos:
        return 'No repositories to display yet.'
    return '\n'.join(lines)

def replace_section(text, key, content):
    pattern = rf'(<!-- {key}:START -->).*?(<!-- {key}:END -->)'
    text, count = re.subn(pattern, lambda m: m[1] + '\n' + content + '\n' + m[2], text, flags=re.S)
    if count != 1:
        raise ValueError(f'Expected one {key} section, found {count}')
    return text

def main():
    repos = fetch(f'/users/{USER}/repos?type=owner&sort=updated&per_page=100')
    repos = [r for r in repos if r['name'].lower() != USER.lower() and not r['fork']]
    stars = fetch(f'/users/{USER}/starred?sort=created&direction=desc&per_page=100', starred=True)
    stars = [item.get('repo', item) for item in stars]
    path = Path('README.md')
    text = path.read_text(encoding='utf-8')
    text = replace_section(text, 'REPOS', table(repos[:15]) + f'\n\n[View all repositories](https://github.com/{USER}?tab=repositories)')
    text = replace_section(text, 'STARS', table(stars[:15], True) + f'\n\n[View all starred repositories](https://github.com/{USER}?tab=stars)')
    path.write_text(text, encoding='utf-8')

if __name__ == '__main__':
    main()
