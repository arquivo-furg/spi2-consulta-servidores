CREATE TABLE cargo (
    id BIGINT PRIMARY KEY,
    descricao TEXT NOT NULL
);

CREATE TABLE orgao (
    id BIGINT PRIMARY KEY,
    nome TEXT NOT NULL
);

CREATE TABLE uf (
    sigla VARCHAR(2) PRIMARY KEY
);

-- Cargo e órgão ficam em tabelas próprias para não repetir seus textos em cada servidor.
-- uf_sigla aceita NULL porque a fonte de aposentados não informa esse campo.
CREATE TABLE servidor (
    id BIGINT PRIMARY KEY,
    nome TEXT NOT NULL,
    cargo_id BIGINT NOT NULL REFERENCES cargo (id),
    orgao_id BIGINT NOT NULL REFERENCES orgao (id),
    uf_sigla VARCHAR(2) REFERENCES uf (sigla),
    origem TEXT NOT NULL CHECK (origem IN ('carreiras', 'aposentados')),
    arquivo_origem TEXT NOT NULL,
    linha_origem BIGINT NOT NULL CHECK (linha_origem > 0),
    competencia DATE NOT NULL,
    valor_liquido NUMERIC(18, 2),
    tipo_aposentadoria TEXT,
    CHECK (origem <> 'aposentados' OR uf_sigla IS NULL),
    CHECK (origem <> 'carreiras' OR tipo_aposentadoria IS NULL)
);
