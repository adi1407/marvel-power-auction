export function championIsAdi(name: string | null | undefined) {
  if (!name) return false;
  const cleaned = name.trim();
  const letters = cleaned.toLocaleLowerCase().replace(/[^a-z0-9]/g, "");
  if (letters === "adi") return true;
  return cleaned
    .split(/\s+/)
    .map((part) => part.toLocaleLowerCase().replace(/[^a-z0-9]/g, ""))
    .includes("adi");
}

export function ratingsHideKey(code: string) {
  return `mav-hide-ratings-${code.toUpperCase()}`;
}
