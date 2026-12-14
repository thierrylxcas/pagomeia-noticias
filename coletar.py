import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as XML

from curadoria import CATEGORIAS_DE_VIDEO, PAUTAS_NACIONAIS, classificar, normalizar, tema_da_materia
from traducao import Tradutor


FONTES = [
    ("Omelete", "omelete.com.br", "https://www.omelete.com.br/sitemap-news.xml", "sitemap"),
    ("CinePOP", "cinepop.com.br", "https://cinepop.com.br/feed/", "rss"),
    ("O Vício", "ovicio.com.br", "https://ovicio.com.br/feed/", "rss"),
    ("Cinema com Rapadura", "cinemacomrapadura.com.br", "https://cinemacomrapadura.com.br/feed/", "rss"),
    ("Legião dos Heróis", "legiaodosherois.com.br", "https://www.legiaodosherois.com.br/feed", "rss"),
    ("Café com Nerd", "cafecomnerd.com.br", "https://cafecomnerd.com.br/feed/", "rss"),
    ("GameVicio", "gamevicio.com", "https://www.gamevicio.com/feed/", "rss"),
    ("Observatório do Cinema", "observatoriodocinema.com.br", "https://observatoriodocinema.com.br/feed/", "rss"),
    ("Pipoca Moderna", "pipocamoderna.com.br", "https://pipocamoderna.com.br/feed/", "rss"),
    ("Série Maníacos", "seriemaniacos.tv", "https://seriemaniacos.tv/feed/", "rss"),
    ("Crunchyroll Notícias", "crunchyroll.com", "https://cr-news-api-service.prd.crunchyrollsvc.com/v1/pt-BR/rss", "rss"),
    ("Adrenaline", "adrenaline.com.br", "https://www.adrenaline.com.br/games/feed/", "rss"),
    ("Combo Infinito", "comboinfinito.com.br", "https://www.comboinfinito.com.br/principal/feed/", "rss"),
    ("Nintendo Blast", "nintendoblast.com.br", "https://www.nintendoblast.com.br/feeds/posts/default?alt=rss", "rss"),
    ("Deadline", "deadline.com", "https://deadline.com/v/film/feed/", "rss"),
    ("Deadline", "deadline.com", "https://deadline.com/v/tv/feed/", "rss"),
    ("Variety", "variety.com", "https://variety.com/v/film/feed/", "rss"),
    ("Variety", "variety.com", "https://variety.com/v/tv/feed/", "rss"),
]
FONTES_EM_INGLES = {"Deadline", "Variety"}
DIAS_ANTERIORES = 4
LIMITE_DA_FILA = 64
AGENTE = "PagoMeiaEditorial/1.0"


def baixar(url, limite=1_600_000, tempo=8):
    with urlopen(Request(url, headers={"User-Agent": AGENTE}), timeout=tempo) as resposta:
        dados = resposta.read(limite + 1)
        if len(dados) > limite:
            raise ValueError("resposta acima do limite")
        return dados


def limpar(valor):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", valor or "")).split())


def dominio(url):
    return (urlsplit(url).hostname or "").removeprefix("www.")


def url_https(url):
    try:
        partes = urlsplit(url)
        if partes.scheme == "https" and partes.hostname and not (partes.username or partes.password or partes.port) and len(url) <= 1800:
            return partes._replace(fragment="").geturl()
    except ValueError:
        pass
    return ""


def data(valor):
    try:
        return datetime.fromisoformat(valor.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, AttributeError):
        try:
            return parsedate_to_datetime(valor).astimezone(timezone.utc)
        except (ValueError, TypeError):
            return None


class Pagina(HTMLParser):
    def __init__(self, texto):
        super().__init__()
        self.meta = {}
        self.feed(texto)

    def handle_starttag(self, tag, pares):
        attrs = dict(pares)
        if tag == "meta" and attrs.get("content"):
            chave = attrs.get("property") or attrs.get("name") or attrs.get("itemprop")
            if chave:
                self.meta.setdefault(chave.lower(), attrs["content"])


