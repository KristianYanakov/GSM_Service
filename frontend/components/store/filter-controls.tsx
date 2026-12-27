'use client'

import { Search, X } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'
import { cn } from '@/lib/utils'

export type Filters = {
  category: string
  type: 'all' | 'phones' | 'accessories'
  sort: 'newest' | 'price-asc' | 'price-desc'
  inStockOnly: boolean
}

export const categoryOptions = [
  { value: 'all', label: 'All categories' },
  { value: 'phones', label: 'Phones' },
  { value: 'cases', label: 'Cases' },
  { value: 'chargers', label: 'Chargers' },
  { value: 'accessories', label: 'Accessories' },
]

const sortOptions = [
  { value: 'newest', label: 'Newest' },
  { value: 'price-asc', label: 'Price: low to high' },
  { value: 'price-desc', label: 'Price: high to low' },
]

const typeOptions = [
  { value: 'all', label: 'All' },
  { value: 'phones', label: 'Phones' },
  { value: 'accessories', label: 'Accessories' },
] as const

const triggerClass =
  'h-11 data-[size=default]:h-11 w-full rounded-xl border-input bg-card px-3.5 text-[15px] font-medium text-navy md:w-52'

export function SearchInput({
  id,
  value,
  onChange,
  onClear,
  className,
}: {
  id: string
  value: string
  onChange: (v: string) => void
  onClear: () => void
  className?: string
}) {
  return (
    <div className={cn('relative flex items-center', className)}>
      <Search
        className="pointer-events-none absolute left-3.5 size-4.5 text-muted-foreground"
        aria-hidden="true"
      />
      <Input
        id={id}
        name="search"
        type="search"
        enterKeyHint="search"
        autoCorrect="off"
        autoCapitalize="none"
        spellCheck={false}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Search phones, cases, chargers…"
        aria-label="Search products"
        className="h-11 w-full rounded-xl border-input bg-card pr-10 pl-10 text-base text-navy shadow-none placeholder:text-muted-foreground/70 focus-visible:border-primary focus-visible:ring-4 focus-visible:ring-primary/15 [&::-webkit-search-cancel-button]:hidden"
      />
      {value && (
        <button
          type="button"
          onClick={onClear}
          aria-label="Clear search"
          className="absolute right-1.5 flex size-8 items-center justify-center rounded-lg text-muted-foreground transition-colors hover:bg-secondary hover:text-navy focus-visible:ring-2 focus-visible:ring-ring"
        >
          <X className="size-4" aria-hidden="true" />
        </button>
      )}
    </div>
  )
}

export function InStockCheckbox({
  id,
  checked,
  onChange,
  className,
}: {
  id: string
  checked: boolean
  onChange: (checked: boolean) => void
  className?: string
}) {
  return (
    <label
      htmlFor={id}
      className={cn(
        'inline-flex min-h-11 cursor-pointer items-center gap-2.5 rounded-xl border border-input bg-card px-3.5 text-[15px] font-medium text-navy transition-colors select-none hover:bg-secondary/60 has-[:focus-visible]:ring-4 has-[:focus-visible]:ring-ring/30',
        checked && 'border-primary/40 bg-accent/50',
        className,
      )}
    >
      <input
        id={id}
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        className="size-4.5 cursor-pointer rounded accent-primary outline-none"
      />
      <span>In stock only</span>
    </label>
  )
}

export function CategorySelect({
  value,
  onChange,
  id,
  options = categoryOptions,
}: {
  value: string
  onChange: (v: string) => void
  id: string
  options?: { value: string; label: string }[]
}) {
  return (
    <Select items={options} value={value} onValueChange={(v) => v && onChange(v)}>
      <SelectTrigger id={id} className={triggerClass} aria-label="Category">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {options.map((o) => (
          <SelectItem key={o.value} value={o.value} className="min-h-10">
            {o.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}

export function SortSelect({
  value,
  onChange,
  id,
}: {
  value: Filters['sort']
  onChange: (v: Filters['sort']) => void
  id: string
}) {
  return (
    <Select
      items={sortOptions}
      value={value}
      onValueChange={(v) => v && onChange(v as Filters['sort'])}
    >
      <SelectTrigger id={id} className={triggerClass} aria-label="Sort by">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {sortOptions.map((o) => (
          <SelectItem key={o.value} value={o.value} className="min-h-10">
            {o.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  )
}

export function TypeToggle({
  value,
  onChange,
  className,
}: {
  value: Filters['type']
  onChange: (v: Filters['type']) => void
  className?: string
}) {
  return (
    <ToggleGroup
      aria-label="Product type"
      value={[value]}
      onValueChange={(v) => v[0] && onChange(v[0] as Filters['type'])}
      spacing={1}
      className={cn('rounded-xl bg-secondary p-1', className)}
    >
      {typeOptions.map((o) => (
        <ToggleGroupItem
          key={o.value}
          value={o.value}
          className="h-9 flex-auto rounded-lg px-4 text-sm font-semibold text-muted-foreground hover:bg-card/60 hover:text-navy aria-pressed:bg-card aria-pressed:text-navy aria-pressed:shadow-soft data-pressed:bg-card data-pressed:text-navy data-pressed:shadow-soft"
        >
          {o.label}
        </ToggleGroupItem>
      ))}
    </ToggleGroup>
  )
}

export function FilterField({
  label,
  htmlFor,
  children,
}: {
  label: string
  htmlFor?: string
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={htmlFor} className="text-sm font-semibold text-navy">
        {label}
      </Label>
      {children}
    </div>
  )
}