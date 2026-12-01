import tkinter as tk

from infraestrutura.banco import criar_tabelas
from cadastros.funcionario import janela_funcionario
from cadastros.conjuge import janela_conjuge
from cadastros.filhos import janela_filhos
from cadastros.produtos import janela_produtos
from cadastros.vendas import janela_vendas

criar_tabelas()

Principal = tk.Tk()
Principal.title("Sistema de Folha de Pagamento")
Principal.geometry("500x300+100+100")

barraMenu = tk.Menu(Principal)

Arquivo = tk.Menu(barraMenu, tearoff=0)
Arquivo.add_command(label="Funcionário", command=lambda: janela_funcionario(Principal))
Arquivo.add_command(label="Cônjuge", command=lambda: janela_conjuge(Principal))
Arquivo.add_command(label="Filhos", command=lambda: janela_filhos(Principal))
Arquivo.add_separator()
Arquivo.add_command(label="Produtos", command=lambda: janela_produtos(Principal))
Arquivo.add_command(label="Cotações e vendas", command=lambda: janela_vendas(Principal))
Arquivo.add_separator()
Arquivo.add_command(label="Sair sistema", command=Principal.destroy)

barraMenu.add_cascade(label="Arquivo", menu=Arquivo)

Principal.config(menu=barraMenu)
Principal.mainloop()
