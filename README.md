# PagoMeia Notícias

Coletor editorial independente do blog. Usa o sitemap de notícias do Omelete e os feeds RSS de CinePOP, O Vício, Deadline e Variety. Gera `dados/noticias.json` com as pautas das últimas 72 horas, link, fonte, data e URL de capa quando disponível.

## Primeiro teste no GitHub

Extraia o ZIP e abra o terminal na pasta que contém `coletar.py`. Com o GitHub CLI instalado:

```sh
gh auth login --web --scopes workflow
git init -b main
git add .
git commit -m "Adiciona coletor de notícias do PagoMeia"
gh repo create pagomeia-noticias --private --source=. --remote=origin --push
```

Se você já criou um repositório privado vazio pelo site do GitHub, execute os quatro primeiros comandos e use `git remote add origin URL_DO_REPOSITORIO` e `git push -u origin main` no lugar do último.

No repositório, abra **Actions → Coletar notícias do PagoMeia → Run workflow**. Depois da execução, confira **Code → dados → noticias.json**. O campo `sources` mostra quantas notícias cada endereço forneceu, quantas passaram pelo filtro e erros das fontes indisponíveis. O agendamento já vem a cada duas horas, aos 17 minutos da hora.

## Executar no computador

Com Python 3.10 ou mais recente:

```sh
python coletar.py
```

O coletor escreve o mesmo arquivo que o GitHub Actions. A fila anterior é preservada se todas as fontes falharem.

## Estúdio PagoMeia

O JSON é a saída para a integração com o Estúdio. O vínculo com um repositório privado requer acesso de leitura configurado no servidor do Estúdio. As credenciais devem ficar fora do GitHub e do código servido ao navegador. As imagens vêm como URLs da publicação ou do feed. O Estúdio ainda precisa validar e carregar os arquivos para exportar cards.
