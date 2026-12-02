CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- GiST apoia a similaridade por nome e a ordenação por distância (<->).
CREATE INDEX IF NOT EXISTS idx_servidor_nome_trgm
    ON servidor USING gist (nome gist_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_cargo_descricao_trgm
    ON cargo USING gin (descricao gin_trgm_ops);

CREATE INDEX IF NOT EXISTS idx_orgao_nome_trgm
    ON orgao USING gin (nome gin_trgm_ops);

-- Índices das referências usadas nos filtros e JOINs da consulta.
CREATE INDEX IF NOT EXISTS idx_servidor_cargo_id
    ON servidor (cargo_id);

CREATE INDEX IF NOT EXISTS idx_servidor_orgao_id
    ON servidor (orgao_id);

CREATE INDEX IF NOT EXISTS idx_servidor_uf_sigla
    ON servidor (uf_sigla);

CREATE INDEX IF NOT EXISTS idx_servidor_nome_exato_ci ON servidor (lower(nome), id);
CREATE INDEX IF NOT EXISTS idx_cargo_descricao_exata_ci ON cargo (lower(descricao));
CREATE INDEX IF NOT EXISTS idx_orgao_nome_exato_ci ON orgao (lower(nome));
CREATE UNIQUE INDEX IF NOT EXISTS idx_servidor_linha_origem
    ON servidor (origem, arquivo_origem, linha_origem);
CREATE INDEX IF NOT EXISTS idx_servidor_competencia_id ON servidor (competencia DESC, id);
CREATE INDEX IF NOT EXISTS idx_servidor_origem_competencia ON servidor (origem, competencia);
