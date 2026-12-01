import csv
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from infraestrutura.banco import conectar


def mensagem_integridade(erro, tabela=None):
    detalhe = str(erro)
    if "funcionario_com_dependentes" in detalhe:
        return (
            "Não é possível excluir este funcionário porque há filhos ou cônjuge "
            "vinculados a ele."
        )
    if "venda_pendente_mes_atual" in detalhe:
        return (
            "Não é possível excluir este funcionário: existe uma venda pendente "
            "na cotação do mês atual."
        )
    if "FOREIGN KEY constraint failed" in detalhe:
        if tabela == "produtos":
            return "Não é possível excluir este produto porque ele está associado a vendas."
        return "Não é possível concluir a operação porque o registro está relacionado a outros dados."
    if "estoque_insuficiente" in detalhe:
        return "Não há estoque suficiente para concluir esta venda."
    if "venda_sem_itens" in detalhe:
        return "Adicione pelo menos um produto antes de concluir a venda."
    if "venda_concluida_itens_imutaveis" in detalhe:
        return "Os produtos de uma venda concluída não podem ser alterados."
    if "venda_concluida_cancele_antes" in detalhe:
        return "Uma venda concluída não pode ser excluída. Cancele-a para estornar o estoque."
    if "UNIQUE constraint failed" in detalhe:
        return (
            "Não foi possível salvar: já existe um registro com esse dado "
            "(CPF ou nome de produto repetido, ou funcionário que já possui cônjuge)."
        )
    return f"Não foi possível concluir a operação: {detalhe}"


