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

export const LIMITE_PADRAO = 100
export const LIMITE_MAXIMO = 100

export interface SearchFormValues {
  cargo: string
  competenciaDe: string
  competenciaAte: string
  limite: string
  nome: string
  orgao: string
  similaridade: 'sim' | 'nao'
  situacao: string
  uf: string
}

// Melhoria progressiva: sem JavaScript o limite fica sempre habilitado e o
// servidor só o considera com similaridade Sim. Campo desabilitado não é enviado.
const limiteScript = `(function () {
  var similaridade = document.getElementById('similaridade');
  var limite = document.getElementById('limite');
  if (!similaridade || !limite) return;
  function sincronizar() { limite.disabled = similaridade.value !== 'sim'; }
  similaridade.addEventListener('change', sincronizar);
  window.addEventListener('pageshow', sincronizar);
  sincronizar();
})();`

export function SearchForm({ values }: { values?: SearchFormValues }) {
  return (
    <form
      aria-label="Filtros de busca"
      className="mt-8 grid min-w-0 gap-5 rounded-panel border border-border bg-canvas p-5 md:grid-cols-2 md:p-6"
      action="/busca"
      method="get"
    >
      <div className="min-w-0 md:col-span-2">
        <label className={labelClassName}>
          Nome
          <input
            aria-describedby="nome-ajuda"
            className={fieldClassName}
            defaultValue={values?.nome}
            name="nome"
            placeholder="Digite o nome"
            type="text"
          />
        </label>
        <p className="mt-2 text-sm leading-5 text-muted" id="nome-ajuda">
          Sem similaridade, o nome completo faz busca exata. Use % como curinga: PEDRO% busca nomes que começam com Pedro. Em %ANA%SILVA%, o primeiro % aceita texto antes de ANA, o do meio aceita texto entre ANA e SILVA e o último aceita texto depois de SILVA.
        </p>
      </div>

      <div className="min-w-0">
        <label className={labelClassName}>
          Usar similaridade
          <select
            aria-describedby="similaridade-ajuda"
            className={`${fieldClassName} cursor-pointer`}
            defaultValue={values?.similaridade ?? 'nao'}
            id="similaridade"
            name="similaridade"
          >
            <option value="nao">Não</option>
            <option value="sim">Sim</option>
          </select>
        </label>
        <p className="mt-2 text-sm leading-5 text-muted" id="similaridade-ajuda">
          Pode encontrar grafias próximas, como Pedro e Pedra. Quando ativada, o % é tratado como separador (PEDRO% vira PEDRO) e o resultado depende da proximidade com o nome digitado.
        </p>
      </div>

      <div className="min-w-0">
        <label className={labelClassName}>
          Limite de resultados
          <input
            aria-describedby="limite-ajuda"
            className={`${fieldClassName} disabled:cursor-not-allowed disabled:bg-canvas disabled:text-muted`}
            defaultValue={values?.limite ?? String(LIMITE_PADRAO)}
            id="limite"
            inputMode="numeric"
            max={LIMITE_MAXIMO}
            min={1}
            name="limite"
            step={1}
            type="number"
          />
        </label>
        <p className="mt-2 text-sm leading-5 text-muted" id="limite-ajuda">
          Máximo de nomes retornados pela busca aproximada, somando todas as páginas. De 1 a {LIMITE_MAXIMO}; só vale com similaridade Sim.
        </p>
      </div>

      <label className={labelClassName}>
        Cargo
        <input
          className={fieldClassName}
          defaultValue={values?.cargo}
          name="cargo"
          placeholder="Digite o cargo"
          type="text"
        />
      </label>

      <label className={labelClassName}>
        UF
        <select
          className={`${fieldClassName} cursor-pointer`}
          defaultValue={values?.uf ?? ''}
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
          defaultValue={values?.orgao}
          name="orgao"
          placeholder="Digite o órgão"
          type="text"
        />
      </label>

      <label className={labelClassName}>
        Situação na competência
        <select className={fieldClassName} name="situacao" defaultValue={values?.situacao ?? ''}>
          <option value="">Todas</option>
          <option value="ativo">Ativo</option>
          <option value="aposentado">Aposentado</option>
        </select>
      </label>

      <label className={labelClassName}>
        Competência inicial
        <input className={fieldClassName} name="competencia_de" defaultValue={values?.competenciaDe} type="month" pattern="[0-9]{4}-(0[1-9]|1[0-2])" placeholder="AAAA-MM" />
      </label>

      <label className={labelClassName}>
        Competência final
        <input className={fieldClassName} name="competencia_ate" defaultValue={values?.competenciaAte} type="month" pattern="[0-9]{4}-(0[1-9]|1[0-2])" placeholder="AAAA-MM" />
      </label>

      <div className="flex items-end justify-end md:col-span-2">
        <button
          className="min-h-12 w-full rounded-pill bg-primary px-6 py-3 text-[15px] font-semibold text-white transition-colors hover:bg-primary-hover focus:outline-none focus:ring-2 focus:ring-link focus:ring-offset-2 sm:w-auto"
          type="submit"
        >
          Buscar
        </button>
      </div>
      <script dangerouslySetInnerHTML={{ __html: limiteScript }} />
    </form>
  )
}
