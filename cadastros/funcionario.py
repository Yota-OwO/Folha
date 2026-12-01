import re

from interface.crud_base import CadastroCRUD

UFS = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG",
       "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"]


def somente_digitos(texto):
    return re.sub(r"\D", "", texto)


def validar_cpf(cpf):
    if len(cpf) != 11:
        return "O CPF deve ter 11 dígitos."
    return None


def validar_salario(valor):
    if valor < 0:
        return "O salário não pode ser negativo."
    return None


CAMPOS = [
    dict(col="nome", label="Nome", largura=40),
    dict(col="cpf", label="CPF (só números)", largura=15,
         transformar=somente_digitos, validar=validar_cpf),
    dict(col="logradouro", label="Logradouro", largura=40, na_lista=False),
    dict(col="numero", label="Número", largura=8, na_lista=False),
    dict(col="bairro", label="Bairro", largura=25, na_lista=False),
    dict(col="cidade", label="Cidade", largura=25),
    dict(col="uf", label="UF", valores=UFS, largura=5, na_lista=False),
    dict(col="cep", label="CEP", largura=12, transformar=somente_digitos, na_lista=False),
    dict(col="sexo", label="Sexo", valores=["Masculino", "Feminino"], largura=15),
    dict(col="salario", label="Salário (R$)", tipo="float", largura=15,
         validar=validar_salario),
    dict(col="qtd_filhos", label="Qtd. de filhos", tipo="int", largura=8,
         somente_leitura=True),
]

SQL_RELATORIO = """
    SELECT codigo, nome, cpf,
           logradouro || ', ' || numero || ' - ' || bairro || ', ' ||
           cidade || '/' || uf || ' - CEP ' || cep,
           sexo, printf('%.2f', salario), qtd_filhos
    FROM funcionarios ORDER BY nome
"""

COLS_RELATORIO = ["Código", "Nome", "CPF", "Endereço completo", "Sexo", "Salário (R$)", "Filhos"]


def rodape(linhas):
    total = sum(float(l[5]) for l in linhas)
    return f"Soma dos salários: R$ {total:,.2f}"


def janela_funcionario(master):
    CadastroCRUD(master, "Cadastro de Funcionário", "funcionarios", CAMPOS,
                 SQL_RELATORIO, COLS_RELATORIO, rodape=rodape)
