import { renderToStaticMarkup } from 'react-dom/server'
import { AppLayout } from './components/AppLayout'
import { Pagination } from './components/Pagination'
import { ResultsList, type Servidor } from './components/ResultsList'
import {
  LIMITE_MAXIMO,
  LIMITE_PADRAO,
  SearchForm,
  type SearchFormValues,
} from './components/SearchForm'

const PAGE_SIZE = 10

interface ApiResponse {
  sucesso: boolean
  mensagem: string
  dados: Servidor[] | null
  paginacao?: {
    pagina: number
    tamanho_pagina: number
    total_registros: number
    total_paginas: number
  }
}

function isServidor(payload: unknown): payload is Servidor {
  if (!payload || typeof payload !== 'object') {
    return false
  }

  const candidate = payload as Partial<Servidor>

  return (
    typeof candidate.id === 'number' &&
    typeof candidate.nome === 'string' &&
    typeof candidate.cargo === 'string' &&
    (typeof candidate.uf === 'string' || candidate.uf === null) &&
    typeof candidate.orgao === 'string' &&
    (candidate.situacao === undefined || ['ativo', 'aposentado'].includes(candidate.situacao)) &&
    (candidate.competencia === undefined || (typeof candidate.competencia === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(candidate.competencia))) &&
    (candidate.valor_liquido == null || (typeof candidate.valor_liquido === 'string' && /^-?\d+\.\d{2}$/.test(candidate.valor_liquido))) &&
    (candidate.tipo_aposentadoria == null || typeof candidate.tipo_aposentadoria === 'string')
  )
}

function isPagination(payload: unknown): payload is ApiResponse['paginacao'] {
  if (!payload || typeof payload !== 'object') {
    return false
  }

  const candidate = payload as NonNullable<ApiResponse['paginacao']>

  return (
    typeof candidate.pagina === 'number' &&
    typeof candidate.tamanho_pagina === 'number' &&
    typeof candidate.total_registros === 'number' &&
    typeof candidate.total_paginas === 'number'
  )
}

// O JSON vem de fora do TypeScript; conferir o formato antes de usar na tela.
function isApiResponse(payload: unknown): payload is ApiResponse {
  if (!payload || typeof payload !== 'object') {
    return false
  }

  const candidate = payload as Partial<ApiResponse>

  if (
    typeof candidate.sucesso !== 'boolean' ||
    typeof candidate.mensagem !== 'string' ||
    !('dados' in candidate) ||
    (candidate.paginacao !== undefined &&
      !isPagination(candidate.paginacao))
  ) {
    return false
  }

  return candidate.sucesso
    ? Array.isArray(candidate.dados) && candidate.dados.every(isServidor)
    : candidate.dados === null
}

async function buscarServidores(page: number, values: SearchFormValues, apiBaseUrl: string) {
  const searchParams = new URLSearchParams()

  if (values.nome) {
    if (values.similaridade === 'sim') {
      // % vira separador para que PEDRO% também use a busca aproximada (pg_trgm).
      // Só curingas: envia o original para a API recusar como entrada inválida.
      const semCuringas = values.nome.replace(/%/g, ' ').trim().replace(/\s+/g, ' ')
      searchParams.set('similar', semCuringas || values.nome)
      searchParams.set('limit', values.limite)
    } else if (values.nome.includes('%')) {
      // Padrão com curinga (ILIKE na API), com o limite padrão do backend.
      searchParams.set('similar', values.nome)
    } else {
      searchParams.set('nome', values.nome)
    }
  }

  const exactFilters = [
    ['cargo', values.cargo],
    ['uf', values.uf],
    ['orgao', values.orgao],
    ['situacao', values.situacao],
    ['competencia_de', values.competenciaDe],
    ['competencia_ate', values.competenciaAte],
  ]

  for (const [parameter, value] of exactFilters) {
    if (value) {
      searchParams.set(parameter, value)
    }
  }

  searchParams.set('page', String(page))
  searchParams.set('page_size', String(PAGE_SIZE))

  let response: Response

  try {
    response = await fetch(new URL(`/api/servidores?${searchParams}`, apiBaseUrl), {
      signal: AbortSignal.timeout(65_000),
    })
  } catch {
    throw new Error('Não foi possível conectar ao serviço de dados.')
  }

  let payload: unknown

  try {
    payload = await response.json()
  } catch {
    throw new Error('O serviço retornou uma resposta inválida.')
  }

  if (!isApiResponse(payload)) {
    throw new Error('O serviço retornou uma resposta inválida.')
  }

  // Busca sem registros vira lista vazia; página inexistente continua sendo erro.
  if (
    response.status === 404 &&
    !payload.sucesso &&
    payload.mensagem !== 'pagina inexistente'
  ) {
    return {
      resultados: [],
      totalPaginas: 0,
      totalResultados: 0,
    }
  }

  if (!response.ok || !payload.sucesso) {
    throw new Error(payload.mensagem || 'Não foi possível concluir a busca.')
  }

  return {
    resultados: payload.dados ?? [],
    totalPaginas: payload.paginacao?.total_paginas ?? 0,
    totalResultados: payload.paginacao?.total_registros ?? 0,
  }
}

