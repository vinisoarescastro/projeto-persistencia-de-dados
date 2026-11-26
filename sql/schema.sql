-- Estrutura do banco "vacinacao" (PostgreSQL); é criada automaticamente pela aplicação (db.create_all), este arquivo serve de referência.
-- Colunas/tabelas marcadas com [ADEQUAÇÃO] não existem no MER original e estão justificadas no readme.md.

CREATE TABLE alergias (
    id   SERIAL PRIMARY KEY,
    nome VARCHAR(40) NOT NULL UNIQUE
);

CREATE TABLE vacinas (
    id            SERIAL PRIMARY KEY,
    titulo        VARCHAR(60)  NOT NULL,
    descricao     VARCHAR(200),
    doses         INTEGER      NOT NULL CHECK (doses >= 1),
    periodicidade INTEGER CHECK (periodicidade IS NULL OR periodicidade BETWEEN 1 AND 4), -- 1 dia, 2 semanas, 3 meses, 4 anos
    intervalo     INTEGER CHECK (intervalo IS NULL OR intervalo >= 1)
);

CREATE TABLE usuarios (
    id              SERIAL PRIMARY KEY,
    nome            VARCHAR(60) NOT NULL,
    data_nascimento DATE        NOT NULL,
    sexo            CHAR(1)     NOT NULL CHECK (sexo IN ('M', 'F')),
    logradouro      VARCHAR(60),
    numero          NUMERIC(10, 0),
    setor           VARCHAR(40),
    cidade          VARCHAR(40),
    uf              CHAR(2)
);

-- [ADEQUAÇÃO] Tabela associativa do relacionamento N:N entre usuários e alergias
CREATE TABLE usuario_alergia (
    usuario_id INTEGER REFERENCES usuarios (id) ON DELETE CASCADE,
    alergia_id INTEGER REFERENCES alergias (id) ON DELETE RESTRICT,
    PRIMARY KEY (usuario_id, alergia_id)
);

-- [ADEQUAÇÃO - Item 7] Alergias que contraindicam cada vacina
CREATE TABLE vacina_alergia (
    vacina_id  INTEGER REFERENCES vacinas (id) ON DELETE CASCADE,
    alergia_id INTEGER REFERENCES alergias (id) ON DELETE RESTRICT,
    PRIMARY KEY (vacina_id, alergia_id)
);

CREATE TABLE agendas (
    id                         SERIAL PRIMARY KEY,
    data                       DATE        NOT NULL,
    hora                       TIME        NOT NULL,
    situacao                   VARCHAR(10) NOT NULL CHECK (situacao IN ('AGENDADO', 'REALIZADO', 'CANCELADO')),
    data_situacao              DATE,
    observacoes                VARCHAR(200),
    usuario_id                 INTEGER     NOT NULL REFERENCES usuarios (id) ON DELETE RESTRICT, -- [ADEQUAÇÃO] FK do relacionamento 1:N
    vacina_id                  INTEGER     NOT NULL REFERENCES vacinas (id) ON DELETE RESTRICT,  -- [ADEQUAÇÃO] FK do relacionamento 1:N
    dose                       INTEGER     NOT NULL CHECK (dose >= 1),                           -- [ADEQUAÇÃO] número da dose (Item 6)
    grupo                      VARCHAR(36) NOT NULL,                                             -- [ADEQUAÇÃO] liga as doses de um mesmo agendamento
    contraindicacao_confirmada BOOLEAN     NOT NULL DEFAULT FALSE,                               -- [ADEQUAÇÃO - Item 7]
    CONSTRAINT ck_agendas_data_situacao CHECK (
        (situacao = 'AGENDADO' AND data_situacao IS NULL) OR (situacao <> 'AGENDADO' AND data_situacao IS NOT NULL))
);

CREATE INDEX ix_agendas_data ON agendas (data);
CREATE INDEX ix_agendas_grupo ON agendas (grupo);
CREATE INDEX ix_agendas_usuario_id ON agendas (usuario_id);
CREATE INDEX ix_agendas_vacina_id ON agendas (vacina_id);
