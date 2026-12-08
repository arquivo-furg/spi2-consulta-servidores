import json
from pathlib import Path
import sys
import time
from unittest import TestCase, main
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from io import BytesIO

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client import ApiError, search


ROW = {'id': 1, 'nome': 'SERVIDOR DE TESTE', 'cargo': 'ANALISTA', 'uf': None, 'orgao': 'ORGAO TESTE'}


def payload(page=1, total=21):
    return {'sucesso': True, 'mensagem': 'registro encontrado', 'dados': [ROW],
            'paginacao': {'pagina': page, 'tamanho_pagina': 10,
                          'total_registros': total, 'total_paginas': (total + 9) // 10}}


class Response:
    status = 200

    def __init__(self, value):
        self.value = value

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return json.dumps(self.value).encode()


def http_error(code, message):
    return HTTPError('http://localhost/api/servidores', code, '', {},
                     BytesIO(json.dumps({'sucesso': False, 'mensagem': message, 'dados': None}).encode()))


# As respostas HTTP são simuladas aqui para conferir o cliente sem depender da API ativa.
class ClientTests(TestCase):
    def test_exact_filters_and_pagination_are_encoded(self):
        with patch('client.urlopen', return_value=Response(payload(2))) as request:
            result = search('http://localhost:8000/', {'nome': ' ANA ÁVILA ', 'uf': 'RS', 'orgao': 'A & B'}, 2)
        params = parse_qs(urlsplit(request.call_args.args[0].full_url).query)
        self.assertEqual(params, {'nome': ['ANA ÁVILA'], 'uf': ['RS'], 'orgao': ['A & B'], 'page': ['2'], 'page_size': ['10']})
        self.assertEqual(result['paginacao']['pagina'], 2)

    def test_similarity_patterns_and_limit(self):
        with patch('client.urlopen', return_value=Response(payload())) as request:
            search('https://exemplo.test', {'similar': '%ANA%SILVA%', 'limit': '20'})
        query = parse_qs(urlsplit(request.call_args.args[0].full_url).query)
        self.assertEqual(query['similar'], ['%ANA%SILVA%'])
        self.assertEqual(query['limit'], ['20'])
        self.assertNotIn('nome', query)

    def test_missing_filter_does_not_call_api(self):
        with patch('client.urlopen') as request, self.assertRaisesRegex(ApiError, 'pelo menos um filtro'):
            search('http://localhost:8000', {'nome': '  '})
        request.assert_not_called()

    def test_invalid_api_addresses(self):
        for address in ('file:///etc/passwd', '', 'http://', 'http://localhost:bad',
                        'http://u:p@localhost', 'http://localhost?x=1', 'http://localhost#hash'):
            with self.subTest(address=address), self.assertRaises(ApiError):
                search(address, {'uf': 'RS'})

    def test_no_results_404(self):
        with patch('client.urlopen', side_effect=http_error(404, 'nome nao encontrado')):
            self.assertEqual(search('http://localhost', {'nome': 'A'})['dados'], [])

    def test_missing_page_and_route_are_not_empty_results(self):
        for message in ('pagina inexistente', 'recurso nao encontrado'):
            with self.subTest(message=message), patch('client.urlopen', side_effect=http_error(404, message)):
                with self.assertRaisesRegex(ApiError, message):
                    search('http://localhost', {'uf': 'RS'}, 99)

    def test_api_error_messages(self):
        for code in (400, 429, 500, 504):
            with self.subTest(code=code), patch('client.urlopen', side_effect=http_error(code, f'erro {code}')):
                with self.assertRaisesRegex(ApiError, f'erro {code}'):
                    search('http://localhost', {'uf': 'RS'})

    def test_connection_error(self):
        with patch('client.urlopen', side_effect=URLError('offline')), self.assertRaisesRegex(ApiError, 'conectar'):
            search('http://localhost', {'uf': 'RS'})

    def test_timeout(self):
        with patch('client.urlopen', side_effect=TimeoutError), self.assertRaisesRegex(ApiError, 'demorou'):
            search('http://localhost', {'uf': 'RS'})

    def test_malformed_response(self):
        for value in ({}, [], {'mensagem': 'ok', 'sucesso': True, 'dados': [None]},
                      {**payload(), 'paginacao': {'pagina': -1}},
                      {**payload(), 'dados': [{**ROW, 'uf': 5}]}):
            with self.subTest(value=value), patch('client.urlopen', return_value=Response(value)):
                with self.assertRaisesRegex(ApiError, 'resposta inválida'):
                    search('http://localhost', {'uf': 'RS'})


# Os widgets do Tk são reais; apenas a função de consulta é substituída nos testes.
class InterfaceTests(TestCase):
    def setUp(self):
        from app import ConsultaApp
        self.app = ConsultaApp()
        self.app.update()

    def tearDown(self):
        self.app.destroy()

    def finish(self):
        # Processa os eventos até a fila devolver a resposta; não usa uma espera fixa longa.
        deadline = time.monotonic() + 3
        while self.app.loading and time.monotonic() < deadline:
            self.app.update()
            time.sleep(.01)
        self.assertFalse(self.app.loading, 'Interface did not finish the request')

    def test_initial_and_empty_filter(self):
        self.assertIn('começar', self.app.status.get())
        with patch('app.search') as request:
            self.app.search_button.invoke()
        request.assert_not_called()
        self.assertIn('pelo menos um filtro', self.app.status.get())

    def test_filter_mapping_and_null_uf(self):
        self.app.fields['nome'].set('%ANA%SILVA%')
        self.app.fields['cargo'].set('ANALISTA')
        with patch('app.search', return_value=payload()) as request:
            self.app.search_button.invoke()
            self.finish()
        self.assertEqual(request.call_args.args[1]['similar'], '%ANA%SILVA%')
        # Sem similaridade, % é padrão e o limit fica no padrão da API.
        self.assertNotIn('limit', request.call_args.args[1])
        self.assertNotIn('nome', request.call_args.args[1])
        row = self.app.table.get_children()[0]
        self.assertEqual(self.app.table.item(row, 'values')[2], 'Não informada')
        self.app.table.selection_set(row)
        self.app.update()
        self.assertIn('Órgão: ORGAO TESTE', self.app.details.get('1.0', 'end'))

    def test_monthly_retirement_details_include_exact_amount(self):
        retiree = {**ROW, 'situacao': 'aposentado', 'competencia': '2025-09',
                   'valor_liquido': '1234.56', 'tipo_aposentadoria': 'VOLUNTARIA'}
        self.app.fields['nome'].set(ROW['nome'])
        with patch('app.search', return_value={**payload(total=1), 'dados': [retiree]}) as request:
            self.app.submit()
            self.finish()
        # Sem % a busca é exata: envia nome e não envia similar nem limit.
        self.assertEqual(request.call_args.args[1]['nome'], ROW['nome'])
        self.assertNotIn('similar', request.call_args.args[1])
        self.assertNotIn('limit', request.call_args.args[1])
        self.app.table.selection_set(self.app.table.get_children()[0])
        self.app.update()
        details = self.app.details.get('1.0', 'end')
        for field in ('Situação na competência: Aposentado', 'Competência: 09/2025',
                      'Rendimento líquido: R$ 1.234,56', 'Tipo de aposentadoria: VOLUNTARIA'):
            self.assertIn(field, details)

    def test_limit_is_enabled_only_with_similarity(self):
        self.assertEqual(self.app.similarity.get(), 'Não')
        self.assertEqual(self.app.limit.get(), '100')
        self.assertEqual(str(self.app.limit_entry['state']), 'disabled')
        self.app.similarity.set('Sim')
        self.assertEqual(str(self.app.limit_entry['state']), 'normal')
        self.app.similarity.set('Não')
        self.assertEqual(str(self.app.limit_entry['state']), 'disabled')

    def test_approximate_search_sends_limit_and_separates_wildcards(self):
        cases = (('PEDRO%', 'PEDRO'), ('%ANA%%SILVA%', 'ANA SILVA'), (' PEDRO  SILVA ', 'PEDRO SILVA'),
                 # Só curingas: o valor original segue para a API responder parâmetro inválido.
                 ('%%', '%%'))
        for name, expected in cases:
            with self.subTest(name=name):
                self.app.clear()
                self.app.fields['nome'].set(name)
                self.app.similarity.set('Sim')
                self.app.limit.set('20')
                with patch('app.search', return_value=payload()) as request:
                    self.app.submit()
                    self.finish()
                filters = request.call_args.args[1]
                self.assertEqual(filters['similar'], expected)
                self.assertEqual(filters['limit'], '20')
                self.assertNotIn('nome', filters)

    def test_similarity_without_name_does_not_send_limit(self):
        self.app.fields['uf'].set('RS')
        self.app.similarity.set('Sim')
        with patch('app.search', return_value=payload()) as request:
            self.app.submit()
            self.finish()
        filters = request.call_args.args[1]
        self.assertNotIn('limit', filters)
        self.assertNotIn('similar', filters)

    def test_invalid_limit_does_not_call_api(self):
        self.app.fields['nome'].set('PEDRO')
        self.app.similarity.set('Sim')
        for value in ('0', '101', 'abc', '', '1.5'):
            with self.subTest(value=value), patch('app.search') as request:
                self.app.limit.set(value)
                self.app.submit()
                request.assert_not_called()
                self.assertIn('entre 1 e 100', self.app.status.get())

    def test_loading_disables_limit_and_pagination_keeps_similarity(self):
        # Mudar o limite depois da busca não pode alterar a consulta das outras páginas.
        def delayed(api, filters, page):
            time.sleep(.1)
            return payload(page)
        self.app.fields['nome'].set('PEDRO%')
        self.app.similarity.set('Sim')
        self.app.limit.set('30')
        with patch('app.search', side_effect=delayed) as request:
            self.app.submit()
            self.assertEqual(str(self.app.limit_entry['state']), 'disabled')
            self.finish()
            self.assertEqual(str(self.app.limit_entry['state']), 'normal')
            self.app.limit.set('5')
            self.app.similarity.set('Não')
            self.app.next_button.invoke()
            self.finish()
        self.assertEqual(request.call_args.args[1]['limit'], '30')
        self.assertEqual(request.call_args.args[1]['similar'], 'PEDRO')
        self.assertEqual(self.app.page, 2)
        self.assertEqual(str(self.app.limit_entry['state']), 'disabled')

    def test_pagination_keeps_original_filters(self):
        # Editar UF depois da busca não pode mudar a consulta ao clicar em Próxima.
        self.app.fields['uf'].set('RS')
        with patch('app.search', side_effect=lambda api, filters, page: payload(page)) as request:
            self.app.submit()
            self.finish()
            self.app.fields['uf'].set('SC')
            self.app.next_button.invoke()
            self.finish()
            self.assertEqual(request.call_args.args[1]['uf'], 'RS')
            self.assertEqual(self.app.page, 2)
            self.app.previous_button.invoke()
            self.finish()
            self.assertEqual(self.app.page, 1)

    def test_loading_is_nonblocking_and_prevents_duplicate_requests(self):
        # Uma resposta atrasada permite conferir o botão bloqueado e a janela responsiva.
        def delayed(*args):
            time.sleep(.15)
            return payload()
        self.app.fields['uf'].set('RS')
        with patch('app.search', side_effect=delayed) as request:
            start = time.monotonic()
            self.app.submit()
            self.assertLess(time.monotonic() - start, .1)
            self.assertEqual(str(self.app.search_button['state']), 'disabled')
            self.app.submit()
            self.finish()
        self.assertEqual(request.call_count, 1)

    def test_error_and_recovery(self):
        self.app.fields['uf'].set('RS')
        with patch('app.search', side_effect=ApiError('Serviço indisponível')):
            self.app.submit()
            self.finish()
        self.assertIn('indisponível', self.app.status.get())
        self.assertEqual(str(self.app.search_button['state']), 'normal')
        with patch('app.search', return_value=payload()):
            self.app.submit()
            self.finish()
        self.assertTrue(self.app.table.get_children())

    def test_empty_result_and_clear(self):
        self.app.fields['uf'].set('RS')
        empty = {'dados': [], 'paginacao': {'pagina': 1, 'total_paginas': 0, 'total_registros': 0}}
        with patch('app.search', return_value=empty):
            self.app.submit()
            self.finish()
        self.assertIn('Nenhum servidor', self.app.status.get())
        self.assertEqual(str(self.app.next_button['state']), 'disabled')
        self.app.similarity.set('Sim')
        self.app.limit.set('7')
        self.app.clear_button.invoke()
        self.assertEqual(self.app.fields['uf'].get(), '')
        self.assertEqual(self.app.similarity.get(), 'Não')
        self.assertEqual(self.app.limit.get(), '100')
        self.assertEqual(str(self.app.limit_entry['state']), 'disabled')
        self.assertIn('começar', self.app.status.get())


if __name__ == '__main__':
    main()
