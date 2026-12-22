"""Regenera assets/contribuicoes.svg com as contribuições dos últimos 12 meses.

Usa só a biblioteca padrão. Requer GITHUB_TOKEN e PERFIL (login do GitHub).
"""
import json
import math
import os
import re
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
MESES_LONGOS = ("janeiro fevereiro março abril maio junho julho agosto "
                "setembro outubro novembro dezembro").split()
FONTE = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
BAHIA = timezone(timedelta(hours=-3))

CONSULTA = """query($login:String!,$de:DateTime!,$ate:DateTime!){
  user(login:$login){contributionsCollection(from:$de,to:$ate){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def buscar(login, token, inicio, fim):
    corpo = json.dumps({"query": CONSULTA, "variables": {
        "login": login, "de": f"{inicio}T00:00:00Z", "ate": f"{fim}T23:59:59Z"}}).encode()
    pedido = urllib.request.Request(
        "https://api.github.com/graphql", data=corpo,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "grafico-de-contribuicoes"})
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        dados = json.load(resposta)
    if dados.get("errors") or not (dados.get("data") or {}).get("user"):
        raise SystemExit(f"Falha na consulta: {dados.get('errors')}")
    semanas = dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for s in semanas for d in s["contributionDays"]}


def ultimos_meses(hoje):
    base = hoje.year * 12 + hoje.month - 1
    return [divmod(base - i, 12) for i in range(11, -1, -1)]


def escala(maximo):
    """Topo do eixo: 1, 2, 4, 6, 8 ou 10 vezes uma potência de dez, sempre par."""
    maximo = max(maximo, 2)
    potencia = 10 ** math.floor(math.log10(maximo))
    for fator in (1, 2, 4, 6, 8, 10):
        if fator * potencia >= maximo and fator * potencia % 2 == 0:
            return fator * potencia
    return 10 * potencia


def texto(x, y, conteudo, tamanho, cor, peso=400, extra=""):
    return (f'<text x="{x}" y="{y}" font-size="{tamanho}" font-weight="{peso}" '
            f'fill="{cor}" {extra}>{conteudo}</text>')


def desenhar(valores, meses, hoje):
    topo = escala(max(valores))
    altura = lambda v: 236 - v / topo * 150
    partes = []
    for v in (0, topo // 2, topo):
        partes.append(f'<path d="M340 {altura(v)}H1000" stroke="#35505B"/>')
        partes.append(texto(328, altura(v) + 5, v, 15, "#9DB4BD", 400, 'text-anchor="end"'))
    pico = max(range(12), key=lambda i: valores[i])
    for i, v in enumerate(valores):
        x, y = 367 + i * 55, altura(v)
        if v:
            r = min(4, 236 - y)
            partes.append(f'<path d="M{x - 12} 236V{y + r:.1f}q0 -{r:.1f} {r:.1f} -{r:.1f}h{24 - 2 * r:.1f}'
                          f'q{r:.1f} 0 {r:.1f} {r:.1f}V236z" fill="#2DD4BF"/>')
        partes.append(texto(x, 262, MESES[meses[i][1]], 15, "#9DB4BD", 400, 'text-anchor="middle"'))
        if i == pico and v:
            partes.append(texto(x, f"{y - 9:.1f}", v, 17, "#F4FBFC", 700, 'text-anchor="middle"'))
    data = f"{hoje.day} de {MESES_LONGOS[hoje.month - 1]} de {hoje.year}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 300" font-family="{FONTE}">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#06141B"/>'
            '<stop offset="1" stop-color="#0D2B38"/></linearGradient></defs>'
            '<rect width="1040" height="300" rx="16" fill="url(#g)"/>'
            + texto(46, 128, sum(valores), 68, "#F4FBFC", 700)
            + texto(48, 162, "contribuições em 12 meses", 19, "#C5D2D8")
            + texto(48, 190, f"até {data}", 16, "#9DB4BD")
            + texto(340, 44, "Contribuições por mês", 17, "#D5E5EA", 600)
            + "".join(partes) + "</svg>\n")


def desenhar_celular(valores, meses, hoje):
    """Versão para telas estreitas: total em cima, colunas embaixo."""
    topo = escala(max(valores))
    altura = lambda v: 236 - v / topo * 110
    partes = []
    for v in (0, topo // 2, topo):
        partes.append(f'<path d="M46 {altura(v)}H306" stroke="#35505B"/>')
        partes.append(texto(40, altura(v) + 4, v, 12, "#9DB4BD", 400, 'text-anchor="end"'))
    pico = max(range(12), key=lambda i: valores[i])
    for i, v in enumerate(valores):
        x, y = 58 + i * 21.5, altura(v)
        if v:
            r = min(3, 236 - y)
            partes.append(f'<path d="M{x - 6} 236V{y + r:.1f}q0 -{r:.1f} {r:.1f} -{r:.1f}h{12 - 2 * r:.1f}'
                          f'q{r:.1f} 0 {r:.1f} {r:.1f}V236z" fill="#2DD4BF"/>')
        if i % 2:  # um rótulo a cada dois meses, incluindo o atual
            partes.append(texto(x, 255, MESES[meses[i][1]], 12, "#9DB4BD", 400, 'text-anchor="middle"'))
        if i == pico and v:
            partes.append(texto(x, f"{y - 7:.1f}", v, 13, "#F4FBFC", 700, 'text-anchor="middle"'))
    data = f"{hoje.day} de {MESES_LONGOS[hoje.month - 1]} de {hoje.year}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 272" font-family="{FONTE}">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#06141B"/>'
            '<stop offset="1" stop-color="#0D2B38"/></linearGradient></defs>'
            '<rect width="320" height="272" rx="12" fill="url(#g)"/>'
            + texto(20, 56, sum(valores), 42, "#F4FBFC", 700)
            + texto(20, 78, "contribuições em 12 meses, por mês", 14, "#C5D2D8")
            + texto(20, 97, f"até {data}", 12.5, "#9DB4BD")
            + "".join(partes) + "</svg>\n")


def main():
    hoje = datetime.now(BAHIA).date()
    meses = ultimos_meses(hoje)
    # A API aceita no máximo um ano por consulta; o intervalo abaixo sempre cabe.
    dias = buscar(os.environ["PERFIL"], os.environ["GITHUB_TOKEN"],
                  date(meses[0][0], meses[0][1] + 1, 1), hoje)
    valores = [sum(n for d, n in dias.items() if d.startswith(f"{a}-{m + 1:02d}")) for a, m in meses]
    (RAIZ / "assets/contribuicoes.svg").write_text(desenhar(valores, meses, hoje), encoding="utf-8")
    (RAIZ / "assets/contribuicoes-celular.svg").write_text(
        desenhar_celular(valores, meses, hoje), encoding="utf-8")

    por_mes = "; ".join(f"{MESES[m]} {v}" for (_, m), v in zip(meses, valores))
    alt = f"{sum(valores)} contribuições em 12 meses. Por mês: {por_mes}."
    leia = RAIZ / "README.md"
    novo, trocas = re.subn(r'(<img src="assets/contribuicoes\.svg"[^>]*alt=")[^"]*',
                           lambda c: c[1] + alt, leia.read_text(encoding="utf-8"))
    if trocas != 1:
        raise SystemExit("Imagem do gráfico não encontrada no README.")
    leia.write_text(novo, encoding="utf-8")
    print(alt)


if __name__ == "__main__":
    main()
