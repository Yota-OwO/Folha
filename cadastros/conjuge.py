from interface.crud_base import CadastroCRUD

CAMPOS = [
    dict(col="codigo_funcionario", label="Funcionário", funcionario=True,
         tipo="int", largura=40),
    dict(col="nome", label="Nome", largura=40),
    dict(col="sexo", label="Sexo", valores=["Masculino", "Feminino"], largura=15),
]

SQL_RELATORIO = """
    SELECT c.codigo, c.codigo_funcionario, f.nome, c.nome, c.sexo
    FROM conjuges c
    JOIN funcionarios f ON f.codigo = c.codigo_funcionario
    ORDER BY f.nome
"""

COLS_RELATORIO = ["Código", "Cód. Funcionário", "Funcionário", "Cônjuge", "Sexo"]


def janela_conjuge(master):
    CadastroCRUD(master, "Cadastro de Cônjuge", "conjuges", CAMPOS,
                 SQL_RELATORIO, COLS_RELATORIO)
