'use client'

import { useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight, Loader2, SlidersHorizontal, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { ProductCard } from '@/components/product-card'
import { EmptyState } from '@/components/empty-state'
import { Notice } from '@/components/notice'
import {
  CategorySelect,
  FilterField,
  InStockCheckbox,
  SearchInput,
  SortSelect,
  TypeToggle,
  categoryOptions,
  type Filters,
} from '@/components/store/filter-controls'
import { getCategories, getProducts } from '@/lib/api/catalog'
import { adaptApiProduct, type Product } from '@/lib/products'
import { cn } from '@/lib/utils'

const PAGE_SIZE = 12 // must match Django REST_FRAMEWORK.PAGE_SIZE
const defaults: Filters = { category: 'all', type: 'all', sort: 'newest', inStockOnly: false }

const SORT_TO_ORDERING: Record<Filters['sort'], string> = {
  newest: '-created_at',
  'price-asc': 'price',
  'price-desc': '-price',
}

export function StoreCatalog({
  initialCategory,
  initialSearch,
}: {
  initialCategory?: string
  initialSearch?: string
}) {
  const [filters, setFilters] = useState<Filters>({
    ...defaults,
    category: initialCategory || 'all',
  })
  const [searchInput, setSearchInput] = useState(initialSearch || '')
  const [debouncedSearch, setDebouncedSearch] = useState((initialSearch || '').trim())
  const [visibleProducts, setVisibleProducts] = useState<Product[]>([])
  const [totalCount, setTotalCount] = useState(0)
  const [catOptions, setCatOptions] = useState(categoryOptions)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [page, setPage] = useState(1)
  const [sheetOpen, setSheetOpen] = useState(false)

  // Debounce search text by 300ms so we don't fire a request on every keystroke
  useEffect(() => {
    const timer = setTimeout(() => {
      const next = searchInput.trim()
      setDebouncedSearch((prev) => {
        if (prev !== next) setPage(1)
        return next
      })
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  useEffect(() => {
    getCategories()
      .then((cats) => {
        if (cats.length > 0) {
          setCatOptions([
            { value: 'all', label: 'All categories' },
            ...cats.map((c) => ({ value: c.slug, label: c.name })),
          ])
        }
      })
      .catch(() => {
        // Keep default "All categories" option
      })
  }, [])

  useEffect(() => {
    let active = true
    setLoading(true)
    setError(null)

    const apiParams: Record<string, string | number | boolean | undefined> = {
      page,
      ordering: SORT_TO_ORDERING[filters.sort],
    }
    if (filters.category !== 'all') apiParams.category = filters.category
    if (filters.type === 'phones') apiParams.type = 'phone'
    if (filters.type === 'accessories') apiParams.type = 'accessory'
    if (filters.inStockOnly) apiParams.in_stock = true
    if (debouncedSearch) apiParams.search = debouncedSearch

    getProducts(apiParams)
      .then((res) => {
        if (!active) return
        setVisibleProducts(res.results.map((p, idx) => adaptApiProduct(p, idx)))
        setTotalCount(res.count)
      })
      .catch(() => {
        if (!active) return
        setError('Could not load products right now. Please try again in a moment.')
        setVisibleProducts([])
        setTotalCount(0)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [filters.category, filters.type, filters.sort, filters.inStockOnly, debouncedSearch, page])

  const update = (patch: Partial<Filters>) => {
    setFilters((f) => ({ ...f, ...patch }))
    setPage(1)
  }

  const clear = () => {
    setFilters(defaults)
    setSearchInput('')
    setDebouncedSearch('')
    setPage(1)
  }

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const next = searchInput.trim()
    if (next !== debouncedSearch) {
      setDebouncedSearch(next)
      setPage(1)
    }
  }

  const pageCount = Math.max(1, Math.ceil(totalCount / PAGE_SIZE))
  const filterDrawerCount =
    Number(filters.category !== 'all') +
    Number(filters.type !== 'all') +
    Number(filters.inStockOnly)
  const activeCount = filterDrawerCount + Number(Boolean(debouncedSearch))

  return (
    <div className="container-page flex flex-col gap-6 pb-16 md:pb-24">
      <search aria-label="Search and filter products">
        {/* Desktop bar */}
        <form
          onSubmit={handleSearchSubmit}
          className="hidden flex-col gap-4 rounded-2xl bg-card p-4 shadow-soft ring-1 ring-border/60 md:flex"
        >
          <div className="flex flex-wrap items-center justify-between gap-4">
            <SearchInput
              id="search-desktop"
              value={searchInput}
              onChange={setSearchInput}
              onClear={() => {
                setSearchInput('')
                setDebouncedSearch('')
                setPage(1)
              }}
              className="min-w-64 flex-1"
            />
            <InStockCheckbox
              id="in-stock-desktop"
              checked={filters.inStockOnly}
              onChange={(inStockOnly) => update({ inStockOnly })}
            />
          </div>
          <div className="flex flex-wrap items-end justify-between gap-4 border-t pt-4">
            <div className="flex flex-wrap items-end gap-4">
              <FilterField label="Category" htmlFor="category-desktop">
                <CategorySelect
                  id="category-desktop"
                  options={catOptions}
                  value={filters.category}
                  onChange={(category) => update({ category })}
                />
              </FilterField>
              <FilterField label="Product type">
                <TypeToggle value={filters.type} onChange={(type) => update({ type })} />
              </FilterField>
            </div>
            <FilterField label="Sort by" htmlFor="sort-desktop">
              <SortSelect
                id="sort-desktop"
                value={filters.sort}
                onChange={(sort) => update({ sort })}
              />
            </FilterField>
          </div>
        </form>

        {/* Mobile bar: search always visible + Filters drawer */}
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2.5 md:hidden">
          <SearchInput
            id="search-mobile"
            value={searchInput}
            onChange={setSearchInput}
            onClear={() => {
              setSearchInput('')
              setDebouncedSearch('')
              setPage(1)
            }}
            className="flex-1"
          />
          <Sheet open={sheetOpen} onOpenChange={setSheetOpen}>
            <SheetTrigger render={<Button type="button" variant="outline" className="shrink-0" />}>
              <SlidersHorizontal aria-hidden="true" />
              Filters
              {filterDrawerCount > 0 && (
                <span className="flex size-5 items-center justify-center rounded-full bg-primary text-xs text-primary-foreground">
                  {filterDrawerCount}
                </span>
              )}
            </SheetTrigger>
            <SheetContent side="bottom" className="max-h-[85dvh] gap-0 rounded-t-3xl bg-card p-0">
              <div className="mx-auto mt-3 h-1.5 w-10 rounded-full bg-border" aria-hidden="true" />
              <div className="flex items-center justify-between px-5 pt-3 pb-2">
                <SheetTitle className="text-xl font-bold text-navy">Filters</SheetTitle>
              </div>
              <div className="flex flex-col gap-5 overflow-y-auto px-5 py-4">
                <InStockCheckbox
                  id="in-stock-mobile"
                  checked={filters.inStockOnly}
                  onChange={(inStockOnly) => update({ inStockOnly })}
                  className="w-full"
                />
                <FilterField label="Product type">
                  <TypeToggle
                    className="w-full"
                    value={filters.type}
                    onChange={(type) => update({ type })}
                  />
                </FilterField>
                <FilterField label="Category" htmlFor="category-mobile">
                  <CategorySelect
                    id="category-mobile"
                    options={catOptions}
                    value={filters.category}
                    onChange={(category) => update({ category })}
                  />
                </FilterField>
                <FilterField label="Sort by" htmlFor="sort-mobile">
                  <SortSelect
                    id="sort-mobile"
                    value={filters.sort}
                    onChange={(sort) => update({ sort })}
                  />
                </FilterField>
              </div>
              <div className="flex gap-3 border-t p-4">
                <Button type="button" variant="outline" size="lg" className="flex-1" onClick={clear}>
                  Clear all
                </Button>
                <Button type="button" size="lg" className="flex-[2]" onClick={() => setSheetOpen(false)}>
                  Show {totalCount} {totalCount === 1 ? 'result' : 'results'}
                </Button>
              </div>
            </SheetContent>
          </Sheet>
        </form>
      </search>

      {error && (
        <Notice tone="warning" title="Connection Notice">
          {error}
        </Notice>
      )}

      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground" aria-live="polite">
          <span className="font-semibold text-navy">{totalCount}</span>{' '}
          {totalCount === 1 ? 'product' : 'products'}
          {debouncedSearch ? ` for "${debouncedSearch}"` : ''}
        </p>
        {activeCount > 0 && (
          <Button variant="link" size="sm" onClick={clear}>
            <X aria-hidden="true" />
            Clear filters
          </Button>
        )}
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 className="size-8 animate-spin text-primary" />
        </div>
      ) : visibleProducts.length === 0 ? (
        <EmptyState
          image="/images/illustration-no-results.png"
          title="No products found"
          description="We couldn't find anything matching your search or filters. Try different keywords or clear the filters."
        >
          <Button size="lg" onClick={clear}>
            Clear filters
          </Button>
        </EmptyState>
      ) : (
        <>
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 md:gap-5 lg:grid-cols-4">
            {visibleProducts.map((p) => (
              <li key={p.slug} className="flex">
                <ProductCard product={p} className="w-full" />
              </li>
            ))}
          </ul>
          {pageCount > 1 && <Pager page={page} pageCount={pageCount} onChange={setPage} />}
        </>
      )}
    </div>
  )
}

function Pager({
  page,
  pageCount,
  onChange,
}: {
  page: number
  pageCount: number
  onChange: (p: number) => void
}) {
  const go = (p: number) => {
    onChange(p)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  return (
    <nav aria-label="Pagination" className="flex items-center justify-center gap-2 pt-4">
      <Button
        variant="outline"
        size="icon"
        onClick={() => go(page - 1)}
        disabled={page === 1}
        aria-label="Previous page"
      >
        <ChevronLeft aria-hidden="true" />
      </Button>
      {Array.from({ length: pageCount }, (_, i) => i + 1).map((n) => (
        <Button
          key={n}
          variant={n === page ? 'navy' : 'ghost'}
          size="icon"
          aria-current={n === page ? 'page' : undefined}
          aria-label={`Page ${n}`}
          onClick={() => go(n)}
          className={cn(n !== page && 'text-muted-foreground')}
        >
          {n}
        </Button>
      ))}
      <Button
        variant="outline"
        size="icon"
        onClick={() => go(page + 1)}
        disabled={page === pageCount}
        aria-label="Next page"
      >
        <ChevronRight aria-hidden="true" />
      </Button>
    </nav>
  )
}