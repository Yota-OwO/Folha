from interface.crud_base import CadastroCRUD


def validar_preco(valor):
    if valor < 0:
        return "O preço não pode ser negativo."
    return None


def validar_estoque(valor):
    if valor < 0:
        return "O estoque não pode ser negativo."
    return None


CAMPOS = [
    dict(col="nome", label="Produto", largura=40),
    dict(col="preco", label="Preço (R$)", tipo="float", largura=15,
         validar=validar_preco),
    dict(col="estoque", label="Estoque", tipo="int", largura=12,
         validar=validar_estoque),
]

SQL_RELATORIO = """
    SELECT codigo, nome, printf('%.2f', preco), estoque
    FROM produtos ORDER BY nome
"""

COLS_RELATORIO = ["Código", "Produto", "Preço (R$)", "Estoque"]


def janela_produtos(master):
    CadastroCRUD(master, "Cadastro de Produtos", "produtos", CAMPOS,
                 SQL_RELATORIO, COLS_RELATORIO)