def ler_materia(url):
    texto = baixar(url).decode("utf-8", errors="replace")
    cabecalho = re.split(r"</head\s*>", texto, maxsplit=1, flags=re.I)[0]
    meta = Pagina(cabecalho).meta
    publicada = meta.get("article:published_time") or meta.get("datepublished")
    if not publicada:
        publicada = (re.search(r'"datePublished"\s*:\s*"([^"]+)"', texto) or [None, ""])[1]
    subtitulo = re.search(
        r"""<h2\b[^>]*\bclass=["'][^"']*\bsubtitle\b[^"']*["'][^>]*>(.*?)</h2\s*>""",
        texto, flags=re.I | re.S,
    )
    imagem = meta.get("og:image:secure_url") or meta.get("og:image") or meta.get("twitter:image")
    return {
        "title": limpar(meta.get("og:title") or meta.get("twitter:title")),
        "summary": limpar(meta.get("og:description") or meta.get("description")),
        "description": limpar(meta.get("description")),
        "subtitle": limpar(subtitulo[1]) if subtitulo else "",
        "publishedAt": publicada,
        "imageUrl": url_https(urljoin(url, imagem)) if imagem else "",
    }


def rss(conteudo, host):
    canal = XML.fromstring(conteudo).find("channel")
    if canal is None:
        raise ValueError("feed sem canal RSS")
    for item in canal.findall("item")[:65]:
        url = url_https(item.findtext("link", "").strip())
        if not url or dominio(url) != host:
            continue
        imagem = ""
        for midia in item:
            tag = midia.tag.rsplit("}", 1)[-1]
            if tag in {"thumbnail", "content", "enclosure"}:
                tipo = midia.get("type", "")
                if midia.get("url") and (not tipo or tipo.startswith("image/")):
                    imagem = url_https(urljoin(url, midia.attrib["url"]))
                    if imagem:
                        break
        yield {
            "url": url, "title": limpar(item.findtext("title")),
            "summary": limpar(item.findtext("description")),
            "publishedAt": item.findtext("pubDate", ""), "imageUrl": imagem,
        }


def sitemap(conteudo, host):
    raiz = XML.fromstring(conteudo)
    if raiz.tag.rsplit("}", 1)[-1] != "urlset":
        raise ValueError("sitemap inválido")
    for entrada in raiz:
        url = url_https(entrada.findtext("{*}loc", "").strip())
        noticia = entrada.find("{*}news")
        if not url or dominio(url) != host or noticia is None:
            continue
        imagem = entrada.find("{*}image")
        capa = imagem.findtext("{*}loc", "").strip() if imagem is not None else ""
        yield {"url": url, "title": limpar(noticia.findtext("{*}title")), "summary": "",
               "publishedAt": noticia.findtext("{*}publication_date"), "imageUrl": url_https(capa)}


def enriquecer(item):
    try:
        dados = ler_materia(item["url"])
        if dados["imageUrl"]:
            item = {**item, "imageUrl": dados["imageUrl"]}
        item = {**item, "articleSummaries": [dados["subtitle"], dados["summary"], dados["description"]]}
    except (OSError, ValueError):
        pass
    return {**item, "articleChecked": True}


def inicio_da_janela(agora):
    fuso_br = timezone(timedelta(hours=-3))
    dia_br = agora.astimezone(fuso_br).date() - timedelta(days=DIAS_ANTERIORES)
    return datetime.combine(dia_br, datetime.min.time(), tzinfo=fuso_br)


def coletar_fonte(fonte, agora):
    nome, host, url, tipo = fonte
    status = {"source": nome, "url": url}
    try:
        conteudo = baixar(url)
        materias = list(rss(conteudo, host) if tipo == "rss" else sitemap(conteudo, host))
    except (OSError, ValueError, XML.ParseError) as erro:
        return {**status, "ok": False, "error": str(erro)}, []
    recentes = []
    desde = inicio_da_janela(agora)
    for item in materias:
        publicada = data(item["publishedAt"])
        if publicada and desde <= publicada <= agora + timedelta(minutes=30):
            recentes.append({**item, "source": nome, "publishedAt": publicada.isoformat()})
    candidatos = [item for item in recentes if tema_da_materia(item["title"])
                  or tema_da_materia(item["summary"][:450])]
    if tipo == "sitemap":
        def prioridade_para_capa(item):
            editorial = classificar(item["title"])
            return 0 if editorial and editorial[1] not in CATEGORIAS_DE_VIDEO else 1 if editorial else 2

        candidatos.sort(key=prioridade_para_capa)
        with ThreadPoolExecutor(max_workers=6) as pool:
            capas = list(pool.map(enriquecer, candidatos[:32]))
        candidatos = [*capas, *candidatos[32:]]
    selecionadas = []
    for item in candidatos:
        editorial = classificar(item["title"], item["summary"] or next(
            (resumo for resumo in item.get("articleSummaries", []) if resumo), ""))
        if editorial:
            tema, categoria = editorial
            selecionadas.append({**item, "topic": tema, "category": categoria})
    return {**status, "ok": True, "read": len(materias), "recent": len(recentes),
            "selected": len(selecionadas)}, selecionadas


