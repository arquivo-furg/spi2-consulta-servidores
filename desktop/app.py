"""Interface de consulta em Tkinter para Windows e Linux."""

import argparse
from decimal import Decimal
import re
from queue import Empty, Queue
from threading import Thread
import tkinter as tk
from tkinter import font, ttk

from client import ApiError, SEARCH_FILTERS, search


STATES = ('', 'AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MT',
          'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 'RJ', 'RN', 'RS', 'RO', 'RR',
          'SC', 'SP', 'SE', 'TO')
BLUE, BACKGROUND, INK = '#0C326F', '#F7FAFC', '#464646'
RESULT_LABELS = ('Nome', 'Cargo', 'UF', 'Órgão', 'Situação na competência',
                 'Competência', 'Valor líquido', 'Tipo de aposentadoria')
DEFAULT_LIMIT = '100'


def similarity_name(name):
    # Na busca aproximada, % vira separador: PEDRO% chega à API como PEDRO.
    # Se só houver curingas, o valor original segue para a API recusá-lo.
    return ' '.join(name.replace('%', ' ').split()) or name


def result_values(row):
    situation = {'ativo': 'Ativo', 'aposentado': 'Aposentado'}.get(row.get('situacao'), 'Não informada')
    competence = '/'.join(reversed(row['competencia'].split('-'))) if row.get('competencia') else 'Não informada'
    value = row.get('valor_liquido')
    amount = 'Não informado' if value is None else f'R$ {Decimal(value):,.2f}'.translate(str.maketrans(',.', '.,'))
    return (row['nome'], row['cargo'], row['uf'] or 'Não informada', row['orgao'],
            situation, competence, amount, row.get('tipo_aposentadoria') or '')


