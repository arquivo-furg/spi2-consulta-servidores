# Modelo do banco de dados

## Escopo

Cada linha de `servidor` representa uma observação mensal de uma das fontes descritas no [mapeamento dos campos](./mapeamento-campos.md). O identificador interno aponta para o registro, enquanto arquivo e linha identificam a observação na fonte. A situação é derivada do conjunto de origem.

## Modelo conceitual

```mermaid
erDiagram
    CARGO ||--o{ SERVIDOR : classifica
    ORGAO ||--o{ SERVIDOR : vincula
    UF o|--o{ SERVIDOR : localiza

    SERVIDOR {
        bigint id PK
        text nome
        bigint cargo_id FK
        bigint orgao_id FK
        string uf_sigla FK "opcional"
        text origem
        text arquivo_origem
        bigint linha_origem
        date competencia
        numeric valor_liquido "opcional"
        text tipo_aposentadoria "opcional"
    }

    CARGO {
        bigint id PK
        text descricao
    }

    ORGAO {
        bigint id PK
        text nome
    }

    UF {
        string sigla PK
    }
```

## Estrutura lógica

### `servidor`

| Campo | Papel | Obrigatoriedade |
|---|---|---|
| `id` | Identificador interno do registro | Obrigatório |
| `nome` | Nome da pessoa | Obrigatório |
| `cargo_id` | Referência ao cargo | Obrigatório |
| `orgao_id` | Referência ao órgão | Obrigatório |
| `uf_sigla` | Referência à sigla da UF | Opcional |
| `origem` | Conjunto Carreiras/Cargos ou Aposentados | Obrigatório |
| `arquivo_origem`, `linha_origem` | Proveniência única da linha importada | Obrigatórios |
| `competencia` | Mês e ano do arquivo | Obrigatório |
| `valor_liquido` | Valor decimal conforme a fonte | Opcional |
| `tipo_aposentadoria` | Classificação da fonte Aposentados | Opcional |

### `cargo`

| Campo | Papel | Obrigatoriedade |
|---|---|---|
| `id` | Identificador interno do cargo | Obrigatório |
| `descricao` | Nome ou descrição do cargo | Obrigatório |

### `orgao`

| Campo | Papel | Obrigatoriedade |
|---|---|---|
| `id` | Identificador interno do órgão | Obrigatório |
| `nome` | Nome ou denominação do órgão | Obrigatório |

### `uf`

| Campo | Papel | Obrigatoriedade |
|---|---|---|
| `sigla` | Sigla da unidade federativa e chave da entidade | Obrigatório |

## Relacionamentos

- Cada servidor está relacionado a exatamente um cargo; um cargo pode estar relacionado a vários servidores.
- Cada servidor está relacionado a exatamente um órgão; um órgão pode estar relacionado a vários servidores.
- Cada servidor pode estar relacionado a nenhuma ou a uma UF; uma UF pode estar relacionada a vários servidores.
- A UF permanece ausente nos registros de Aposentados, pois o conjunto não fornece esse campo. O valor não será inferido de outros dados.

## Correspondência com as fontes

| Conjunto | `servidor.nome` | `cargo.descricao` | `orgao.nome` | `uf.sigla` |
|---|---|---|---|---|
| Aposentados | `Nome` | `Cargo` | `Nome do órgão` | Ausente |
| Carreiras/Cargos | `Nome` | `Descrição do Cargo/Emprego` | `Denominação do Órgão de atuação` | `UF da UPAG de vinculação` |
