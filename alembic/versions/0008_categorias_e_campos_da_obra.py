"""Categorias de material (RF06) e campos extras da obra (RF10): cliente, responsável e data de início.

Revision ID: 0008
Revises: 0007

Só acrescenta (tabela e colunas anuláveis): bancos com dados continuam como estão. O nome da categoria é único sem
diferenciar maiúsculas e minúsculas.
"""
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE TABLE IF NOT EXISTS categorias (
        id SERIAL PRIMARY KEY,
        nome VARCHAR(80) NOT NULL,
        criado_em TIMESTAMP NOT NULL DEFAULT now()
    )""")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_categorias_nome_lower ON categorias (lower(nome))")
    op.execute("ALTER TABLE materiais ADD COLUMN IF NOT EXISTS categoria_id INTEGER REFERENCES categorias (id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_materiais_categoria_id ON materiais (categoria_id)")
    op.execute("ALTER TABLE obras ADD COLUMN IF NOT EXISTS cliente VARCHAR(120)")
    op.execute("ALTER TABLE obras ADD COLUMN IF NOT EXISTS responsavel VARCHAR(120)")
    op.execute("ALTER TABLE obras ADD COLUMN IF NOT EXISTS data_inicio TIMESTAMP")


def downgrade() -> None:
    op.execute("ALTER TABLE obras DROP COLUMN IF EXISTS data_inicio")
    op.execute("ALTER TABLE obras DROP COLUMN IF EXISTS responsavel")
    op.execute("ALTER TABLE obras DROP COLUMN IF EXISTS cliente")
    op.execute("DROP INDEX IF EXISTS ix_materiais_categoria_id")
    op.execute("ALTER TABLE materiais DROP COLUMN IF EXISTS categoria_id")
    op.execute("DROP TABLE IF EXISTS categorias")
