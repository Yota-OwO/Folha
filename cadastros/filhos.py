from infraestrutura.banco import atualizar_qtd_filhos
from interface.crud_base import CadastroCRUD

CAMPOS = [
    dict(col="codigo_funcionario", label="Funcionário", funcionario=True,
         tipo="int", largura=40),
    dict(col="nome", label="Nome", largura=40),
    dict(col="sexo", label="Sexo", valores=["Masculino", "Feminino"], largura=15),
]

SQL_RELATORIO = """
    SELECT fi.codigo, fi.codigo_funcionario, f.nome, fi.nome, fi.sexo
    FROM filhos fi
    JOIN funcionarios f ON f.codigo = fi.codigo_funcionario
    ORDER BY f.nome, fi.nome
"""

COLS_RELATORIO = ["Código", "Cód. Funcionário", "Funcionário", "Filho(a)", "Sexo"]


def janela_filhos(master):
    CadastroCRUD(master, "Cadastro de Filhos", "filhos", CAMPOS,
                 SQL_RELATORIO, COLS_RELATORIO, ao_alterar=atualizar_qtd_filhos)
