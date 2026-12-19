export const services = ['Fiberglass repair', 'Painting & refinishing', 'Custom work', 'Industrial coatings', 'Something else'] as const;
export type QuoteFields = { name: string; email: string; phone: string; location: string; service: string; details: string; reference: string };

// A local handoff only: no origin request or application persistence.
export function prepareQuote(fields: QuoteFields): string {
  const limits = { name: 100, email: 254, phone: 40, location: 160, service: 80, details: 1500, reference: 160 };
  const clean = Object.fromEntries(Object.entries(limits).map(([key, limit]) => {
    const value = fields[key as keyof QuoteFields];
    if (typeof value !== 'string' || value.length > limit) throw new Error('Check the length of your project details.');
    return [key, value.trim()];
  })) as QuoteFields;
  if (!clean.name || !clean.location || !clean.details || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(clean.email)) throw new Error('Enter your name, email, project location and a short description.');
  if (!services.some((service) => service === clean.service)) throw new Error('Choose a type of work.');
  const body = [`Name: ${clean.name}`, `Email: ${clean.email}`, ...(clean.phone ? [`Phone: ${clean.phone}`] : []), `Project location: ${clean.location}`, `Type of work: ${clean.service}`, ...(clean.reference ? [`Reference gallery: ${clean.reference}`] : []), '', clean.details].join('\n');
  return `mailto:Lidersea@gmail.com?subject=${encodeURIComponent(`Project inquiry — ${clean.service}`)}&body=${encodeURIComponent(body)}`;
}
