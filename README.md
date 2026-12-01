# Sistema de Folha de Pagamento

## Estrutura

```text
Folha/
|-- principal.py
|-- infraestrutura/
|   |-- banco.py
|-- interface/
|   |-- crud_base.py
|-- cadastros/
|   |-- funcionario.py
|   |-- conjuge.py
|   |-- filhos.py
|   |-- produtos.py
|   |-- vendas.py
```

`principal.py` inicia a aplicação; `infraestrutura/banco.py` gerencia o banco de dados;
`interface/crud_base.py` reúne a interface comum de cadastro e relatórios; e os módulos
em `cadastros/` implementam os cadastros de funcionários, cônjuges e filhos.
Os módulos de produtos e vendas permitem manter o estoque e registrar cotações
com vários produtos.

## Como executar

No terminal, a partir desta pasta, execute:

```bash
py principal.py
```

O banco `folha.db` é criado na pasta atual na primeira execução. Ao iniciar, o
sistema também verifica as chaves estrangeiras de cônjuges e filhos; bancos
legados são migrados preservando os registros válidos. Se houver registros sem
funcionário correspondente ou mais de um cônjuge por funcionário, a inicialização
é interrompida com uma mensagem para corrigir esses dados antes da migração.

## Produtos e vendas

Cadastre produtos com preço e estoque pelo menu **Produtos**. Em **Cotações e
vendas**, selecione um funcionário e adicione um ou mais produtos para criar uma
cotação pendente. A cotação pode ser alterada enquanto estiver pendente. O estoque
é baixado somente ao concluir a venda; se ela for cancelada depois de concluída,
as quantidades são devolvidas. Produtos ligados a vendas não podem ser excluídos,
e vendas concluídas devem ser canceladas em vez de excluídas.

Não é possível excluir um funcionário com uma cotação pendente datada no mês
atual. Essa regra é aplicada pelo banco de dados. Vendas de outros períodos ou
com outro status preservam o histórico: se o funcionário for excluído, a venda
mantém o nome registrado e sua referência ao cadastro fica vazia.

Também não é possível excluir um funcionário enquanto houver filhos ou cônjuge
vinculados ao cadastro.
