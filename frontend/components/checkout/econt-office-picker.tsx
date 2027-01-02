'use client'

import { useEffect, useState } from 'react'
import { Building2, CheckCircle2, Loader2, MapPin, Package, Search, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { fieldInputClass } from '@/components/form-field'
import { getEcontOffices, type EcontCity, type EcontOffice } from '@/lib/api/orders'
import { cn } from '@/lib/utils'

const QUICK_CITIES = ['Sofia', 'Plovdiv', 'Varna', 'Burgas', 'Ruse', 'Stara Zagora']

export function EcontOfficePicker({
  id,
  value,
  officeCode,
  onSelect,
  onManualChange,
  onBlur,
  disabled,
  invalid,
  describedBy,
}: {
  id: string
  value: string
  officeCode: string
  onSelect: (officeLabel: string, code: string) => void
  onManualChange: (value: string) => void
  onBlur: () => void
  disabled?: boolean
  invalid?: boolean
  describedBy?: string
}) {
  const [city, setCity] = useState('SOFIA')
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [cities, setCities] = useState<EcontCity[]>([])
  const [offices, setOffices] = useState<EcontOffice[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [unavailable, setUnavailable] = useState(false)
  const [editing, setEditing] = useState(!value)

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQuery(query.trim()), 250)
    return () => clearTimeout(t)
  }, [query])

  useEffect(() => {
    let active = true
    setLoading(true)

    getEcontOffices({
      city: city || undefined,
      search: debouncedQuery || undefined,
    })
      .then((res) => {
        if (!active) return
        setUnavailable(false)
        if (res.cities.length > 0) setCities(res.cities)
        setOffices(res.offices)
        setTotal(res.total)
      })
      .catch(() => {
        if (!active) return
        setUnavailable(true)
        setOffices([])
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [city, debouncedQuery])

  // Graceful fallback if Econt API is unreachable: plain manual text input
  if (unavailable) {
    return (
      <div className="flex flex-col gap-2">
        <Input
          id={id}
          name="econtOffice"
          value={value}
          onChange={(e) => onManualChange(e.target.value)}
          onBlur={onBlur}
          disabled={disabled}
          aria-invalid={invalid ? true : undefined}
          aria-describedby={describedBy}
          placeholder="Sofia – Mladost 4"
          className={fieldInputClass}
        />
        <p className="text-xs text-muted-foreground">
          Live office search is temporarily unavailable — type your city and Econt office name
          manually.
        </p>
      </div>
    )
  }

  // Selected office summary card
  if (value && !editing) {
    return (
      <div className="flex items-start justify-between gap-3 rounded-xl border border-success/40 bg-success-soft/50 p-3.5">
        <div className="flex min-w-0 gap-3">
          <CheckCircle2 className="mt-0.5 size-5 shrink-0 text-success" aria-hidden="true" />
          <div className="min-w-0">
            <p className="font-semibold text-navy">{value}</p>
            {officeCode && (
              <p className="text-xs text-muted-foreground">Econt office code: #{officeCode}</p>
            )}
          </div>
        </div>
        <Button
          type="button"
          variant="outline"
          size="sm"
          disabled={disabled}
          onClick={() => setEditing(true)}
        >
          Change
        </Button>
      </div>
    )
  }

  return (
    <div
      className={cn(
        'flex flex-col gap-3 rounded-xl border bg-background/60 p-3.5',
        invalid ? 'border-destructive' : 'border-input',
      )}
    >
      {/* Quick-pick major cities */}
      <div className="flex flex-wrap gap-1.5">
        {QUICK_CITIES.map((c) => {
          const active = city === c
          const label = c.charAt(0) + c.slice(1).toLowerCase()
          return (
            <button
              key={c}
              type="button"
              disabled={disabled}
              onClick={() => setCity(active ? '' : c)}
              className={cn(
                'min-h-8 rounded-full px-3 text-xs font-semibold transition-colors',
                active
                  ? 'bg-navy text-navy-foreground'
                  : 'bg-card text-navy ring-1 ring-border hover:bg-secondary',
              )}
            >
              {label}
            </button>
          )
        })}
      </div>

      {/* City selector + search input */}
      <div className="grid gap-2.5 sm:grid-cols-[180px_1fr]">
        <select
          aria-label="Filter Econt offices by city"
          value={city}
          onChange={(e) => setCity(e.target.value)}
          disabled={disabled}
          className="h-11 rounded-xl border border-input bg-card px-3 text-sm font-medium text-navy outline-none focus-visible:border-primary focus-visible:ring-4 focus-visible:ring-primary/15"
        >
          <option value="">All cities</option>
          {cities.map((c) => (
            <option key={c.name} value={c.name}>
              {c.name}
            </option>
          ))}
        </select>

        <div className="relative flex items-center">
          <Search
            className="pointer-events-none absolute left-3 size-4 text-muted-foreground"
            aria-hidden="true"
          />
          <Input
            id={id}
            type="search"
            enterKeyHint="search"
            autoCorrect="off"
            autoCapitalize="none"
            spellCheck={false}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onBlur={onBlur}
            disabled={disabled}
            aria-invalid={invalid ? true : undefined}
            aria-describedby={describedBy}
            placeholder="Search office, street or code (BG / EN)…"
            className="h-11 rounded-xl border-input bg-card pr-9 pl-9 text-sm text-navy shadow-none [&::-webkit-search-cancel-button]:hidden"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery('')}
              aria-label="Clear office search"
              className="absolute right-1.5 flex size-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-secondary hover:text-navy"
            >
              <X className="size-4" aria-hidden="true" />
            </button>
          )}
        </div>
      </div>

      {/* Results list */}
      <div className="max-h-56 overflow-y-auto rounded-xl border border-border bg-card">
        {loading ? (
          <div className="flex items-center justify-center gap-2 py-8 text-sm text-muted-foreground">
            <Loader2 className="size-4 animate-spin text-primary" aria-hidden="true" />
            Loading Econt offices…
          </div>
        ) : offices.length === 0 ? (
          <p className="px-4 py-6 text-center text-sm text-muted-foreground">
            No Econt offices matched. Try another city or neighborhood.
          </p>
        ) : (
          <ul className="divide-y divide-border" role="listbox" aria-label="Econt offices">
            {offices.map((o) => {
              const displayLabel = `${o.name_en} (${o.address || o.city_en})`
              const selected = officeCode === o.code
              return (
                <li key={o.code}>
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => {
                      onSelect(displayLabel, o.code)
                      setEditing(false)
                    }}
                    className={cn(
                      'flex w-full items-start gap-3 px-3.5 py-2.5 text-left transition-colors hover:bg-secondary/70 focus-visible:bg-secondary/70 focus-visible:outline-none',
                      selected && 'bg-accent/50',
                    )}
                  >
                    <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-lg bg-secondary text-primary">
                      {o.is_aps ? (
                        <Package className="size-4" aria-hidden="true" />
                      ) : (
                        <Building2 className="size-4" aria-hidden="true" />
                      )}
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-semibold text-navy">{o.name_en}</span>
                        <span className="rounded-full bg-secondary px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
                          {o.is_aps ? 'Econtomat' : 'Office'}
                        </span>
                      </div>
                      <p className="mt-0.5 flex items-center gap-1 text-xs text-muted-foreground">
                        <MapPin className="size-3 shrink-0" aria-hidden="true" />
                        <span className="truncate">{o.address || o.city_en}</span>
                      </p>
                    </div>
                  </button>
                </li>
              )
            })}
          </ul>
        )}
      </div>

      {!loading && total > offices.length && (
        <p className="text-xs text-muted-foreground">
          Showing {offices.length} of {total} offices — type a neighborhood or street to narrow
          down.
        </p>
      )}
    </div>
  )
}