class ConsultaApp(tk.Tk):
    def __init__(self, api_url='http://localhost:8000'):
        super().__init__()
        self.title('Consulta de servidores públicos')
        self.geometry(f'1100x{min(760, self.winfo_screenheight() - 100)}')
        self.minsize(900, 620)
        self.configure(background=BACKGROUND)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self.api_url = tk.StringVar(value=api_url)
        self.fields = {key: tk.StringVar(value='') for key in SEARCH_FILTERS if key != 'similar'}
        self.similarity = tk.StringVar(value='Não')
        self.limit = tk.StringVar(value=DEFAULT_LIMIT)
        self.status = tk.StringVar(value='Preencha um ou mais filtros para começar.')
        self.page_label = tk.StringVar(value='Nenhuma consulta realizada')
        self.loading = False
        self.page, self.pages = 1, 0
        self.last_filters, self.last_api = {}, ''
        self.results = Queue()
        self.inputs = []
        self._styles()
        self._layout()
        self.bind('<Return>', lambda event: self.submit())
        self.poll_id = self.after(60, self._poll)
        self.name_entry.focus_set()

    def _styles(self):
        font.nametofont('TkDefaultFont').configure(size=10)
        font.nametofont('TkTextFont').configure(size=10)
        style = ttk.Style(self)
        style.theme_use('clam')
        style.configure('TFrame', background=BACKGROUND)
        style.configure('TLabel', background=BACKGROUND, foreground=INK)
        style.configure('Title.TLabel', font=('TkDefaultFont', 19, 'bold'), foreground='white', background=BLUE)
        style.configure('Section.TLabel', font=('TkDefaultFont', 12, 'bold'), foreground=BLUE)
        style.configure('TButton', padding=(14, 7))
        style.configure('Search.TButton', background=BLUE, foreground='white')
        style.map('Search.TButton', background=[('disabled', '#D5DCE5'), ('active', '#1351B4')],
                  foreground=[('disabled', '#464646')])
        style.configure('TEntry', padding=5)
        style.configure('TCombobox', padding=5)
        style.configure('Treeview', font=('TkDefaultFont', 10), rowheight=30, background='white', fieldbackground='white')
        style.configure('Treeview.Heading', font=('TkDefaultFont', 10, 'bold'), foreground=BLUE, padding=7)
        style.map('Treeview', background=[('selected', BLUE)], foreground=[('selected', 'white')])

    def _layout(self):
        header = tk.Frame(self, background=BLUE)
        header.grid(row=0, column=0, sticky='ew')
        ttk.Label(header, text='Consulta de servidores públicos', style='Title.TLabel').pack(anchor='w', padx=24, pady=15)
        tk.Frame(header, height=3, background='#ECDA3C').pack(fill='x')

        connection = ttk.Frame(self, padding=(24, 12, 24, 4))
        connection.grid(row=1, column=0, sticky='ew')
        connection.columnconfigure(1, weight=1)
        ttk.Label(connection, text='Endereço da API').grid(row=0, column=0, padx=(0, 12))
        api_entry = ttk.Entry(connection, textvariable=self.api_url)
        api_entry.grid(row=0, column=1, sticky='ew')
        self.inputs.append((api_entry, 'normal'))

        form = ttk.Frame(self, padding=(24, 8))
        form.grid(row=2, column=0, sticky='ew')
        for column in (0, 1, 2):
            form.columnconfigure(column, weight=1, uniform='filters')
        self.name_entry = self._field(form, 'Nome', self.fields['nome'], 0, 0, span=2)
        name_help = ttk.Label(
            form,
            text=(
                'Com Usar similaridade em Não, digite o nome completo para busca exata. '
                'Use % como curinga: PEDRO% busca nomes que começam com Pedro. '
                '%ANA%SILVA% aceita texto antes de ANA, entre ANA e SILVA e depois de SILVA.'
            ),
            wraplength=540,
        )
        name_help.grid(row=2, column=0, columnspan=2, sticky='w', padx=(0, 8), pady=(0, 3))
        # Similaridade e limite dividem a largura do Nome, numa linha própria abaixo dele.
        similarity = ttk.Frame(form)
        similarity.grid(row=3, column=0, columnspan=2, sticky='ew', padx=(0, 8))
        for column in (0, 1):
            similarity.columnconfigure(column, weight=1, uniform='similarity')
        ttk.Label(similarity, text='Usar similaridade').grid(row=0, column=0, sticky='w', padx=(0, 8), pady=(3, 2))
        similarity_box = ttk.Combobox(similarity, textvariable=self.similarity, values=('Não', 'Sim'), state='readonly')
        similarity_box.grid(row=1, column=0, sticky='ew', padx=(0, 8))
        self.inputs.append((similarity_box, 'readonly'))
        ttk.Label(similarity, wraplength=260, text=(
            'Pode encontrar grafias próximas, como Pedro e Pedra. Quando ativada, o % é tratado '
            'como separador e o resultado depende da proximidade entre os nomes.'
        )).grid(row=2, column=0, sticky='nw', padx=(0, 8), pady=(2, 3))
        ttk.Label(similarity, text='Limite de resultados (1 a 100)').grid(row=0, column=1, sticky='w', padx=(8, 0), pady=(3, 2))
        # O limite não entra em self.inputs: o estado dele depende da escolha de similaridade.
        self.limit_entry = ttk.Spinbox(similarity, textvariable=self.limit, from_=1, to=100, increment=1)
        self.limit_entry.grid(row=1, column=1, sticky='ew', padx=(8, 0))
        ttk.Label(similarity, wraplength=260, text=(
            'Máximo de nomes retornados pela busca aproximada, somando todas as páginas.'
        )).grid(row=2, column=1, sticky='nw', padx=(8, 0), pady=(2, 3))
        self.similarity.trace_add('write', lambda *args: self._sync_limit())
        self._sync_limit()
        self._field(form, 'Cargo', self.fields['cargo'], 2, 0)
        self._field(form, 'UF (vazio: todas)', self.fields['uf'], 2, 1, STATES)
        self._field(form, 'Órgão', self.fields['orgao'], 2, 2)
        self._field(form, 'Situação (vazio: todas)', self.fields['situacao'], 3, 0, ('', 'Ativo', 'Aposentado'))
        self._field(form, 'Competência inicial (AAAA-MM)', self.fields['competencia_de'], 3, 1)
        self._field(form, 'Competência final (AAAA-MM)', self.fields['competencia_ate'], 3, 2)
        actions = ttk.Frame(form)
        actions.grid(row=10, column=0, columnspan=3, sticky='e', pady=(5, 0))
        self.clear_button = ttk.Button(actions, text='Limpar filtros', command=self.clear)
        self.clear_button.pack(side='left', padx=(0, 8))
        self.search_button = ttk.Button(actions, text='Buscar servidores', style='Search.TButton', command=self.submit)
        self.search_button.pack(side='left')

        result = ttk.Frame(self, padding=(24, 4, 24, 0))
        result.grid(row=3, column=0, sticky='nsew')
        result.columnconfigure(0, weight=1)
        result.rowconfigure(2, weight=1)
        ttk.Label(result, text='Resultados', style='Section.TLabel').grid(row=0, column=0, sticky='w')
        self.status_widget = ttk.Label(result, textvariable=self.status, wraplength=1020)
        self.status_widget.grid(row=1, column=0, sticky='ew', pady=(5, 8))
        self.bind('<Configure>', self._wrap_status)
        columns = ('nome', 'cargo', 'uf', 'orgao', 'situacao', 'competencia', 'valor', 'tipo')
        self.table = ttk.Treeview(result, columns=columns, show='headings', selectmode='browse', height=5)
        self.table.configure(displaycolumns=('nome', 'situacao', 'competencia', 'valor', 'cargo', 'uf', 'orgao', 'tipo'))
        for key, title, width in zip(columns, RESULT_LABELS, (240, 200, 85, 230, 185, 120, 140, 200)):
            self.table.heading(key, text='Situação' if key == 'situacao' else title)
            self.table.column(key, width=width, minwidth=85 if key == 'uf' else 130, stretch=key != 'uf')
        self.table.grid(row=2, column=0, sticky='nsew')
        vertical = ttk.Scrollbar(result, orient='vertical', command=self.table.yview)
        vertical.grid(row=2, column=1, sticky='ns')
        horizontal = ttk.Scrollbar(result, orient='horizontal', command=self.table.xview)
        horizontal.grid(row=3, column=0, sticky='ew')
        self.table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.table.bind('<<TreeviewSelect>>', self._select_row)

        footer = ttk.Frame(self, padding=(24, 10))
        footer.grid(row=4, column=0, sticky='ew')
        footer.columnconfigure(1, weight=1)
        self.previous_button = ttk.Button(footer, text='Anterior', state='disabled', command=lambda: self.load_page(self.page - 1))
        self.previous_button.grid(row=0, column=0)
        ttk.Label(footer, textvariable=self.page_label, anchor='center').grid(row=0, column=1, sticky='ew')
        self.next_button = ttk.Button(footer, text='Próxima', state='disabled', command=lambda: self.load_page(self.page + 1))
        self.next_button.grid(row=0, column=2)
        self.details = tk.Text(footer, height=5, wrap='word', relief='flat', background=BACKGROUND,
                               foreground=INK, font='TkDefaultFont', state='disabled', takefocus=True)
        self.details.grid(row=1, column=0, columnspan=3, sticky='ew', pady=(8, 0))
        self._details('Selecione um resultado para ler os campos completos. O texto pode ser copiado.')

    def _field(self, parent, label, variable, row, column, values=None, span=1):
        padx = (0 if column == 0 else 8, 0 if column + span == 3 else 8)
        ttk.Label(parent, text=label).grid(row=row * 2, column=column, columnspan=span, sticky='w',
                                           padx=padx, pady=(3, 2))
        widget = (ttk.Combobox(parent, textvariable=variable, values=values, state='readonly')
                  if values is not None else ttk.Entry(parent, textvariable=variable))
        widget.grid(row=row * 2 + 1, column=column, columnspan=span, sticky='ew', padx=padx, pady=(0, 3))
        self.inputs.append((widget, 'readonly' if values is not None else 'normal'))
        return widget

    def _wrap_status(self, event):
        if event.widget is self:
            self.status_widget.configure(wraplength=max(300, event.width - 60))

    def submit(self):
        # Busca nova usa o formulário; a paginação guarda uma cópia desses filtros.
        if self.loading:
            return
        filters = {key: value.get().strip() for key, value in self.fields.items()}
        filters['situacao'] = filters['situacao'].lower()
        # Similaridade ativada: busca aproximada com o limite escolhido.
        # Desativada: nome com % é padrão (ILIKE) e sem % é busca exata; o limit
        # não é enviado e a API aplica o próprio padrão.
        if filters['nome'] and self.similarity.get() == 'Sim':
            limit = self.limit.get().strip()
            if not re.fullmatch(r'[0-9]{1,3}', limit) or not 1 <= int(limit) <= 100:
                self._empty()
                self.status.set('Informe um limite de resultados entre 1 e 100.')
                self.limit_entry.focus_set()
                return
            filters['similar'] = similarity_name(filters.pop('nome'))
            filters['limit'] = str(int(limit))
        elif '%' in filters['nome']:
            filters['similar'] = filters.pop('nome')
        if not any(filters.get(key) for key in SEARCH_FILTERS):
            self._empty()
            self.status.set('Preencha pelo menos um filtro para buscar.')
            return
        self.last_filters, self.last_api = filters, self.api_url.get()
        self._empty()
        self.load_page(1)

    def load_page(self, page):
        if self.loading or page < 1:
            return
        self._busy(True)
        self.status.set('Consultando a API…')
        # A rede fica fora da thread do Tk. Só a fila é compartilhada.
        def fetch():
            try:
                outcome = search(self.last_api, self.last_filters, page)
            except ApiError as error:
                outcome = error
            except Exception:
                outcome = ApiError('Não foi possível ler a consulta. Tente novamente.')
            self.results.put(outcome)
        Thread(target=fetch, daemon=True).start()

    def _poll(self):
        # after roda na thread do Tk: é aqui, e não na thread de rede, que a tela muda.
        try:
            outcome = self.results.get_nowait()
        except Empty:
            pass
        else:
            if isinstance(outcome, ApiError):
                self.status.set(str(outcome))
            else:
                self._empty()
                for row in outcome['dados']:
                    self.table.insert('', 'end', values=result_values(row))
                pagination = outcome['paginacao']
                self.page, self.pages = pagination['pagina'], pagination['total_paginas']
                total = pagination['total_registros']
                if total == 1 and len(outcome['dados']) == 1:
                    self.table.selection_set(self.table.get_children()[0])
                self.status.set('Nenhum servidor encontrado. Revise os filtros.' if total == 0 else
                                f'{total} registro(s) mensal(is). Selecione uma linha para ver os detalhes.')
                self.page_label.set(f'Página {self.page} de {self.pages}' if total else 'Sem resultados')
            self._busy(False)
        self.poll_id = self.after(60, self._poll)

    def destroy(self):
        # Não deixa o callback agendado tentar acessar widgets já destruídos.
        self.after_cancel(self.poll_id)
        super().destroy()

    def _busy(self, busy):
        self.loading = busy
        for widget, normal_state in self.inputs:
            widget.configure(state='disabled' if busy else normal_state)
        self._sync_limit()
        self.search_button.configure(state='disabled' if busy else 'normal')
        self.clear_button.configure(state='disabled' if busy else 'normal')
        self.previous_button.configure(state='normal' if not busy and self.page > 1 else 'disabled')
        self.next_button.configure(state='normal' if not busy and self.page < self.pages else 'disabled')

    def _sync_limit(self):
        # O limite só vale para a busca aproximada e fica bloqueado durante a consulta.
        enabled = not self.loading and self.similarity.get() == 'Sim'
        self.limit_entry.configure(state='normal' if enabled else 'disabled')

    def _empty(self):
        self.table.delete(*self.table.get_children())
        self.page, self.pages = 1, 0
        self.page_label.set('Nenhuma consulta realizada')
        self.previous_button.configure(state='disabled')
        self.next_button.configure(state='disabled')
        self._details('Selecione um resultado para ler os campos completos. O texto pode ser copiado.')

    def clear(self):
        if self.loading:
            return
        for value in self.fields.values():
            value.set('')
        self.similarity.set('Não')
        self.limit.set(DEFAULT_LIMIT)
        self._empty()
        self.status.set('Preencha um ou mais filtros para começar.')
        self.name_entry.focus_set()

    def _details(self, text):
        self.details.configure(state='normal')
        self.details.delete('1.0', 'end')
        self.details.insert('1.0', text)
        self.details.configure(state='disabled')

    def _select_row(self, event=None):
        # As colunas podem cortar textos longos; os detalhes mostram o valor completo.
        selected = self.table.selection()
        if selected:
            values = self.table.item(selected[0], 'values')
            labels = list(RESULT_LABELS)
            labels[6] = {'Ativo': 'Remuneração líquida', 'Aposentado': 'Rendimento líquido'}.get(values[4], labels[6])
            details = [f'{label}: {value}' if value else '' for label, value in zip(labels, values)]
            lines = (details[0], '  ·  '.join(details[1:3]), details[3], '  ·  '.join(details[4:7]), details[7])
            self._details('\n'.join(filter(None, lines)))


def main():
    parser = argparse.ArgumentParser(description='Consulta de servidores públicos via API HTTP.')
    parser.add_argument('--api-url', default='http://localhost:8000', help='Endereço da API Flask')
    args = parser.parse_args()
    ConsultaApp(args.api_url).mainloop()


if __name__ == '__main__':
    main()