class CadastroCRUD(tk.Toplevel):
    """
    Janela de cadastro genérica (Incluir, Alterar, Excluir, Consultar e Relatório).

    Cada campo é um dicionário com as chaves:
      col            nome da coluna no banco
      label          texto exibido no formulário
      tipo           'texto' (padrão), 'int' ou 'float'
      valores        lista de opções (vira um Combobox)
      funcionario    True -> Combobox com os funcionários cadastrados
      somente_leitura True -> campo apenas exibido (não é gravado)
      obrigatorio    True (padrão)
      na_lista       True (padrão) -> aparece na grade de consulta
      largura        largura do campo
      transformar    função aplicada ao texto digitado antes de validar
      validar        função(valor) -> mensagem de erro ou None
    """

    def __init__(self, master, titulo, tabela, campos, sql_relatorio,
                 cols_relatorio, ao_alterar=None, rodape=None):
        super().__init__(master)
        self.title(titulo)
        self.tabela = tabela
        self.campos = campos
        self.sql_relatorio = sql_relatorio
        self.cols_relatorio = cols_relatorio
        self.ao_alterar = ao_alterar
        self.rodape = rodape
        self.codigo_atual = None
        self.vars = {}
        self.combo_func = None

        form = ttk.Frame(self, padding=10)
        form.pack(fill="x")

        ttk.Label(form, text="Código").grid(row=0, column=0, sticky="w", pady=2)
        self.var_codigo = tk.StringVar()
        ttk.Entry(form, textvariable=self.var_codigo, width=10,
                  state="readonly").grid(row=0, column=1, sticky="w", padx=5)

        for i, c in enumerate(campos, start=1):
            var = tk.StringVar()
            self.vars[c["col"]] = var
            largura = c.get("largura", 30)
            ttk.Label(form, text=c["label"]).grid(row=i, column=0, sticky="w", pady=2)

            if c.get("funcionario"):
                w = ttk.Combobox(form, textvariable=var, width=largura,
                                 state="readonly",
                                 postcommand=self._recarregar_funcionarios)
                self.combo_func = w
            elif c.get("valores"):
                w = ttk.Combobox(form, textvariable=var, values=c["valores"],
                                 width=largura, state="readonly")
            else:
                estado = "readonly" if c.get("somente_leitura") else "normal"
                w = ttk.Entry(form, textvariable=var, width=largura, state=estado)
            w.grid(row=i, column=1, sticky="w", padx=5, pady=2)

        botoes = ttk.Frame(self, padding=(10, 0))
        botoes.pack(fill="x")
        ttk.Button(botoes, text="Novo", command=self.novo).pack(side="left", padx=2)
        ttk.Button(botoes, text="Salvar", command=self.salvar).pack(side="left", padx=2)
        ttk.Button(botoes, text="Excluir", command=self.excluir).pack(side="left", padx=2)
        ttk.Button(botoes, text="Relatório", command=self.relatorio).pack(side="left", padx=2)
        ttk.Button(botoes, text="Fechar", command=self.destroy).pack(side="right", padx=2)

        self.cols_lista = [c for c in campos if c.get("na_lista", True)]
        colunas = ["codigo"] + [c["col"] for c in self.cols_lista]
        frame_grade = ttk.Frame(self, padding=10)
        frame_grade.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(frame_grade, columns=colunas, show="headings", height=8)
        self.tree.heading("codigo", text="Código")
        self.tree.column("codigo", width=60, anchor="center")
        for c in self.cols_lista:
            self.tree.heading(c["col"], text=c["label"])
            self.tree.column(c["col"], width=110)
        barra = ttk.Scrollbar(frame_grade, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=barra.set)
        self.tree.pack(side="left", fill="both", expand=True)
        barra.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.selecionar)

        self._recarregar_funcionarios()
        self.novo()
        self.carregar_lista()

    def _recarregar_funcionarios(self):
        if self.combo_func is None:
            return
        con = conectar()
        linhas = con.execute("SELECT codigo, nome FROM funcionarios ORDER BY nome").fetchall()
        con.close()
        self.combo_func["values"] = [f"{cod} - {nome}" for cod, nome in linhas]

    def _rotulo_funcionario(self, codigo):
        con = conectar()
        linha = con.execute("SELECT nome FROM funcionarios WHERE codigo=?", (codigo,)).fetchone()
        con.close()
        return f"{codigo} - {linha[0]}" if linha else str(codigo)

    def carregar_lista(self):
        self.tree.delete(*self.tree.get_children())
        cols = ", ".join(["codigo"] + [c["col"] for c in self.cols_lista])
        con = conectar()
        for linha in con.execute(f"SELECT {cols} FROM {self.tabela} ORDER BY codigo"):
            self.tree.insert("", "end", iid=str(linha[0]), values=linha)
        con.close()

    def novo(self):
        self.tree.selection_remove(self.tree.selection())
        self.codigo_atual = None
        self.var_codigo.set("")
        for c in self.campos:
            self.vars[c["col"]].set("0" if c.get("somente_leitura") else "")

    def _registro_nao_encontrado(self):
        messagebox.showwarning(
            "Registro não encontrado",
            "Este registro não existe mais. A lista será atualizada.",
            parent=self,
        )
        self.carregar_lista()
        self.novo()

    def selecionar(self, _evento=None):
        sel = self.tree.selection()
        if not sel:
            return
        codigo = int(sel[0])
        cols = ", ".join(c["col"] for c in self.campos)
        con = conectar()
        linha = con.execute(f"SELECT {cols} FROM {self.tabela} WHERE codigo=?", (codigo,)).fetchone()
        con.close()
        if linha is None:
            self._registro_nao_encontrado()
            return
        self.codigo_atual = codigo
        self.var_codigo.set(str(codigo))
        for c, valor in zip(self.campos, linha):
            if c.get("funcionario"):
                valor = self._rotulo_funcionario(valor)
            self.vars[c["col"]].set("" if valor is None else str(valor))

    def _converter(self, campo, bruto):
        if campo.get("funcionario"):
            bruto = bruto.split(" - ")[0]
        if campo.get("transformar"):
            bruto = campo["transformar"](bruto)
        tipo = campo.get("tipo", "texto")
        if tipo == "int":
            return int(bruto)
        if tipo == "float":
            return float(bruto.replace(",", "."))
        return bruto

    def salvar(self):
        editaveis = [c for c in self.campos if not c.get("somente_leitura")]
        valores = []
        for c in editaveis:
            bruto = self.vars[c["col"]].get().strip()
            if not bruto:
                if c.get("obrigatorio", True):
                    messagebox.showwarning("Atenção", f"Preencha o campo «{c['label']}».", parent=self)
                    return
                valores.append(None)
                continue
            try:
                valor = self._converter(c, bruto)
            except ValueError:
                messagebox.showwarning("Atenção", f"Valor inválido no campo «{c['label']}».", parent=self)
                return
            if c.get("validar"):
                erro = c["validar"](valor)
                if erro:
                    messagebox.showwarning("Atenção", erro, parent=self)
                    return
            valores.append(valor)

        nomes = [c["col"] for c in editaveis]
        con = conectar()
        registro_inexistente = False
        try:
            if self.codigo_atual is None:
                marcas = ", ".join("?" for _ in nomes)
                cur = con.execute(
                    f"INSERT INTO {self.tabela} ({', '.join(nomes)}) VALUES ({marcas})", valores)
                self.codigo_atual = cur.lastrowid
            else:
                sets = ", ".join(f"{n}=?" for n in nomes)
                cur = con.execute(f"UPDATE {self.tabela} SET {sets} WHERE codigo=?",
                                  valores + [self.codigo_atual])
                if cur.rowcount == 0:
                    con.rollback()
                    registro_inexistente = True
                else:
                    registro_inexistente = False
            con.commit()
        except sqlite3.IntegrityError as erro:
            con.rollback()
            messagebox.showerror("Erro", mensagem_integridade(erro, self.tabela), parent=self)
            return
        finally:
            con.close()

        if self.codigo_atual is not None and registro_inexistente:
            self._registro_nao_encontrado()
            return

        if self.ao_alterar:
            self.ao_alterar()
        self.carregar_lista()
        self.novo()
        messagebox.showinfo("Sucesso", "Registro salvo com sucesso.", parent=self)

    def excluir(self):
        if self.codigo_atual is None:
            messagebox.showwarning("Atenção", "Selecione um registro na lista.", parent=self)
            return
        if not messagebox.askyesno("Confirmar", "Deseja excluir este registro?", parent=self):
            return
        con = conectar()
        try:
            cur = con.execute(
                f"DELETE FROM {self.tabela} WHERE codigo=?", (self.codigo_atual,)
            )
            con.commit()
        except sqlite3.IntegrityError as erro:
            con.rollback()
            messagebox.showerror("Erro", mensagem_integridade(erro, self.tabela), parent=self)
            return
        finally:
            con.close()
        if cur.rowcount == 0:
            self._registro_nao_encontrado()
            return
        if self.ao_alterar:
            self.ao_alterar()
        self.carregar_lista()
        self.novo()
        messagebox.showinfo("Sucesso", "Registro excluído com sucesso.", parent=self)

    def relatorio(self):
        con = conectar()
        linhas = con.execute(self.sql_relatorio).fetchall()
        con.close()

        win = tk.Toplevel(self)
        win.title(f"Relatório - {self.title()}")
        win.geometry("900x400")

        cols = [f"c{i}" for i in range(len(self.cols_relatorio))]
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for col, titulo in zip(cols, self.cols_relatorio):
            tree.heading(col, text=titulo)
            tree.column(col, width=120)
        for linha in linhas:
            tree.insert("", "end", values=linha)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        texto = f"Total de registros: {len(linhas)}"
        if self.rodape:
            texto += "    " + self.rodape(linhas)
        ttk.Label(win, text=texto).pack(anchor="w", padx=10)

        def exportar():
            caminho = filedialog.asksaveasfilename(
                parent=win, defaultextension=".csv",
                filetypes=[("CSV", "*.csv")], title="Salvar relatório")
            if not caminho:
                return
            with open(caminho, "w", newline="", encoding="utf-8-sig") as f:
                escritor = csv.writer(f, delimiter=";")
                escritor.writerow(self.cols_relatorio)
                escritor.writerows(linhas)
            messagebox.showinfo("Sucesso", "Relatório exportado.", parent=win)

        ttk.Button(win, text="Exportar CSV", command=exportar).pack(pady=8)
