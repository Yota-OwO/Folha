import sqlite3
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from infraestrutura.banco import conectar
from interface.crud_base import mensagem_integridade


class CadastroVendas(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Cotações e Vendas")
        self.geometry("900x700")
        self.minsize(760, 580)
        self.codigo_selecionado = None
        self.status_selecionado = None
        self.funcionarios = {}
        self.produtos = {}
        self.itens = {}

        formulario = ttk.LabelFrame(self, text="Cotação", padding=10)
        formulario.pack(fill="x", padx=10, pady=(10, 5))

        ttk.Label(formulario, text="Funcionário").grid(row=0, column=0, sticky="w")
        self.var_funcionario = tk.StringVar()
        self.combo_funcionario = ttk.Combobox(
            formulario, textvariable=self.var_funcionario, state="readonly", width=42,
            postcommand=self.recarregar_opcoes,
        )
        self.combo_funcionario.grid(row=0, column=1, sticky="w", padx=5, pady=3)

        ttk.Label(formulario, text="Data da cotação (AAAA-MM-DD)").grid(
            row=1, column=0, sticky="w"
        )
        self.var_data = tk.StringVar(value=date.today().isoformat())
        ttk.Entry(formulario, textvariable=self.var_data, width=20).grid(
            row=1, column=1, sticky="w", padx=5, pady=3
        )

        ttk.Label(formulario, text="Produto").grid(row=2, column=0, sticky="w")
        self.var_produto = tk.StringVar()
        self.combo_produto = ttk.Combobox(
            formulario, textvariable=self.var_produto, state="readonly", width=55,
            postcommand=self.recarregar_opcoes,
        )
        self.combo_produto.grid(row=2, column=1, sticky="w", padx=5, pady=3)

        ttk.Label(formulario, text="Quantidade").grid(row=3, column=0, sticky="w")
        self.var_quantidade = tk.StringVar(value="1")
        ttk.Entry(formulario, textvariable=self.var_quantidade, width=10).grid(
            row=3, column=1, sticky="w", padx=5, pady=3
        )
        ttk.Button(formulario, text="Adicionar produto", command=self.adicionar_item).grid(
            row=3, column=2, padx=5, pady=3
        )

        self.tree_itens = ttk.Treeview(
            formulario,
            columns=("produto", "quantidade", "preco", "subtotal"),
            show="headings",
            height=5,
        )
        for coluna, titulo, largura in (
            ("produto", "Produto", 300),
            ("quantidade", "Quantidade", 90),
            ("preco", "Preço unitário (R$)", 130),
            ("subtotal", "Subtotal (R$)", 130),
        ):
            self.tree_itens.heading(coluna, text=titulo)
            self.tree_itens.column(coluna, width=largura)
        self.tree_itens.grid(row=4, column=0, columnspan=3, sticky="nsew", pady=8)
        formulario.columnconfigure(1, weight=1)
        formulario.rowconfigure(4, weight=1)

        botoes_cotacao = ttk.Frame(formulario)
        botoes_cotacao.grid(row=5, column=0, columnspan=3, sticky="w")
        ttk.Button(botoes_cotacao, text="Remover produto", command=self.remover_item).pack(
            side="left", padx=2
        )
        ttk.Button(botoes_cotacao, text="Salvar cotação", command=self.salvar_cotacao).pack(
            side="left", padx=2
        )
        ttk.Button(botoes_cotacao, text="Nova cotação", command=self.nova_cotacao).pack(
            side="left", padx=2
        )

        quadro_vendas = ttk.LabelFrame(self, text="Vendas registradas", padding=10)
        quadro_vendas.pack(fill="both", expand=True, padx=10, pady=5)
        self.tree_vendas = ttk.Treeview(
            quadro_vendas,
            columns=("data", "funcionario", "status", "total"),
            show="headings",
            height=8,
        )
        for coluna, titulo, largura in (
            ("data", "Data", 110),
            ("funcionario", "Funcionário", 260),
            ("status", "Status", 120),
            ("total", "Total (R$)", 120),
        ):
            self.tree_vendas.heading(coluna, text=titulo)
            self.tree_vendas.column(coluna, width=largura)
        self.tree_vendas.pack(fill="both", expand=True)
        self.tree_vendas.bind("<<TreeviewSelect>>", self.selecionar_venda)

        botoes_venda = ttk.Frame(self, padding=10)
        botoes_venda.pack(fill="x")
        ttk.Button(botoes_venda, text="Concluir", command=self.concluir_venda).pack(
            side="left", padx=2
        )
        ttk.Button(botoes_venda, text="Cancelar", command=self.cancelar_venda).pack(
            side="left", padx=2
        )
        ttk.Button(botoes_venda, text="Excluir cotação", command=self.excluir_venda).pack(
            side="left", padx=2
        )
        ttk.Button(botoes_venda, text="Fechar", command=self.destroy).pack(
            side="right", padx=2
        )

        self.recarregar_opcoes()
        self.recarregar_vendas()

    def recarregar_opcoes(self):
        con = conectar()
        try:
            funcionarios = con.execute(
                "SELECT codigo, nome FROM funcionarios ORDER BY nome"
            ).fetchall()
            produtos = con.execute(
                "SELECT codigo, nome, preco, estoque FROM produtos ORDER BY nome"
            ).fetchall()
        finally:
            con.close()

        self.funcionarios = {
            f"{codigo} - {nome}": codigo for codigo, nome in funcionarios
        }
        self.combo_funcionario["values"] = list(self.funcionarios)
        self.produtos = {
            f"{codigo} - {nome} (R$ {preco:.2f}; estoque: {estoque})": {
                "codigo": codigo,
                "nome": nome,
                "preco": preco,
                "estoque": estoque,
            }
            for codigo, nome, preco, estoque in produtos
        }
        self.combo_produto["values"] = list(self.produtos)

    def adicionar_item(self):
        produto = self.produtos.get(self.var_produto.get())
        if produto is None:
            messagebox.showwarning("Atenção", "Selecione um produto.", parent=self)
            return
        try:
            quantidade = int(self.var_quantidade.get().strip())
        except ValueError:
            messagebox.showwarning(
                "Atenção", "Informe uma quantidade inteira válida.", parent=self
            )
            return
        if quantidade <= 0:
            messagebox.showwarning(
                "Atenção", "A quantidade deve ser maior que zero.", parent=self
            )
            return

        codigo = produto["codigo"]
        if codigo in self.itens:
            self.itens[codigo]["quantidade"] += quantidade
        else:
            self.itens[codigo] = {
                **produto,
                "quantidade": quantidade,
            }
        self.atualizar_lista_itens()

    def atualizar_lista_itens(self):
        self.tree_itens.delete(*self.tree_itens.get_children())
        for codigo, item in self.itens.items():
            subtotal = item["quantidade"] * item["preco"]
            self.tree_itens.insert(
                "",
                "end",
                iid=str(codigo),
                values=(
                    item["nome"],
                    item["quantidade"],
                    f"{item['preco']:.2f}",
                    f"{subtotal:.2f}",
                ),
            )

    def remover_item(self):
        selecao = self.tree_itens.selection()
        if not selecao:
            messagebox.showwarning(
                "Atenção", "Selecione um produto da cotação.", parent=self
            )
            return
        self.itens.pop(int(selecao[0]), None)
        self.atualizar_lista_itens()

    def nova_cotacao(self):
        self.tree_vendas.selection_remove(self.tree_vendas.selection())
        self.codigo_selecionado = None
        self.status_selecionado = None
        self.var_funcionario.set("")
        self.var_data.set(date.today().isoformat())
        self.itens.clear()
        self.atualizar_lista_itens()

    def selecionar_venda(self, evento=None):
        grade = self.tree_vendas if evento is None else evento.widget
        selecao = grade.selection()
        if not selecao:
            return
        codigo = int(selecao[0])
        con = conectar()
        try:
            venda = con.execute(
                """SELECT codigo_funcionario, data_cotacao, status
                   FROM vendas WHERE codigo = ?""",
                (codigo,),
            ).fetchone()
            itens = con.execute(
                """SELECT i.codigo_produto, p.nome, i.quantidade, i.preco_unitario,
                          p.estoque
                   FROM itens_venda i
                   JOIN produtos p ON p.codigo = i.codigo_produto
                   WHERE i.codigo_venda = ? ORDER BY p.nome""",
                (codigo,),
            ).fetchall()
        finally:
            con.close()
        if venda is None:
            self.nova_cotacao()
            self.recarregar_vendas()
            return

        self.codigo_selecionado = codigo
        codigo_funcionario, data_cotacao, self.status_selecionado = venda
        self.var_data.set(data_cotacao)
        self.var_funcionario.set(
            next(
                (
                    rotulo
                    for rotulo, id_funcionario in self.funcionarios.items()
                    if id_funcionario == codigo_funcionario
                ),
                "",
            )
        )
        self.itens = {
            codigo_produto: {
                "codigo": codigo_produto,
                "nome": nome,
                "quantidade": quantidade,
                "preco": preco,
                "estoque": estoque,
            }
            for codigo_produto, nome, quantidade, preco, estoque in itens
        }
        self.atualizar_lista_itens()

    def salvar_cotacao(self):
        if self.codigo_selecionado is not None and self.status_selecionado != "Pendente":
            messagebox.showwarning(
                "Atenção", "Somente cotações pendentes podem ser alteradas.", parent=self
            )
            return
        codigo_funcionario = self.funcionarios.get(self.var_funcionario.get())
        if codigo_funcionario is None:
            messagebox.showwarning("Atenção", "Selecione um funcionário.", parent=self)
            return
        texto_data = self.var_data.get().strip()
        try:
            data_cotacao = date.fromisoformat(texto_data).isoformat()
        except ValueError:
            messagebox.showwarning(
                "Atenção", "Informe uma data válida no formato AAAA-MM-DD.", parent=self
            )
            return
        if data_cotacao != texto_data:
            messagebox.showwarning(
                "Atenção", "Informe a data no formato AAAA-MM-DD.", parent=self
            )
            return
        if not self.itens:
            messagebox.showwarning(
                "Atenção", "Adicione pelo menos um produto à cotação.", parent=self
            )
            return

        con = conectar()
        try:
            funcionario = con.execute(
                "SELECT nome FROM funcionarios WHERE codigo = ?",
                (codigo_funcionario,),
            ).fetchone()
            if funcionario is None:
                messagebox.showerror(
                    "Erro", "O funcionário selecionado não existe mais.", parent=self
                )
                return

            if self.codigo_selecionado is None:
                cur = con.execute(
                    """INSERT INTO vendas
                       (codigo_funcionario, nome_funcionario, data_cotacao)
                       VALUES (?, ?, ?)""",
                    (codigo_funcionario, funcionario[0], data_cotacao),
                )
                codigo_venda = cur.lastrowid
            else:
                cur = con.execute(
                    """UPDATE vendas
                       SET codigo_funcionario = ?, nome_funcionario = ?, data_cotacao = ?
                       WHERE codigo = ? AND status = 'Pendente'""",
                    (
                        codigo_funcionario,
                        funcionario[0],
                        data_cotacao,
                        self.codigo_selecionado,
                    ),
                )
                if cur.rowcount == 0:
                    con.rollback()
                    messagebox.showwarning(
                        "Atenção", "A cotação não existe mais ou não está pendente.",
                        parent=self,
                    )
                    self.nova_cotacao()
                    self.recarregar_vendas()
                    return
                codigo_venda = self.codigo_selecionado
                con.execute(
                    "DELETE FROM itens_venda WHERE codigo_venda = ?", (codigo_venda,)
                )

            con.executemany(
                """INSERT INTO itens_venda
                   (codigo_venda, codigo_produto, quantidade, preco_unitario)
                   VALUES (?, ?, ?, ?)""",
                [
                    (codigo_venda, item["codigo"], item["quantidade"], item["preco"])
                    for item in self.itens.values()
                ],
            )
            con.commit()
        except sqlite3.IntegrityError as erro:
            con.rollback()
            messagebox.showerror("Erro", mensagem_integridade(erro), parent=self)
            return
        finally:
            con.close()

        messagebox.showinfo("Sucesso", "Cotação salva com sucesso.", parent=self)
        self.nova_cotacao()
        self.recarregar_opcoes()
        self.recarregar_vendas()

    def recarregar_vendas(self):
        self.tree_vendas.delete(*self.tree_vendas.get_children())
        con = conectar()
        try:
            vendas = con.execute(
                """SELECT v.codigo, v.data_cotacao, v.nome_funcionario, v.status,
                          COALESCE(SUM(i.quantidade * i.preco_unitario), 0)
                   FROM vendas v
                   LEFT JOIN itens_venda i ON i.codigo_venda = v.codigo
                   GROUP BY v.codigo
                   ORDER BY v.codigo DESC"""
            ).fetchall()
        finally:
            con.close()
        for codigo, data_cotacao, funcionario, status, total in vendas:
            self.tree_vendas.insert(
                "",
                "end",
                iid=str(codigo),
                values=(data_cotacao, funcionario, status, f"{total:.2f}"),
            )

    def alterar_status(self, status):
        if self.codigo_selecionado is None:
            messagebox.showwarning(
                "Atenção", "Selecione uma venda na lista.", parent=self
            )
            return
        con = conectar()
        try:
            cur = con.execute(
                "UPDATE vendas SET status = ? WHERE codigo = ?",
                (status, self.codigo_selecionado),
            )
            if cur.rowcount == 0:
                con.rollback()
                messagebox.showwarning(
                    "Registro não encontrado",
                    "Esta venda não existe mais. A lista será atualizada.",
                    parent=self,
                )
                self.nova_cotacao()
                self.recarregar_vendas()
                return
            con.commit()
        except sqlite3.IntegrityError as erro:
            con.rollback()
            messagebox.showerror("Erro", mensagem_integridade(erro), parent=self)
            return
        finally:
            con.close()
        messagebox.showinfo("Sucesso", f"Venda {status.lower()} com sucesso.", parent=self)
        self.nova_cotacao()
        self.recarregar_opcoes()
        self.recarregar_vendas()

    def concluir_venda(self):
        self.alterar_status("Concluída")

    def cancelar_venda(self):
        self.alterar_status("Cancelada")

    def excluir_venda(self):
        if self.codigo_selecionado is None:
            messagebox.showwarning(
                "Atenção", "Selecione uma cotação na lista.", parent=self
            )
            return
        if not messagebox.askyesno(
            "Confirmar", "Deseja excluir esta cotação?", parent=self
        ):
            return
        con = conectar()
        try:
            cur = con.execute(
                "DELETE FROM vendas WHERE codigo = ?", (self.codigo_selecionado,)
            )
            con.commit()
        except sqlite3.IntegrityError as erro:
            con.rollback()
            messagebox.showerror("Erro", mensagem_integridade(erro), parent=self)
            return
        finally:
            con.close()
        if cur.rowcount == 0:
            messagebox.showwarning(
                "Registro não encontrado",
                "Esta venda não existe mais. A lista será atualizada.",
                parent=self,
            )
        self.nova_cotacao()
        self.recarregar_vendas()


def janela_vendas(master):
    CadastroVendas(master)
