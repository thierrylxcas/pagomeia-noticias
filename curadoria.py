import re
import unicodedata

TEMAS = [
    ("Aranhaverso 3", r"aranhaverso|spider.verse|spider.man.*beyond"),
    ("Homem-Aranha", r"homem.aranha|spider.man"),
    ("A Odisseia", r"\bodisseia\b|\bodyssey\b"),
    ("Resident Evil", r"resident evil"),
    ("Godzilla", r"godzilla|monsterverse"),
    ("Jogos Vorazes", r"jogos vorazes|hunger games|sunrise on the reaping"),
    ("The Boys", r"the boys|vought rising|vought: a origem"),
    ("Lanternas", r"\blanterns?\b|\blanternas\b"),
    ("The Pitt", r"the pitt"),
    ("Carrie", r"\bcarrie\b"),
    ("Crystal Lake", r"crystal lake|friday the 13th|sexta.feira 13"),
    ("Devoradores de Estrelas", r"devoradores de estrelas|project hail mary"),
    ("One Piece", r"one piece"),
    ("O Corpo", r"\bo corpo\b|\bthe body\b"),
    ("Vingadores", r"vingadores|avengers|doomsday|secret wars"),
    ("Duna", r"\bduna\b|\bdune\b"),
    ("Batman", r"batman|clayface|cara.de.barro"),
    ("Harry Potter", r"harry potter"),
    ("O Senhor dos Anéis", r"senhor dos aneis|lord of the rings|the rings of power"),
    ("Star Wars", r"star wars|mandalorian"),
    ("Stranger Things", r"stranger things"),
    ("Percy Jackson", r"percy jackson"),
    ("Pânico", r"scream [78]|panico [78]"),
    ("Matador de Aluguel", r"matador de aluguel|\broad house\b"),
    ("Da Magia à Sedução", r"da magia a seducao|practical magic"),
    ("The Morning Show", r"the morning show"),
    ("Heated Rivalry", r"heated rivalry|rivalidade ardente"),
    ("Euphoria", r"\beuphoria\b"),
    ("The Witcher", r"the witcher"),
    ("Avenida Brasil", r"avenida brasil"),
    ("Emily em Paris", r"emily (?:em|in) paris"),
    ("Marvel", r"mcu|marvel studios|iron man|homem de ferro"),
    ("DC", r"dc studios|superman|supergirl|mulher.maravilha|wonder woman"),
    ("Avatar", r"avatar:|avatar [3-5]\b"),
    ("Fallout", r"\bfallout\b"),
    ("Ruptura", r"\bruptura\b|\bseverance\b"),
    ("A Casa do Dragão", r"a casa do dragao|house of the dragon"),
    ("Oscar", r"\boscars?\b|academy awards"),
    ("Emmy", r"\bemmys?\b"),
]

COMERCIO_E_AGENDA = re.compile(
    r"onde assistir|como assistir|rumou?r|vazamento|vazou|teoriza|ending explained|"
    r"how to watch|where to watch|lancamentos da semana|pre.order|steelbook|"
    r"programacao|horarios?|agenda|comprar|abre vendas?|explicad[oa]|"
    r"marca (?:painel|presenca)|confirma (?:painel|presenca)|vai (?:ao|a) (?:painel|ccxp)|"
    r"revela o que .*assistir|aproveitam sao paulo|se declara ao brasil"
)
BILHETERIA = re.compile(r"bilheteria|box office")
EXCEPCIONAL = re.compile(
    r"recorde|all.time|record.breaking|shatters?|da historia|historica|"
    r"maior (?:fracasso|estreia|bilheteria) (?:de todos os tempos|da historia)|"
    r"pior (?:estreia|bilheteria) (?:de todos os tempos|da historia)"
)
EVENTOS = [
    ("Renovação", r"renovad[oa]s?|renovou|renewed|volta(?:ra)? para (?:a|uma) .*temporada"),
    ("Cancelamento", r"cancelad[oa]s?|cancelou|cancelled|canceled"),
    ("Primeiras cenas", r"primeiras? cenas?|first (?:look|footage)|trecho inedito|(?:nova|veja|confira) (?:a )?previa"),
    ("Trailer", r"trailer|\bteaser\b"),
    ("Primeiras imagens", r"primeiras? (?:imagem|imagens|fotos?)|poster (?:oficial|revelado)|first (?:images|photos)"),
    ("Primeiras reações", r"primeiras? reacoes|novas reacoes .*criticos|first reactions"),
    ("Estreia", r"data de estreia|data de lancamento|sets .*release date|"
                r"sets .*premiere|estreia em .*\d|release date announced"),
    ("Elenco", r"confirmad[oa] no elenco|entra para o elenco|reforca o elenco|"
               r"confirma participacao no filme|confirmad[oa] como (?:vilao|vil[aã])|"
               r"\bjoins\b.*\bcast\b|\bcasts\b|\bcast as\b"),
    ("Filmagens", r"inicia filmagens|comecam as filmagens|encerra filmagens|gravacoes .*finalizadas|starts filming|begins filming"),
    ("Anúncio", r"sequencia confirmada|novo filme confirmado|ganha (?:um )?novo filme|"
                r"ganha (?:uma )?sequencia|greenlit|gets a sequel|producao confirmada"),
]
PREMIOS = [
    ("Oscar", r"\boscars?\b|academy awards"),
    ("Emmy", r"\bemmys?\b"),
    ("Critics Choice Awards", r"critics.choice awards"),
]
RESULTADOS = re.compile(r"shortlist|indicad[oa]s|indicacoes|nominees?|nominations? revealed|winners?|vencedores|venceu")
TRAILER_FUTURO = re.compile(
    r"data (?:para|d[oae]) .*trailer|trailer chega|trailer sai|deve ganhar trailer|"
    r"trailer (?:amanha|segunda|coming|date|tomorrow)|"
    r"trailer (?:sera|vai ser) (?:divulgado|lancado|exibido)|expects? .*trailer"
)


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))


def tema_da_materia(titulo):
    texto = normalizar(titulo)
    return next((nome for nome, padrao in PREMIOS + TEMAS if re.search(padrao, texto)), None)


def classificar(titulo, resumo=""):
    titulo = normalizar(titulo)
    resumo = normalizar(resumo[:450])
    if COMERCIO_E_AGENDA.search(titulo):
        return None
    tema = tema_da_materia(titulo)
    if not tema:
        return None
    if tema in {nome for nome, _ in PREMIOS}:
        return (tema, "Premiação") if RESULTADOS.search(titulo) else None
    if BILHETERIA.search(titulo):
        return (tema, "Bilheteria") if EXCEPCIONAL.search(titulo) else None
    if TRAILER_FUTURO.search(titulo):
        return None
    for parte in (titulo, resumo):
        for categoria, padrao in EVENTOS:
            if re.search(padrao, parte):
                return tema, categoria
    return None