def resumo_da_materia(item):
    titulo = re.findall(r"\w+", normalizar(item["title"]))
    for resumo in [*item.get("articleSummaries", []), item["summary"]]:
        palavras = re.findall(r"\w+", normalizar(resumo))
        if len(palavras) < 5 or palavras == titulo:
            continue
        if palavras[:len(titulo)] == titulo:
            cortes = list(re.finditer(r"\S+", resumo))
            if len(cortes) <= len(titulo):
                continue
            resumo = resumo[cortes[len(titulo)].start():].lstrip(" |—–:.-")
        primeira_frase = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ú])", resumo, maxsplit=1)[0]
        palavras_texto = primeira_frase.split()
        if len(palavras_texto) < 5:
            continue
        if len(palavras_texto) > 25:
            return " ".join(palavras_texto[:25]).rstrip(",;:") + "…"
        return primeira_frase
    return ""


def localizar(itens, anteriores):
    cache = {item.get("translationKey"): item for item in anteriores if item.get("language") == "pt-BR"}
    tradutor = None
    modelo_indisponivel = False
    for item in itens:
        titulo = item["title"]
        resumo = resumo_da_materia(item)
        campos_traducao = {}
        if item["source"] in FONTES_EM_INGLES:
            chave = hashlib.sha256(f"en-pt-2\0{titulo}\0{resumo}".encode()).hexdigest()
            campos_traducao = {"originalTitle": titulo, "translationKey": chave}
            if chave in cache:
                titulo, resumo = cache[chave]["title"], cache[chave].get("summary", "")
            else:
                if modelo_indisponivel:
                    continue
                try:
                    if tradutor is None:
                        tradutor = Tradutor()
                    traduzido = tradutor.traduzir(titulo, manchete=True)
                    if not traduzido or normalizar(traduzido) == normalizar(titulo):
                        continue
                    if resumo:
                        legenda = tradutor.traduzir(resumo)
                        resumo = legenda if normalizar(legenda) != normalizar(resumo) else ""
                    titulo = traduzido
                except (ImportError, OSError, RuntimeError, ValueError) as erro:
                    print(f"Tradução indisponível nesta coleta: {erro}", file=sys.stderr)
                    modelo_indisponivel = True
                    continue
        if normalizar(resumo) == normalizar(titulo):
            resumo = ""
        campos_internos = {"articleSummaries", "articleChecked"}
        noticia = {chave: valor for chave, valor in item.items() if chave not in campos_internos}
        yield {**noticia, **campos_traducao, "title": titulo.upper(), "summary": resumo, "language": "pt-BR"}


def grupo_da_materia(item):
    categoria = "Trailer" if item["category"] == "Primeiras cenas" else item["category"]
    return item["topic"], categoria


def mesma_cobertura(primeira, segunda):
    if abs(data(primeira["publishedAt"]) - data(segunda["publishedAt"])) >= timedelta(hours=24):
        return False
    palavras = [set(re.findall(r"[a-z0-9]{3,}", normalizar(item["title"])))
                for item in (primeira, segunda)]
    comuns = len(palavras[0] & palavras[1])
    return palavras[0] == palavras[1] or (comuns >= 4 and comuns / len(palavras[0] | palavras[1]) >= .6)


def sem_repeticoes(itens):
    urls, grupos = set(), {}
    for item in itens:
        grupo = grupo_da_materia(item)
        cobertura = grupos.setdefault(grupo, [])
        if item["url"] in urls or any(mesma_cobertura(item, outra) for outra in cobertura):
            continue
        urls.add(item["url"])
        cobertura.append(item)
        yield item


def priorizar_cards(itens):
    recentes = sorted(itens, key=lambda item: item["publishedAt"], reverse=True)
    cards = [item for item in recentes if item["category"] not in CATEGORIAS_DE_VIDEO]
    videos = [item for item in recentes if item["category"] in CATEGORIAS_DE_VIDEO]
    nacionais = [item for item in videos if item["topic"] in PAUTAS_NACIONAIS][:3]
    urls_nacionais = {item["url"] for item in nacionais}
    demais = [item for item in videos if item["url"] not in urls_nacionais]
    return [*cards[:LIMITE_DA_FILA-len(nacionais)], *nacionais, *demais[:12-len(nacionais)]][:LIMITE_DA_FILA]


