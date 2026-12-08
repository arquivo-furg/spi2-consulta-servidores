import { useState, type FormEvent } from 'react'

const fieldClassName =
  'mt-2 min-h-12 min-w-0 w-full rounded-lg border border-border bg-surface px-4 py-3 text-[15px] font-normal text-body outline-none transition-colors placeholder:text-muted hover:border-disabled focus:border-link focus:ring-2 focus:ring-link/20'

const labelClassName = 'block min-w-0 text-[15px] font-semibold text-primary'

const estados = [
  'AC',
  'AL',
  'AP',
  'AM',
  'BA',
  'CE',
  'DF',
  'ES',
  'GO',
  'MA',
  'MT',
  'MS',
  'MG',
  'PA',
  'PB',
  'PR',
  'PE',
  'PI',
  'RJ',
  'RN',
  'RS',
  'RO',
  'RR',
  'SC',
  'SP',
  'SE',
  'TO',
]

export const LIMITE_PADRAO = '100'

export interface SearchFormValues {
  cargo: string
  competenciaDe: string
  competenciaAte: string
  limite: string
  nome: string
  orgao: string
  similaridade: boolean
  situacao: string
  uf: string
}

interface SearchFormProps {
  isLoading: boolean
  onSearch: (values: SearchFormValues) => void
}

export function SearchForm({ isLoading, onSearch }: SearchFormProps) {
  const [similaridade, setSimilaridade] = useState(false)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // React recebe os filtros juntos; o envio HTTP fica no componente principal.
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    onSearch({
      cargo: String(formData.get('cargo') ?? ''),
      competenciaDe: String(formData.get('competencia_de') ?? ''),
      competenciaAte: String(formData.get('competencia_ate') ?? ''),
      // Campo desabilitado não entra no FormData; o padrão só é usado com similaridade.
      limite: String(formData.get('limit') ?? LIMITE_PADRAO),
      nome: String(formData.get('nome') ?? ''),
      orgao: String(formData.get('orgao') ?? ''),
      similaridade,
      situacao: String(formData.get('situacao') ?? ''),
      uf: String(formData.get('uf') ?? ''),
    })
  }

  return (
    <form
      aria-label="Filtros de busca"
      aria-busy={isLoading}
      className="mt-8 grid min-w-0 gap-5 rounded-panel border border-border bg-canvas p-5 md:grid-cols-2 md:p-6"
      onSubmit={handleSubmit}
    >
      <div className="min-w-0 md:col-span-2">
        <label className={labelClassName}>
          Nome
          <input
            aria-describedby="nome-ajuda"
            className={fieldClassName}
            name="nome"
            placeholder="Digite o nome"
            type="text"
          />
        </label>
        <p id="nome-ajuda" className="mt-2 text-xs leading-5 text-muted sm:text-sm">
          Com Usar similaridade em Não, digite o nome completo para busca exata.
          Use % como curinga: PEDRO% busca nomes que começam com Pedro.
          %ANA%SILVA% aceita texto antes de ANA, entre ANA e SILVA e depois de SILVA.
        </p>
      </div>

      <div className="min-w-0">
        <label className={labelClassName}>
          Usar similaridade
          <select
            aria-describedby="similaridade-ajuda"
            className={`${fieldClassName} cursor-pointer`}
            name="similaridade"
            onChange={(event) => setSimilaridade(event.target.value === 'sim')}
            value={similaridade ? 'sim' : 'nao'}
          >
            <option value="nao">Não</option>
            <option value="sim">Sim</option>
          </select>
        </label>
        <p id="similaridade-ajuda" className="mt-2 text-xs leading-5 text-muted sm:text-sm">
          Pode encontrar grafias próximas, como Pedro e Pedra. Quando ativada,
          o % é tratado como separador e o resultado depende da proximidade
          entre os nomes.
        </p>
      </div>

      <div className="min-w-0">
        <label className={labelClassName}>
          Limite de resultados
          <input
            aria-describedby="limite-ajuda"
            className={`${fieldClassName} disabled:cursor-not-allowed disabled:bg-canvas disabled:text-muted`}
            defaultValue={LIMITE_PADRAO}
            disabled={!similaridade}
            inputMode="numeric"
            max={100}
            min={1}
            name="limit"
            required
            step={1}
            type="number"
          />
        </label>
        <p id="limite-ajuda" className="mt-2 text-xs leading-5 text-muted sm:text-sm">
          Máximo de nomes retornados pela busca aproximada, somando todas as páginas.
        </p>
      </div>

      <label className={labelClassName}>
        Cargo
        <input
          className={fieldClassName}
          name="cargo"
          placeholder="Digite o cargo"
          type="text"
        />
      </label>

      <label className={labelClassName}>
        UF
        <select
          className={`${fieldClassName} cursor-pointer`}
          defaultValue=""
          name="uf"
        >
          <option value="">Selecione a UF</option>
          {estados.map((estado) => (
            <option key={estado} value={estado}>
              {estado}
            </option>
          ))}
        </select>
      </label>

      <label className={labelClassName}>
        Órgão
        <input
          className={fieldClassName}
          name="orgao"
          placeholder="Digite o órgão"
          type="text"
        />
      </label>

      <label className={labelClassName}>
        Situação na competência
        <select className={fieldClassName} name="situacao" defaultValue="">
          <option value="">Todas</option>
          <option value="ativo">Ativo</option>
          <option value="aposentado">Aposentado</option>
        </select>
      </label>

      <label className={labelClassName}>
        Competência inicial
        <input className={fieldClassName} name="competencia_de" type="month" pattern="[0-9]{4}-(0[1-9]|1[0-2])" placeholder="AAAA-MM" />
      </label>

      <label className={labelClassName}>
        Competência final
        <input className={fieldClassName} name="competencia_ate" type="month" pattern="[0-9]{4}-(0[1-9]|1[0-2])" placeholder="AAAA-MM" />
      </label>

      <div className="flex items-end justify-end md:col-span-2">
        <button
          className="min-h-12 w-full rounded-pill bg-primary px-6 py-3 text-[15px] font-semibold text-white transition-colors hover:bg-primary-hover focus:outline-none focus:ring-2 focus:ring-link focus:ring-offset-2 disabled:cursor-wait disabled:bg-disabled sm:w-auto"
          disabled={isLoading}
          type="submit"
        >
          {isLoading ? 'Buscando...' : 'Buscar'}
        </button>
      </div>
    </form>
  )
}
