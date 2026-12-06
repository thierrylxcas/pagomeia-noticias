import hashlib
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

MODELO = Path(".traducao/translate-en_pt-1_9")
ARQUIVO = MODELO.name + ".argosmodel"
URLS = (
    "https://argos-net.com/v1/" + ARQUIVO,
    "https://huggingface.co/TiberiuCristianLeon/Argostranslate/resolve/"
    "87d203bb2f327468181aded3cfe89b2c57c5df70/" + ARQUIVO,
)
SHA256 = "0c5350a2fa5b923de1346edc0d42e08e38bab2e33cede3a0b9a48eb4281ad8a9"
TERMOS_EDITORIAIS = {
    "renews": "renova",
    "renewed": "renovada",
    "cancels": "cancela",
    "gets": "ganha",
    "reboque": "trailer",
    "prequel": "prelúdio",
    "spinoff": "derivado",
    "spin-off": "derivado",
}
INGLES_RESIDUAL = re.compile(
    r"\b(?:series teases|nefarious origins|release date|first look|new footage|"
    r"gets a|returns for|for a new|for another|season finale)\b", re.I,
)
ARQUIVOS = ("sentencepiece.model", "model/config.json", "model/model.bin", "model/shared_vocabulary.json")


def extrair(arquivo):
    with arquivo.open("rb") as dados:
        if hashlib.file_digest(dados, "sha256").hexdigest() != SHA256:
            raise ValueError("verificação do modelo de tradução falhou")
    with ZipFile(arquivo) as pacote:
        for membro in ARQUIVOS:
            pacote.extract((MODELO / membro).relative_to(MODELO.parent).as_posix(), MODELO.parent)


def preparar():
    if all((MODELO / membro).is_file() for membro in ARQUIVOS):
        return
    with TemporaryDirectory() as pasta:
        arquivo = Path(pasta) / ARQUIVO
        for url in URLS:
            try:
                subprocess.run(
                    ["curl", "--fail", "--silent", "--show-error", "--location", "--connect-timeout", "8",
                     "--max-time", "30", "--output", str(arquivo), url],
                    check=True,
                )
                extrair(arquivo)
                return
            except (OSError, ValueError, subprocess.CalledProcessError) as erro:
                print(f"Modelo de tradução indisponível em {url}: {erro}")
    raise SystemExit("Não foi possível preparar a tradução.")


class Tradutor:
    def __init__(self):
        import ctranslate2
        import sentencepiece
        import langdetect

        perfis = Path(langdetect.__file__).with_name("profiles")
        self.idiomas = langdetect.DetectorFactory()
        self.idiomas.load_profile(str(perfis))
        self.idiomas.set_seed(0)

        self.tokenizador = sentencepiece.SentencePieceProcessor(model_file=str(MODELO / "sentencepiece.model"))
        self.modelo = ctranslate2.Translator(str(MODELO / "model"), device="cpu", intra_threads=2)

    def traduzir(self, texto, manchete=False):
        from langdetect.lang_detect_exception import LangDetectException

        for tentativa in (texto, texto.lower()) if manchete else (texto,):
            traduzido = self._traduzir(tentativa)
            if INGLES_RESIDUAL.search(traduzido):
                continue
            detector = self.idiomas.create()
            detector.append(traduzido)
            try:
                if detector.detect() == "pt":
                    return traduzido
            except LangDetectException:
                continue
        return ""

    def _traduzir(self, texto):
        if not texto:
            return ""
        tokens = self.tokenizador.encode(texto, out_type=str)
        resultado = self.modelo.translate_batch([tokens], beam_size=4, max_decoding_length=192)[0]
        traduzido = self.tokenizador.decode(resultado.hypotheses[0]).replace("▁", " ").strip()
        for termo, equivalente in TERMOS_EDITORIAIS.items():
            traduzido = re.sub(rf"\b{termo}\b", equivalente, traduzido, flags=re.I)
        return traduzido


if __name__ == "__main__":
    preparar()