function isLimiteValido(limite: string) {
  return /^[1-9][0-9]*$/.test(limite) && Number(limite) <= LIMITE_MAXIMO
}

function readFilters(query: URLSearchParams): SearchFormValues {
  const similaridade = query.get('similaridade') === 'sim' ? 'sim' : 'nao'
  const limite = query.get('limite')?.trim() || String(LIMITE_PADRAO)

  return {
    similaridade,
    // Sem similaridade o limite é ignorado; não reexibir valor inválido que travaria o envio sem JS.
    limite: similaridade === 'nao' && !isLimiteValido(limite) ? String(LIMITE_PADRAO) : limite,
    nome: query.get('nome') ?? '',
    cargo: query.get('cargo') ?? '',
    uf: query.get('uf') ?? '',
    orgao: query.get('orgao') ?? '',
    situacao: query.get('situacao') ?? '',
    competenciaDe: query.get('competencia_de') ?? '',
    competenciaAte: query.get('competencia_ate') ?? '',
  }
}

export async function renderPage(query?: URLSearchParams, apiBaseUrl = 'http://localhost:8000') {
  const filtros = query && readFilters(query)
  const page = query?.get('page') ?? '1'
  const paginaAtual = /^[1-9][0-9]*$/.test(page) ? Number(page) : 1
  let resultados: Servidor[] = []
  let totalPaginas = 0
  let totalResultados = 0
  let mensagemErro: string | null = null

  if (filtros) {
    const { nome, cargo, uf, orgao, situacao, competenciaDe, competenciaAte } = filtros
    if (![nome, cargo, uf, orgao, situacao, competenciaDe, competenciaAte].some(value => value.trim())) {
      mensagemErro = 'Informe ao menos um filtro para realizar a busca.'
    } else if (filtros.similaridade === 'sim' && !isLimiteValido(filtros.limite)) {
      mensagemErro = `Informe um limite de resultados entre 1 e ${LIMITE_MAXIMO}.`
    } else {
      try {
        const resposta = await buscarServidores(paginaAtual, filtros, apiBaseUrl)
        resultados = resposta.resultados
        totalPaginas = resposta.totalPaginas
        totalResultados = resposta.totalResultados
      } catch (error) {
        mensagemErro = error instanceof Error ? error.message : 'Não foi possível concluir a busca.'
      }
    }
  }

  return renderToStaticMarkup(
    <AppLayout>
      <section
        aria-labelledby="page-title"
        className="rounded-panel border border-border bg-surface p-4 sm:p-8"
      >
        <p className="text-sm font-semibold uppercase tracking-wide text-link">
          Consulta pública
        </p>
        <h1
          id="page-title"
          className="mt-2 text-2xl font-semibold leading-tight sm:text-3xl"
        >
          Dados de pessoal do Executivo Federal
        </h1>
        <p className="mt-4 max-w-3xl text-[15px] leading-6 text-body sm:text-base sm:leading-7">
          Consulte informações de aposentados, carreiras e cargos em uma
          interface simples e organizada.
        </p>
        <SearchForm values={filtros} />
      </section>
      <ResultsList
        errorMessage={mensagemErro}
        hasSearched={filtros !== undefined}
        isLoading={false}
        resultados={resultados}
        totalResultados={totalResultados}
      />
      {filtros && !mensagemErro && totalPaginas > 1 && (
        <Pagination
          currentPage={paginaAtual}
          hrefForPage={(page) => {
            // Mantém nome, similaridade e limite; o limite só importa com similaridade Sim.
            const params = new URLSearchParams(query)
            if (filtros.similaridade !== 'sim') {
              params.delete('limite')
            }
            params.set('page', String(page))
            return `/busca?${params}`
          }}
          totalPages={totalPaginas}
        />
      )}
    </AppLayout>
  )
}
