import { type ApiServiceItem } from '@/lib/api/services'

export type ServiceCategory =
  | 'Screen Repair'
  | 'Battery'
  | 'Charging Port'
  | 'Water Damage'
  | 'Software'
  | (string & {})

export type Service = {
  id?: number
  name: string
  category: ServiceCategory
  description: string
  from: number
  turnaround: string
  featured?: boolean
}

export function adaptApiService(s: ApiServiceItem, index = 0): Service {
  return {
    id: s.id,
    name: s.name,
    category: s.category?.name || 'Other',
    description: s.description || '',
    from: typeof s.price_from === 'number' ? s.price_from : parseFloat(s.price_from) || 0,
    turnaround: s.turnaround_time || 'Same day',
    featured: typeof s.is_featured === 'boolean' ? s.is_featured : index < 3,
  }
}

export const faqs = [
  {
    q: 'Do I need an appointment?',
    a: 'No. Walk in any time during opening hours. If you call ahead we can reserve the part so your repair is faster.',
  },
  {
    q: 'Is the diagnosis free?',
    a: 'Yes. We diagnose every phone for free and tell you the exact price before any work starts.',
  },
  {
    q: 'What warranty do you give on repairs?',
    a: 'All repairs come with a 6-month warranty on parts and labor. Keep your receipt and bring the phone back if anything goes wrong.',
  },
  {
    q: 'Will I lose my data?',
    a: 'Most repairs do not affect your data. For software and water-damage repairs we always recommend a backup, and we can help you make one.',
  },
  {
    q: 'Which brands do you repair?',
    a: 'We repair all major brands including Apple, Samsung, Xiaomi, Huawei, Google and Motorola.',
  },
]