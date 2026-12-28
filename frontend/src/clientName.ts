// Display only. Preserve the source name for matching, edits and synchronization.
export function clientName(name: string) {
  return "Show Timer · " + name.replace(/^(?:show[ -]timer\s*·\s*)+/i, "");
}
