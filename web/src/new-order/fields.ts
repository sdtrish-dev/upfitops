// Same rule as the API: 17 characters, never I, O or Q.
export const VIN_PATTERN = /^[A-HJ-NPR-Z0-9]{17}$/

export function cleanVin(value: string): string {
  return value.trim().toUpperCase()
}

/** One part per line, blank lines dropped, capped like the API (30 items, 80 characters). */
export function parseChecklist(text: string, received: boolean) {
  return text
    .split('\n')
    .map((line) => line.trim().slice(0, 80))
    .filter(Boolean)
    .slice(0, 30)
    .map((label) => ({ label, received }))
}

/** "parts_checklist.0.label" → "parts_checklist", to find the input to flag. */
export function topField(field: string | null | undefined): string | undefined {
  return field?.split('.')[0]
}
