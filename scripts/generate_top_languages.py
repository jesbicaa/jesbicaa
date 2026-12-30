
import os
import json
import urllib.request
import urllib.parse
import html

TOKEN = os.environ["GH_STATS_TOKEN"]

API = "https://api.github.com"

COLORS = [
    "#3572A5", "#F1E05A", "#E34C26", "#563D7C",
    "#2B7489", "#178600", "#A97BFF", "#DA5B0B",
    "#4F5D95", "#00ADD8"
]


def github_get(url):
    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
    )

    with urllib.request.urlopen(request) as response:
        return json.loads(response.read())


def get_repositories():
    repositories = []
    page = 1

    while True:
        url = (
            f"{API}/user/repos?"
            f"visibility=all&affiliation=owner"
            f"&per_page=100&page={page}"
        )

        data = github_get(url)

        if not data:
            break

        repositories.extend(data)

        if len(data) < 100:
            break

        page += 1

    return repositories


def calculate_languages():
    totals = {}

    repositories = get_repositories()

    for repo in repositories:

        # Ignora forks e repositórios arquivados
        if repo["fork"] or repo["archived"]:
            continue

        print(f"Analisando: {repo['full_name']}")

        url = f"{API}/repos/{repo['full_name']}/languages"

        languages = github_get(url)

        for language, size in languages.items():
            totals[language] = totals.get(language, 0) + size
    return totals, sum(
        1 for repo in repositories
        if not repo["fork"] and not repo["archived"]
    )


def generate_svg(languages, repo_count):

    if not languages:
        raise RuntimeError("Nenhuma linguagem encontrada.")

    ranking = sorted(
        languages.items(),
        key=lambda item: item[1],
        reverse=True
    )[:10]

    total = sum(languages.values())

    width = 900
    height = 100 + len(ranking) * 48

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="12" fill="#161b22"/>',
        '<text x="30" y="42" fill="#f0f6fc" '
        'font-size="22" font-weight="bold">'
        'Linguagens mais utilizadas</text>'
    ]

    bar_width = 520

    for index, (language, size) in enumerate(ranking):

        percentage = size / total * 100
        y = 85 + index * 48

        length = bar_width * percentage / 100

        color = COLORS[index % len(COLORS)]

        safe_language = html.escape(language)

        svg.append(
            f'<text x="30" y="{y}" fill="#e6edf3" '
            f'font-size="15">{safe_language}</text>'
        )

        svg.append(
            f'<rect x="180" y="{y - 14}" '
            f'width="{bar_width}" height="12" '
            f'rx="6" fill="#30363d"/>'
        )

        svg.append(
            f'<rect x="180" y="{y - 14}" '
            f'width="{length:.2f}" height="12" '
            f'rx="6" fill="{color}"/>'
        )

        svg.append(
            f'<text x="730" y="{y}" fill="#c9d1d9" '
            f'font-size="14">{percentage:.2f}%</text>'
        )

    svg.append(
        f'<text x="30" y="{height - 15}" '
        f'fill="#8b949e" font-size="11">'
        f'Baseado em {repo_count} repositórios analisados'
        f'</text>'
    )

    svg.append('</svg>')

    with open("top-langs.svg", "w", encoding="utf-8") as file:
        file.write("\n".join(svg))


if __name__ == "__main__":
    print("Buscando linguagens dos repositórios...")

    data, repo_count = calculate_languages()

    generate_svg(data, repo_count)

    print("Gráfico gerado com sucesso!")
