import re
import unicodedata

TEMAS_NACIONAIS = [
    ("Marta", r"^marta\s*[|:–—](?=.*\b(?:filme|longa|trailer|cinebiografia|serie|documentario|poster|elenco|filmagens)\b)|\b(?:cinebiografia|filme|longa|documentario) (?:de |da |sobre a? ?|sobre )?(?:a jogadora )?marta\b|\bmarta\b.{0,80}\b(?:cinebiografia|rainha do futebol)\b"),
    ("Cinema brasileiro", r"\b(?:filme|longa(?:.metragem)?|serie|documentario|cinebiografia|animacao|producao)\s+(?:original\s+)?(?:brasileir[oa]|nacional)\b|\b(?:filme|longa|serie|documentario|cinebiografia|animacao)\b.{0,80}\b(?:globo filmes|globoplay original|netflix brasil|cinema brasileiro|audiovisual brasileiro)\b|\b(?:globo filmes|globoplay original|netflix brasil|cinema brasileiro|audiovisual brasileiro)\b.{0,80}\b(?:filme|longa|serie|documentario|cinebiografia|animacao)\b"),
]
PAUTAS_NACIONAIS = {nome for nome, _ in TEMAS_NACIONAIS}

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
    ("Um Cavaleiro dos Sete Reinos", r"(?:um |o )?cavaleiro dos sete reinos|knight of the seven kingdoms|dunk (?:e|and|&) egg"),
    ("Nárnia", r"\bnarnia\b|sobrinho do mago|magician.s nephew"),
    ("Neuromancer", r"\bneuromancer\b"),
    ("Game of Thrones", r"game of thrones"),
    ("The Last of Us", r"the last of us"),
    ("Wandinha", r"\bwandinha\b|\bwednesday\b.*(?:netflix|addams|jenna ortega)"),
    ("John Wick", r"john wick"),
    ("Invencível", r"\binvencivel\b|\binvincible\b"),
    ("Quarteto Fantástico", r"quarteto fantastico|fantastic four"),
    ("X-Men", r"\bx.men\b|wolverine"),
    ("Sonic", r"\bsonic\b"),
    ("Super Mario", r"super mario|mario galaxy"),
    ("Zelda", r"\bzelda\b|ocarina of time"),
    ("Pokémon", r"\bpokemon\b"),
    ("GTA", r"\bgta\s*(?:vi|6)\b|grand theft auto"),
    ("BioShock", r"\bbioshock\b"),
    ("God of War", r"god of war"),
    ("Final Fantasy", r"final fantasy"),
    ("Silent Hill", r"silent hill"),
    ("Half-Life", r"half.life"),
    ("Elden Ring", r"elden ring"),
    ("Tomb Raider", r"tomb raider"),
    ("Cyberpunk", r"\bcyberpunk\b"),
    ("Baldur’s Gate", r"baldur.s gate"),
    ("Assassin’s Creed", r"assassin.s creed"),
    ("Mortal Kombat", r"mortal kombat"),
    ("Oscar", r"\boscars?\b|academy awards"),
    ("Emmy", r"\bemmys?\b"),
]

