import sqlite3

ARQUIVO_BANCO = "folha.db"


def conectar():
    """Abre uma conexão com o banco, com chaves estrangeiras ativadas."""
    con = sqlite3.connect(ARQUIVO_BANCO)
    con.execute("PRAGMA foreign_keys = ON")
    if con.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        con.close()
        raise sqlite3.DatabaseError("Não foi possível ativar as chaves estrangeiras.")
    return con


DDL_FUNCIONARIOS = """
    CREATE TABLE IF NOT EXISTS funcionarios (
        codigo      INTEGER PRIMARY KEY AUTOINCREMENT,
        nome        TEXT NOT NULL,
        cpf         TEXT NOT NULL UNIQUE,
        logradouro  TEXT NOT NULL,
        numero      TEXT NOT NULL,
        bairro      TEXT NOT NULL,
        cidade      TEXT NOT NULL,
        uf          TEXT NOT NULL,
        cep         TEXT NOT NULL,
        sexo        TEXT NOT NULL,
        salario     REAL NOT NULL,
        qtd_filhos  INTEGER NOT NULL DEFAULT 0
    )
"""

DDL_CONJUGES = """
    CREATE TABLE conjuges_nova (
        codigo              INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_funcionario  INTEGER NOT NULL UNIQUE
                            REFERENCES funcionarios(codigo) ON DELETE CASCADE,
        nome                TEXT NOT NULL,
        sexo                TEXT NOT NULL
    )
"""

DDL_FILHOS = """
    CREATE TABLE filhos_nova (
        codigo              INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_funcionario  INTEGER NOT NULL
                            REFERENCES funcionarios(codigo) ON DELETE CASCADE,
        nome                TEXT NOT NULL,
        sexo                TEXT NOT NULL
    )
"""

DDL_PRODUTOS = """
    CREATE TABLE IF NOT EXISTS produtos (
        codigo      INTEGER PRIMARY KEY AUTOINCREMENT,
        nome        TEXT NOT NULL UNIQUE,
        preco       REAL NOT NULL CHECK (preco >= 0),
        estoque     INTEGER NOT NULL DEFAULT 0 CHECK (estoque >= 0)
    )
"""

DDL_VENDAS = """
    CREATE TABLE IF NOT EXISTS vendas (
        codigo              INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_funcionario  INTEGER
                            REFERENCES funcionarios(codigo) ON DELETE SET NULL,
        nome_funcionario    TEXT NOT NULL,
        data_cotacao        TEXT NOT NULL DEFAULT (date('now', 'localtime'))
                            CHECK (
                                date(data_cotacao) IS NOT NULL
                                AND date(data_cotacao) = data_cotacao
                            ),
        status              TEXT NOT NULL DEFAULT 'Pendente'
                            CHECK (status IN ('Pendente', 'Concluída', 'Cancelada'))
    )
"""

DDL_ITENS_VENDA = """
    CREATE TABLE IF NOT EXISTS itens_venda (
        codigo          INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_venda    INTEGER NOT NULL
                        REFERENCES vendas(codigo) ON DELETE CASCADE,
        codigo_produto  INTEGER NOT NULL
                        REFERENCES produtos(codigo) ON DELETE RESTRICT,
        quantidade      INTEGER NOT NULL CHECK (quantidade > 0),
        preco_unitario  REAL NOT NULL CHECK (preco_unitario >= 0),
        UNIQUE (codigo_venda, codigo_produto)
    )
"""


def _tem_chave_estrangeira(con, tabela):
    return any(
        chave[2] == "funcionarios"
        and chave[3] == "codigo_funcionario"
        and chave[4] == "codigo"
        and chave[6].upper() == "CASCADE"
        for chave in con.execute(f"PRAGMA foreign_key_list({tabela})")
    )


def _tem_unicidade(con, tabela, coluna):
    for indice in con.execute(f"PRAGMA index_list({tabela})"):
        if indice[2] and [
            item[2] for item in con.execute(f"PRAGMA index_info({indice[1]})")
        ] == [coluna]:
            return True
    return False


def _migrar_tabela_relacionada(con, tabela, ddl, exige_unicidade=False):
    if _tem_chave_estrangeira(con, tabela) and (
        not exige_unicidade or _tem_unicidade(con, tabela, "codigo_funcionario")
    ):
        return

    orfao = con.execute(
        f"""SELECT 1 FROM {tabela} AS dependente
            LEFT JOIN funcionarios AS funcionario
                ON funcionario.codigo = dependente.codigo_funcionario
            WHERE funcionario.codigo IS NULL LIMIT 1"""
    ).fetchone()
    if orfao:
        raise sqlite3.IntegrityError(
            f"A tabela {tabela} contém registros sem funcionário correspondente; "
            "corrija-os antes de aplicar a integridade relacional."
        )

    if exige_unicidade:
        duplicado = con.execute(
            f"""SELECT codigo_funcionario FROM {tabela}
                GROUP BY codigo_funcionario HAVING COUNT(*) > 1 LIMIT 1"""
        ).fetchone()
        if duplicado:
            raise sqlite3.IntegrityError(
                "Há mais de um cônjuge para o mesmo funcionário; "
                "corrija os registros antes de aplicar a integridade relacional."
            )

    nova_tabela = f"{tabela}_nova"
    con.execute(ddl)
    con.execute(
        f"""INSERT INTO {nova_tabela} (codigo, codigo_funcionario, nome, sexo)
            SELECT codigo, codigo_funcionario, nome, sexo FROM {tabela}"""
    )
    con.execute(f"DROP TABLE {tabela}")
    con.execute(f"ALTER TABLE {nova_tabela} RENAME TO {tabela}")