def montar_fila(resultados, agora, anteriores=()):
    prioridade = {nome: indice for indice, nome in enumerate(dict.fromkeys(fonte[0] for fonte in FONTES))}
    selecionadas = sorted((item for _, itens in resultados for item in itens),
                          key=lambda item: (prioridade[item["source"]], -data(item["publishedAt"]).timestamp()))
    itens = priorizar_cards(sem_repeticoes(selecionadas))
    with ThreadPoolExecutor(max_workers=8) as pool:
        itens = list(pool.map(lambda item: item if item.get("articleChecked") else enriquecer(item), itens))
    itens = list(localizar(itens, anteriores))
    desde = inicio_da_janela(agora)
    anteriores_validas = []
    for item in anteriores:
        publicada = data(item["publishedAt"])
        if item.get("language") != "pt-BR" or not publicada or publicada < desde:
            continue
        editorial = classificar(item.get("originalTitle") or item["title"], item.get("summary", ""))
        if editorial:
            tema, categoria = editorial
            anteriores_validas.append({**item, "topic": tema, "category": categoria})
    itens = priorizar_cards(sem_repeticoes([*itens, *anteriores_validas]))
    chaves = set()
    for item in itens:
        dia_br = (data(item["publishedAt"]) - timedelta(hours=3)).date()
        chave = f'{normalizar(item["topic"])}:{item["category"]}:{dia_br}'
        item["key"] = chave if chave not in chaves else f'{chave}|{item["url"]}'
        chaves.add(chave)
    fontes = [status for status, _ in resultados]
    return {"updatedAt": agora.isoformat(), "availableSources": len({s["source"] for s in fontes if s["ok"]}),
            "sources": fontes, "items": itens}


FUSO_BR = timezone(timedelta(hours=-3))
JUSTWATCH_CHARTS = "https://www.justwatch.com/br/streaming-charts"
STREAMINGS = {
    "netflix": ("Netflix", {"nfx", "nfa"}),
    "prime": ("Prime Video", {"prv", "pva"}),
    "max": ("HBO Max", {"mxx", "hbm"}),
    "disney": ("Disney+", {"dnp"}),
    "apple": ("Apple TV", {"atp"}),
    "paramount": ("Paramount+", {"pmp"}),
    "globoplay": ("Globoplay", {"gop"}),
}
JUSTWATCH_QUERY = """
query PagoMeiaStreaming($kind: StreamingChartObjectType!, $after: String!) {
  streamingCharts(country: BR, first: 100, after: $after,
    filter: {category: WEEKLY_POPULARITY_SAME_CONTENT_TYPE, objectType: $kind}
  ) {
    pageInfo { hasNextPage endCursor }
    edges {
      streamingChartInfo { rank updatedAt }
      node {
        ... on Movie {
          content(country: BR, language: pt) { title fullPath posterUrl }
          offers(country: BR, platform: WEB, filter: {monetizationTypes: [FLATRATE]}) {
            package { shortName icon }
          }
        }
        ... on Show {
          content(country: BR, language: pt) { title fullPath posterUrl }
          offers(country: BR, platform: WEB, filter: {monetizationTypes: [FLATRATE]}) {
            package { shortName icon }
          }
        }
      }
    }
  }
}"""


def pagina_justwatch(tipo, cursor):
    corpo = json.dumps({"query": JUSTWATCH_QUERY, "variables": {"kind": tipo, "after": cursor}}).encode()
    requisicao = Request("https://apis.justwatch.com/graphql", data=corpo, headers={
        "Content-Type": "application/json", "User-Agent": AGENTE, "Origin": "https://www.justwatch.com",
        "Referer": JUSTWATCH_CHARTS,
    })
    with urlopen(requisicao, timeout=15) as resposta:
        dados = json.loads(resposta.read(900_000))
    if dados.get("errors") or not dados.get("data", {}).get("streamingCharts"):
        raise ValueError("Não foi possível consultar o ranking do JustWatch.")
    return dados["data"]["streamingCharts"]


def imagem_justwatch(caminho, pasta, perfil):
    arquivo = (caminho or "").replace("{profile}", perfil).replace("{format}", "jpg")
    if re.fullmatch(fr"/{pasta}/\d+/{perfil}/[^/?#]+\.jpg", arquivo):
        return "https://images.justwatch.com" + arquivo
    return ""