COMERCIO_E_AGENDA = re.compile(
    r"onde assistir|como assistir|rumou?r|vazamento|vazou|teoriza|ending explained|"
    r"how to watch|where to watch|lancamentos da semana|pre.order|steelbook|"
    r"programacao|horarios?|agenda|comprar|abre vendas?|explicad[oa]|"
    r"marca (?:painel|presenca)|confirma (?:painel|presenca)|vai (?:ao|a) (?:painel|ccxp)|"
    r"revela o que .*assistir|aproveitam sao paulo|se declara ao brasil|"
    r"^critica\b|^review\b|\bteorias?\b|\bquem e\b|\bo que sabemos\b|\bguia\b|\bprevisoes\b|\bpalpites\b|nao vai participar (?:do|da) (?:lancamento|estreia|premiere)"
)
BILHETERIA = re.compile(r"bilheteria|box office")
EXCEPCIONAL = re.compile(
    r"recorde|all.time|record.breaking|shatters?|da historia|historica|"
    r"maior (?:fracasso|estreia|bilheteria) (?:de todos os tempos|da historia)|"
    r"pior (?:estreia|bilheteria) (?:de todos os tempos|da historia)"
)
EVENTOS_PARA_CARD = [
    ("Elenco", r"confirmad[oa] no elenco|entra (?:para|no) o? ?elenco|reforca o elenco|se junta ao elenco|\bescalad[oa]\b|sera (?:o|a) [^.?!;]{2,50} em |vai interpretar|interpretara|retorna (?:como|ao papel)|volta (?:como|ao papel)|\bjoins\b.*\bcast\b|\bcasts\b|\bcast as\b|\bto play\b|\bto star (?:in|as)\b"),
    ("Renovação", r"renovad[oa]s?|renovou|ganha (?:uma |a )?nova temporada|renewed|volta(?:ra)? para (?:a|uma) .*temporada"),
    ("Cancelamento", r"cancelad[oa]s?|cancelou|cancelled|canceled"),
    ("Pôster", r"(?:ganha|recebe|revela|divulga|libera|lanca|mostra|novo|novos|oficial) .{0,35}?\b(?:poster(?:es)?|cartaz(?:es)?)\b|\b(?:poster|cartaz) (?:oficial|inedito|revelado|novo)\b|official poster|key art"),
    ("Primeiras imagens", r"primeiras? (?:imagem|imagens|fotos?)|imagens? oficiais|fotos? oficiais|first (?:images|photos)|official stills"),
    ("Produção", r"\bpausa (?:o |a |as )?(?:filme|serie|producao|filmagens?)|\bpausa\b.{0,30}\b(?:avatar|producao|filmagens)\b|\b(?:producao|filmagens?)\b.{0,30}\b(?:pausad[oa]s?|suspens[oa]s?|congelad[oa]s?|paralisad[oa]s?)\b|\b(?:pausad[oa]s?|suspens[oa]s?|congelad[oa]s?|paralisad[oa]s?)\b|\b(?:put on hold|production paused|production suspended|filming halted|shelves)\b"),
    ("Filmagens", r"inicia (?:as )?filmagens|comecam (?:as )?filmagens|encerra (?:as )?filmagens|filmagens (?:comecam|terminam|encerradas|finalizadas)|gravacoes .*finalizadas|sendo rodad[oa]|starts filming|begins filming|wraps filming|production wraps"),
    ("Estreia", r"data (?:de|da|para) (?:a )?estreia|data de lancamento|sets .*release date|sets .*premiere|estreia em (?:\d|janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)|chega (?:aos cinemas|ao streaming) (?:em|no dia)|release date announced|adiad[oa]s?|\bdelayed\b"),
    ("Anúncio", r"sequencia confirmada|novo filme confirmado|ganha (?:um )?novo filme|ganha (?:uma )?sequencia|ganha (?:um )?(?:jogo|filme|serie) propri[oa]|greenlit|gets a sequel|producao confirmada|vai ganhar (?:uma )?sequencia|(?:filme|serie|sequencia|remake|remaster|spin.off) .{0,20}em desenvolvimento|encomenda (?:um |uma )?(?:filme|serie|nova temporada)|(?:anuncia|confirma|revela) .{0,45}(?:remake|remaster|spin.off|novo filme|nova serie|nova temporada)|(?:remake|remaster|spin.off|nova temporada) .{0,25}(?:confirmad[oa]|anunciad[oa])"),
]
EVENTOS_DE_VIDEO = [
    ("Bastidores", r"(?:video|teaser|trailer|previa|making.of)\b.{0,36}\bbastidores\b|\bbastidores\b.{0,32}\b(?:video|teaser|trailer|previa)\b|behind.the.scenes (?:video|featurette)|\bfeaturette\b"),
    ("Trailer", r"\btrailer\b|\bteaser\b"),
    ("Primeiras cenas", r"primeiras? cenas?|first footage|cenas? ineditas?|trecho inedito|(?:ganha|revela|recebe|divulga|confira|veja) (?:uma? |a )?(?:nova )?previa"),
]
CATEGORIAS_DE_VIDEO = {categoria for categoria, _ in EVENTOS_DE_VIDEO}
PREMIOS = [
    ("The Game Awards", r"the game awards|\btga\s*20\d{2}\b"),
    ("Globo de Ouro", r"golden globes?|globo de ouro"),
    ("BAFTA", r"\bbaftas?\b"),
    ("Oscar", r"\boscars?\b|academy awards"),
    ("Emmy", r"\bemmys?\b"),
    ("Critics Choice Awards", r"critics.choice awards"),
]
RESULTADOS = re.compile(r"shortlist|indicad[oa]s|indicacoes|nominees?|nominations? revealed|winners?|vencedores|venceu|\bvence\b|\bleva (?:o|a) (?:premio|trofeu)\b|\bganhou\b|\bganham\b")
TRAILER_FUTURO = re.compile(
    r"data (?:para|d[oae]) .*trailer|trailer (?:chega|sai) (?:em|na|no|dia|hoje|amanha)|deve ganhar trailer|"
    r"trailer (?:amanha|segunda|coming|date|tomorrow)|"
    r"trailer (?:sera|vai ser) (?:divulgado|lancado|exibido)|expects? .*trailer|amanha (?:sai|chega) (?:o |um )?(?:trailer|teaser)|quando (?:sai|saira|chega|chegara|estreia) (?:o |um )?(?:trailer|teaser)"
)


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))


def tema_da_materia(titulo):
    texto = normalizar(titulo)
    return next((nome for nome, padrao in PREMIOS + TEMAS_NACIONAIS + TEMAS if re.search(padrao, texto)), None)


def classificar(titulo, resumo=""):
    titulo = normalizar(titulo)
    primeira_frase = re.split(r"(?<=[.!?])\s", resumo[:450], maxsplit=1)[0]
    resumo = normalizar(primeira_frase)
    if COMERCIO_E_AGENDA.search(titulo):
        return None
    tema = tema_da_materia(titulo)
    categorias = EVENTOS_PARA_CARD + EVENTOS_DE_VIDEO
    if not tema:
        # Manchetes referem-se às vezes ao elenco ou à temporada sem repetir o nome da obra.
        if any(re.search(padrao, titulo) for _, padrao in categorias):
            tema = tema_da_materia(resumo)
    if not tema:
        return None
    if tema in {nome for nome, _ in PREMIOS}:
        return (tema, "Premiação") if RESULTADOS.search(titulo) else None
    if BILHETERIA.search(titulo):
        return (tema, "Bilheteria") if EXCEPCIONAL.search(titulo) else None
    for categoria, padrao in EVENTOS_PARA_CARD:
        if re.search(padrao, titulo):
            return tema, categoria
    for categoria, padrao in EVENTOS_DE_VIDEO:
        if re.search(padrao, titulo):
            return None if TRAILER_FUTURO.search(titulo) else (tema, categoria)
    for categoria, padrao in EVENTOS_PARA_CARD:
        if re.search(padrao, resumo):
            return tema, categoria
    return None