def criar_tabelas():
    con = conectar()
    try:
        con.execute(DDL_FUNCIONARIOS)
        con.execute("""
            CREATE TABLE IF NOT EXISTS conjuges (
                codigo              INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_funcionario  INTEGER NOT NULL UNIQUE
                                    REFERENCES funcionarios(codigo) ON DELETE CASCADE,
                nome                TEXT NOT NULL,
                sexo                TEXT NOT NULL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS filhos (
                codigo              INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo_funcionario  INTEGER NOT NULL
                                    REFERENCES funcionarios(codigo) ON DELETE CASCADE,
                nome                TEXT NOT NULL,
                sexo                TEXT NOT NULL
            )
        """)
        con.execute(DDL_PRODUTOS)
        con.execute(DDL_VENDAS)
        con.execute(DDL_ITENS_VENDA)
        con.commit()

        con.execute("BEGIN")
        _migrar_tabela_relacionada(
            con, "conjuges", DDL_CONJUGES, exige_unicidade=True
        )
        _migrar_tabela_relacionada(con, "filhos", DDL_FILHOS)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS impedir_funcionario_com_dependentes
            BEFORE DELETE ON funcionarios
            WHEN EXISTS (
                SELECT 1 FROM conjuges
                WHERE codigo_funcionario = OLD.codigo
            ) OR EXISTS (
                SELECT 1 FROM filhos
                WHERE codigo_funcionario = OLD.codigo
            )
            BEGIN
                SELECT RAISE(ABORT, 'funcionario_com_dependentes');
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS impedir_funcionario_com_venda_pendente
            BEFORE DELETE ON funcionarios
            WHEN EXISTS (
                SELECT 1
                FROM vendas
                WHERE vendas.codigo_funcionario = OLD.codigo
                  AND vendas.status = 'Pendente'
                  AND strftime('%Y-%m', vendas.data_cotacao) =
                      strftime('%Y-%m', 'now', 'localtime')
            )
            BEGIN
                SELECT RAISE(ABORT, 'venda_pendente_mes_atual');
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS conferir_estoque_ao_concluir_venda
            BEFORE UPDATE OF status ON vendas
            WHEN NEW.status = 'Concluída' AND OLD.status <> 'Concluída'
            BEGIN
                SELECT RAISE(ABORT, 'venda_sem_itens')
                WHERE NOT EXISTS (
                    SELECT 1 FROM itens_venda
                    WHERE codigo_venda = OLD.codigo
                );
                SELECT RAISE(ABORT, 'estoque_insuficiente')
                WHERE EXISTS (
                    SELECT 1
                    FROM itens_venda
                    JOIN produtos ON produtos.codigo = itens_venda.codigo_produto
                    WHERE itens_venda.codigo_venda = OLD.codigo
                      AND produtos.estoque < itens_venda.quantidade
                );
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS baixar_estoque_ao_concluir_venda
            AFTER UPDATE OF status ON vendas
            WHEN NEW.status = 'Concluída' AND OLD.status <> 'Concluída'
            BEGIN
                UPDATE produtos
                SET estoque = estoque - (
                    SELECT itens_venda.quantidade
                    FROM itens_venda
                    WHERE itens_venda.codigo_venda = NEW.codigo
                      AND itens_venda.codigo_produto = produtos.codigo
                )
                WHERE codigo IN (
                    SELECT codigo_produto FROM itens_venda
                    WHERE codigo_venda = NEW.codigo
                );
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS devolver_estoque_ao_cancelar_venda
            AFTER UPDATE OF status ON vendas
            WHEN OLD.status = 'Concluída' AND NEW.status <> 'Concluída'
            BEGIN
                UPDATE produtos
                SET estoque = estoque + (
                    SELECT itens_venda.quantidade
                    FROM itens_venda
                    WHERE itens_venda.codigo_venda = NEW.codigo
                      AND itens_venda.codigo_produto = produtos.codigo
                )
                WHERE codigo IN (
                    SELECT codigo_produto FROM itens_venda
                    WHERE codigo_venda = NEW.codigo
                );
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS impedir_alteracao_item_venda_concluida
            BEFORE UPDATE ON itens_venda
            WHEN EXISTS (
                SELECT 1 FROM vendas
                WHERE vendas.codigo = OLD.codigo_venda
                  AND vendas.status = 'Concluída'
            )
            BEGIN
                SELECT RAISE(ABORT, 'venda_concluida_itens_imutaveis');
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS impedir_exclusao_item_venda_concluida
            BEFORE DELETE ON itens_venda
            WHEN EXISTS (
                SELECT 1 FROM vendas
                WHERE vendas.codigo = OLD.codigo_venda
                  AND vendas.status = 'Concluída'
            )
            BEGIN
                SELECT RAISE(ABORT, 'venda_concluida_itens_imutaveis');
            END
        """)
        con.execute("""
            CREATE TRIGGER IF NOT EXISTS impedir_exclusao_venda_concluida
            BEFORE DELETE ON vendas
            WHEN OLD.status = 'Concluída'
            BEGIN
                SELECT RAISE(ABORT, 'venda_concluida_cancele_antes');
            END
        """)
        violacoes = con.execute("PRAGMA foreign_key_check").fetchall()
        if violacoes:
            raise sqlite3.IntegrityError(
                f"Foram encontradas violações de chave estrangeira: {violacoes}"
            )
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def atualizar_qtd_filhos():
    """Recalcula a quantidade de filhos de cada funcionário."""
    con = conectar()
    con.execute("""
        UPDATE funcionarios
        SET qtd_filhos = (SELECT COUNT(*) FROM filhos
                          WHERE filhos.codigo_funcionario = funcionarios.codigo)
    """)
    con.commit()
    con.close()
