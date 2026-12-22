export function firstInitial(name: string) {
  const letter = name.trim().match(/[A-Za-z0-9]/)?.[0];
  return (letter ?? "?").toUpperCase();
}

export function tossFace(name: string, rivalName: string) {
  const own = firstInitial(name);
  if (own !== firstInitial(rivalName)) return own;

  const pair = namePair(name);
  if (pair !== namePair(rivalName)) return pair;

  const compact = name.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  return compact.slice(0, 2) || own;
}

function namePair(name: string) {
  const words = name.trim().split(/\s+/).filter(Boolean);
  if (words.length >= 2) return `${firstInitial(words[0])}${firstInitial(words[words.length - 1])}`;
  const compact = name.replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  return compact.slice(0, 2) || firstInitial(name);
}
