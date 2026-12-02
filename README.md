# Consulta de servidores públicos

Trabalho de Sistemas para Internet II, desenvolvido por Pedro Machado, Marcos
Freitas e Alexsander Santos. A aplicação consulta informações dos conjuntos de
Aposentados e Carreiras/Cargos do Portal Brasileiro de Dados Abertos.

Repositório no GitHub: [arquivo-furg/spi2-consulta-servidores](https://github.com/arquivo-furg/spi2-consulta-servidores).

Executáveis prontos para Windows e Linux: [Entrega final](https://github.com/arquivo-furg/spi2-consulta-servidores/releases/tag/entrega-final).
O ZIP de envio contém o código-fonte, a documentação e o relatório. Para usar o
desktop sem compilar, baixe e extraia separadamente o pacote do seu sistema.

- `backend/`: API em Python, Flask e Gunicorn.
- `frontend/`: interface em React, TypeScript e Tailwind.
- `desktop/`: cliente Python/Tkinter para Windows e Linux, usando a mesma API.
- `db/`: tabelas, índices e scripts de tratamento e importação.
- `docs/`: documentação e relatório.

## Primeira execução

Para a web e a importação pelo container, instale Docker com o plugin Compose.
No Windows, inicie o Docker Desktop com containers Linux. Não é necessário
instalar Node, PostgreSQL ou Python no computador para esse caminho.
Baixe e extraia o projeto (ou clone o repositório) e entre na raiz.
Antes da primeira execução, coloque os datasets baixados manualmente nestas pastas:

```text
dados/
  aposentados/APOSENTADOS_MMYYYY.csv
  carreiras/CARREIRA_MMYYYY.txt
```

O recorte é de setembro de 2025 a agosto de 2026. Use os arquivos mensais
completos das duas fontes disponíveis no período, não apenas um par mensal.
Na coleta, agosto de 2026 estava indisponível; os 22 arquivos de setembro de
2025 a julho de 2026 somam cerca de 2,2 GB. Mantenha também o arquivo vazio
de Aposentados de dezembro de 2025. Os endereços HTTP e as competências estão
na [análise dos datasets](docs/analise-datasets.md).

Se os arquivos já estiverem em outra pasta ou em um pendrive, copie os CSVs
para `dados/aposentados/` e os TXTs para `dados/carreiras/`, mantendo os nomes.
O tratamento não move os arquivos brutos; ele lê essas pastas e organiza os
registros no banco.

Para baixar os arquivos, há também um script opcional com duas listas de
links HTTP fixos. Com Python instalado, execute `python db/baixar_dados.py`.
Ele cria as duas pastas e mantém os arquivos que já existem. Esse script não
é executado pelo Compose e não é necessário se os dados já estiverem disponíveis.

Os arquivos brutos e o banco preenchido não vêm no Git ou no ZIP. Eles podem
ser baixados da fonte ou copiados de uma coleta já realizada. A aplicação
não baixa arquivos do portal durante a inicialização.

Com o Docker em execução e os dados na pasta, rode:

```bash
docker compose up --build
```

Interface: http://localhost:5173. API: http://localhost:8000/health.
O Compose fornece valores locais para o banco. Um arquivo `.env` pode
substituí-los; os nomes das variáveis estão em `.env.example`. Não é obrigatório
criar um `.env` para testar com os valores locais. As portas 8000, 5173 e 5433
precisam estar livres; `DB_HOST_PORT` permite mudar só a porta publicada do banco.

A primeira inicialização trata todos os meses locais, gera um CSV temporário
e importa os registros no PostgreSQL. Aguarde a conclusão mostrada nos logs;
a API e o frontend só são liberados depois da carga. Se faltarem arquivos ou
o tratamento não produzir registros válidos, a inicialização informa o erro.

Cada linha válida mantém sua competência, situação, valor líquido e origem.
Vínculos de meses diferentes e homônimos permanecem em registros separados.
Na web e no desktop, combine a situação e o intervalo de competências com os
demais filtros para consultar um período ou acompanhar valores mês a mês.
Os arquivos brutos são lidos sem alterações, e o CSV intermediário é descartado.

Nas próximas inicializações, o banco já preenchido é reutilizado, sem tratar
ou importar novamente. Os dados ficam no volume `postgres_competencias` do PostgreSQL.

Ao atualizar a versão anterior, mantenha os arquivos brutos em `dados/` e rode
`docker compose up --build`. O Compose usa um volume separado para reconstruir
os registros mensais. O volume anterior, `postgres_data`, continua disponível.

### Conferir o funcionamento

Abra http://localhost:5173, escolha uma UF existente no arquivo importado e clique
em Buscar. Confira os resultados e a próxima página. A rota
http://localhost:8000/health deve responder com `sucesso: true`.
Para verificar o estado dos serviços, use `docker compose ps`;
para interromper e retomar os mesmos containers, use `docker compose stop`
e depois `docker compose start`.

`docker compose down` remove os contêineres, mas preserva o volume nomeado do
banco. Não use `docker compose down -v` em um banco que precise guardar: essa
opção apaga também os volumes. Faça backup antes de remover dados necessários.

O cliente desktop é executado fora do Docker. Os pacotes Windows e Linux
incluem seu próprio Python/Tkinter; para rodar ou compilar pelo código, siga
[as instruções do desktop](desktop/README.md). A API e os dados continuam necessários.

## Deploy (branch `deploy-marcos`): Render + Neon

Nesta branch, a API e a interface ficam no [Render](https://render.com) e o
PostgreSQL fica no [Neon](https://neon.com). Os serviços são criados pelo painel
do Render, conectados à branch `deploy-marcos`:

| Serviço | Tipo no Render | Configuração |
|---|---|---|
| API | Web Service, Docker | Root Directory `backend`, Dockerfile `./Dockerfile`, Health Check `/health`, variável `DATABASE_URL` |
| Interface | Static Site | Root Directory `frontend`, Build `npm ci && npm run build`, Publish `dist`, variável `NODE_VERSION=24`, Rewrite `/api/*` → `https://<api>.onrender.com/api/*` |

O navegador continua chamando `/api` na mesma origem da interface; a regra de
rewrite do Render encaminha a chamada para a API, sem exigir CORS. O cliente
desktop também pode usar a API publicada: `--api-url https://<api>.onrender.com`.

A API lê a conexão em `DATABASE_URL`, configurada só no painel do Render.
Use a string **sem pooling** do Neon (endereço sem `-pooler`): o pooler recusa o
`statement_timeout` que a API envia ao conectar. Quando `DATABASE_URL` está
definida, o container não roda a carga de `db/bootstrap.py`; no Compose, nada muda.

### Carga manual dos dados no Neon

Assim como na entrega original, os dados são baixados e carregados
manualmente, uma única vez, a partir de uma máquina local. O Render não baixa
nem trata arquivos. A string de conexão fica em um arquivo local ignorado pelo
Git (`.env.deploy`), nunca no repositório.

```bash
python db/baixar_dados.py
python db/prepare_data.py --aposentados dados/aposentados --carreiras dados/carreiras --saida output/tratado.csv
python db/recorte_deploy.py --entrada output/tratado.csv --saida output/recorte.csv
psql "$DATABASE_URL" -f db/schema.sql
python db/import_data.py --arquivo output/recorte.csv --database-url "$DATABASE_URL"
```

**Por que um recorte.** O plano gratuito do Neon permite 1 GB por projeto. A
base completa (11 competências, cerca de 12 milhões de linhas) ocuparia em
torno de 6 GB no PostgreSQL, pois uma competência de Carreiras/Cargos sozinha
(1,09 milhão de linhas) ocupa cerca de 530 MB com os índices de busca. O recorte
publicado tem 1.766.980 linhas (844 MB):

- Carreiras/Cargos de 07/2026, a competência mais recente, para todas as UFs;
- Carreiras/Cargos do RS em todas as competências (09/2025 a 07/2026), para
  manter a consulta mês a mês;
- Aposentados em todas as competências.

Buscas por outras UFs retornam apenas 07/2026. Para outro recorte, use
`--competencia-completa` e `--ufs-historico` em `db/recorte_deploy.py`.

## Documentação

- [API e exemplos](backend/README.md)
- [Execução e compilação do desktop](desktop/README.md)
- [Campos dos conjuntos públicos](docs/mapeamento-campos.md)
- [Plano de testes](docs/relatorio/plano-testes.md)
- [Relatório](docs/relatorio/relatorio-final.pdf)
- [Deploy no Render e Neon](docs/deploy/deploy-render-neon.pdf)


## Contribuições

Cada entrega é desenvolvida em uma branch. Use Conventional Commits, por
exemplo `feat(frontend): adiciona paginação`. Pedro revisa e integra as
alterações em `dev`. Uma branch pode reunir vários commits relacionados.
As tarefas de infraestrutura, banco/API, interfaces, testes, desktop e relatório
são mapeadas no Jira.
