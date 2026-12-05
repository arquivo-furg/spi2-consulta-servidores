interface PaginationProps {
  currentPage: number
  totalPages: number
  hrefForPage: (page: number) => string
}

const buttonClassName =
  'inline-flex items-center justify-center min-h-11 min-w-11 rounded-pill border border-primary px-4 text-sm font-semibold text-primary transition-colors hover:bg-primary hover:text-white focus:outline-none focus:ring-2 focus:ring-link focus:ring-offset-2'

export function Pagination({
  currentPage,
  totalPages,
  hrefForPage,
}: PaginationProps) {
  // Mostra até cinco páginas, deslocando a faixa quando chega perto do fim.
  const firstPage = Math.max(1, Math.min(currentPage - 2, totalPages - 4))
  const visiblePages = Math.min(5, totalPages)
  const pages = Array.from(
    { length: visiblePages },
    (_, index) => firstPage + index,
  )

  return (
    <nav
      aria-label="Paginação dos resultados"
      className="mt-5 grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center sm:justify-center"
    >
      {currentPage === 1 ? (
        <span aria-disabled="true" className={`${buttonClassName} w-full sm:w-auto pointer-events-none opacity-50`}>Anterior</span>
      ) : (
        <a className={`${buttonClassName} w-full sm:w-auto`} href={hrefForPage(currentPage - 1)}>Anterior</a>
      )}

      <div className="col-span-2 row-start-2 flex flex-wrap justify-center gap-2 sm:contents">
        {pages.map((page) => (
          <a
            aria-current={page === currentPage ? 'page' : undefined}
            aria-label={`Página ${page}`}
            className={`inline-flex items-center justify-center size-11 rounded-pill border text-sm font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-link focus:ring-offset-2 ${
              page === currentPage
                ? 'border-primary bg-primary text-white'
                : 'border-primary bg-surface text-primary hover:bg-primary-hover hover:text-white'
            }`}
            key={page}
            href={hrefForPage(page)}
          >
            {page}
          </a>
        ))}
      </div>

      {currentPage === totalPages ? (
        <span aria-disabled="true" className={`${buttonClassName} col-start-2 row-start-1 w-full sm:w-auto pointer-events-none opacity-50`}>Próxima</span>
      ) : (
        <a className={`${buttonClassName} col-start-2 row-start-1 w-full sm:w-auto`} href={hrefForPage(currentPage + 1)}>Próxima</a>
      )}
    </nav>
  )
}
