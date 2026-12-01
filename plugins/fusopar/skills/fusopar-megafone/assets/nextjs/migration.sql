-- Botão de megafone (skill fusopar-megafone): a pessoa reporta um erro do
-- sistema ou sugere uma melhoria, e o pedido vira um chamado (BUG ou MELHORIA) no
-- Help-Desk da TI, em nome dela.
--
-- O sistema guarda cada pedido aqui ANTES de mandar ao Help-Desk: se o
-- Help-Desk estiver fora do ar (ou a integração ainda não estiver ligada), o
-- pedido não se perde e é reenviado depois (enviado_em nulo = pendente).
--
-- tipo: ERRO (algo errado no sistema) ou MELHORIA (sugestão).
-- pagina: caminho da tela de onde a pessoa abriu (ex.: /painel/estoque).
-- usuario_oid: id fixo da pessoa no Entra (session.user.oid).
-- numero_helpdesk: número que o Help-Desk devolveu (ex.: BUG-42, MLH-42).
-- github_*: a issue no GitHub do próprio sistema, independente do Help-Desk
-- (github_enviado_em nulo = pendente para o GitHub).
--
-- ADAPTAR: se o projeto usa schema próprio, troque chamados_ti por
-- <schema>.chamados_ti (e @@schema no modelo do Prisma).
-- Aditiva e idempotente.

CREATE TABLE IF NOT EXISTS chamados_ti (
  id               SERIAL PRIMARY KEY,
  tipo             TEXT NOT NULL,
  texto            TEXT NOT NULL,
  pagina           TEXT,
  usuario_oid      TEXT NOT NULL,
  email            TEXT,
  nome             TEXT NOT NULL,
  created_at       TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  enviado_em       TIMESTAMP(3),
  numero_helpdesk  TEXT,
  tentativas       INTEGER NOT NULL DEFAULT 0,
  ultimo_erro      TEXT,
  CONSTRAINT chamados_ti_tipo_check CHECK (tipo IN ('ERRO', 'MELHORIA')),
  CONSTRAINT chamados_ti_texto_check CHECK (char_length(texto) BETWEEN 10 AND 3000)
);

CREATE INDEX IF NOT EXISTS chamados_ti_oid_idx ON chamados_ti (usuario_oid, created_at);
CREATE INDEX IF NOT EXISTS chamados_ti_pendentes_idx ON chamados_ti (enviado_em) WHERE enviado_em IS NULL;

-- Issue no GitHub (skill 0.5.3). Em ALTER para servir também a quem já tinha
-- a tabela da versão anterior; os pedidos antigos sobem quando ligar.
ALTER TABLE chamados_ti ADD COLUMN IF NOT EXISTS github_issue       INTEGER;
ALTER TABLE chamados_ti ADD COLUMN IF NOT EXISTS github_enviado_em  TIMESTAMP(3);
ALTER TABLE chamados_ti ADD COLUMN IF NOT EXISTS github_tentativas  INTEGER NOT NULL DEFAULT 0;
ALTER TABLE chamados_ti ADD COLUMN IF NOT EXISTS github_ultimo_erro TEXT;

CREATE INDEX IF NOT EXISTS chamados_ti_github_pendentes_idx
  ON chamados_ti (github_enviado_em) WHERE github_enviado_em IS NULL;
