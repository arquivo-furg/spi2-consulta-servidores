import type { FormEvent } from 'react'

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

export interface SearchFormValues {
  cargo: string
  competenciaDe: string
  competenciaAte: string
  limite: string
  modoNome: 'exata' | 'similar'
  nome: string
  orgao: string
  situacao: string
  uf: string
}

interface SearchFormProps {
  isLoading: boolean
  onSearch: (values: SearchFormValues) => void
}

export function SearchForm({ isLoading, onSearch }: SearchFormProps) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // React recebe os filtros juntos; o envio HTTP fica no componente principal.
    event.preventDefault()
    const formData = new FormData(event.currentTarget)
    onSearch({
      cargo: String(formData.get('cargo') ?? ''),
      competenciaDe: String(formData.get('competencia_de') ?? ''),
      competenciaAte: String(formData.get('competencia_ate') ?? ''),
      limite: String(formData.get('limite') ?? ''),
      modoNome:
        formData.get('modoNome') === 'similar' ? 'similar' : 'exata',
      nome: String(formData.get('nome') ?? ''),
      orgao: String(formData.get('orgao') ?? ''),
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
      <label className={labelClassName}>
        Nome
        <input
          className={fieldClassName}
          name="nome"
          placeholder="Digite o nome"
          type="text"
        />
      </label>

      <label className={labelClassName}>
        Tipo de busca por nome
        <select
          className={`${fieldClassName} cursor-pointer`}
          defaultValue="exata"
          name="modoNome"
        >
          <option value="exata">Exata</option>
          <option value="similar">Similaridade</option>
        </select>
      </label>

      <label className={labelClassName}>
        Limite da busca por similaridade
        <input
          className={fieldClassName}
          defaultValue="100"
          max="100"
          min="1"
          name="limite"
          type="number"
        />
      </label>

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

      <div className="flex items-end justify-end">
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