def ranking_justwatch(tipo, sabado):
    listas = {id_: {"id": id_, "name": nome, "iconUrl": "", "titles": []}
              for id_, (nome, _) in STREAMINGS.items()}
    cursor = ""
    ultimo_rank = 0
    for _ in range(5):
        pagina = pagina_justwatch(tipo, cursor)
        for aresta in pagina.get("edges", []):
            info = aresta.get("streamingChartInfo") or {}
            publicada = data(info.get("updatedAt"))
            rank = info.get("rank")
            if not isinstance(rank, int) or rank <= ultimo_rank:
                raise ValueError("O JustWatch retornou posições fora de ordem.")
            ultimo_rank = rank
            if not publicada or publicada.astimezone(FUSO_BR).date() != sabado:
                continue
            no = aresta.get("node") or {}
            conteudo = no.get("content") or {}
            titulo = limpar(conteudo.get("title"))
            caminho = conteudo.get("fullPath") or ""
            prefixo = "/br/filme/" if tipo == "MOVIE" else "/br/serie/"
            if not titulo or not caminho.startswith(prefixo):
                continue
            ofertas = [oferta["package"] for oferta in no.get("offers", []) if oferta and oferta.get("package")]
            for id_, (_, codigos) in STREAMINGS.items():
                lista = listas[id_]
                if len(lista["titles"]) >= 5:
                    continue
                correspondentes = [oferta for oferta in ofertas if oferta.get("shortName") in codigos]
                if not correspondentes or any(anterior["path"] == caminho for anterior in lista["titles"]):
                    continue
                lista["iconUrl"] = lista["iconUrl"] or imagem_justwatch(correspondentes[0].get("icon"), "icon", "s100")
                lista["titles"].append({"rank": len(lista["titles"]) + 1, "title": titulo[:120], "path": caminho,
                                         "imageUrl": imagem_justwatch(conteudo.get("posterUrl"), "poster", "s718")})
        info_pagina = pagina.get("pageInfo") or {}
        proximo = info_pagina.get("endCursor")
        if all(len(lista["titles"]) >= 5 for lista in listas.values()) or not info_pagina.get("hasNextPage") or not proximo or proximo == cursor:
            break
        cursor = proximo
    completas = [lista for lista in listas.values() if len(lista["titles"]) == 5 and lista["iconUrl"]]
    if not completas:
        raise ValueError("O JustWatch retornou listas incompletas por streaming.")
    return completas


def atualizar_ranking(agora, anterior):
    dia = agora.astimezone(FUSO_BR).date()
    if dia.weekday() not in {5, 6}:
        return anterior
    sabado = dia - timedelta(days=dia.weekday() - 5)
    if isinstance(anterior, dict) and anterior.get("end") == sabado.isoformat() and anterior.get("format") == "platforms-v1":
        return anterior
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            filmes, series = pool.map(lambda tipo: ranking_justwatch(tipo, sabado), ("MOVIE", "SHOW"))
    except (OSError, TypeError, ValueError, AttributeError) as erro:
        print(f"Ranking semanal ainda indisponível: {erro}", file=sys.stderr)
        return anterior
    return {"format": "platforms-v1", "start": (sabado - timedelta(days=6)).isoformat(), "end": sabado.isoformat(),
            "collectedAt": agora.isoformat(), "movies": filmes, "shows": series}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", type=Path, default=Path("dados/noticias.json"))
    args = parser.parse_args()
    agora = datetime.now(timezone.utc)
    with ThreadPoolExecutor(max_workers=8) as pool:
        resultados = list(pool.map(lambda fonte: coletar_fonte(fonte, agora), FONTES))
    anterior = json.loads(args.saida.read_text(encoding="utf-8")) if args.saida.exists() else {}
    fila = montar_fila(resultados, agora, anterior.get("items", []))
    ranking = atualizar_ranking(agora, anterior.get("streamingRanking"))
    if ranking:
        fila["streamingRanking"] = ranking
    for status in fila["sources"]:
        print(json.dumps(status, ensure_ascii=False))
    if not fila["availableSources"]:
        if not anterior or not ranking or ranking == anterior.get("streamingRanking"):
            raise SystemExit("Nenhuma fonte respondeu. A fila anterior foi preservada.")
        fila = {**anterior, "streamingRanking": ranking}
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    temporario = args.saida.with_suffix(".tmp")
    temporario.write_text(json.dumps(fila, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporario.replace(args.saida)
    print(f"{len(fila['items'])} pautas na fila, {sum(bool(i['imageUrl']) for i in fila['items'])} com URL de capa.")


if __name__ == "__main__":
    main()
