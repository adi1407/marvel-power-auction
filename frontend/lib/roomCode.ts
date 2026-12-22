const CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

export function invitePath(code: string) {
  return `/join?code=${code.trim().toUpperCase()}`;
}

export function extractRoomCode(raw: string) {
  const text = raw.trim().toUpperCase();
  if (!text) return "";

  const fromQuery = text.match(/[?&]CODE=([A-Z0-9]{6})/);
  if (fromQuery && isRoomCode(fromQuery[1])) return fromQuery[1];

  const fromPath = text.match(/\/(?:JOIN|ROOM)\/([A-Z0-9]{6})(?:\/|$|\?)/);
  if (fromPath && isRoomCode(fromPath[1])) return fromPath[1];

  const compact = text.replace(/[^A-Z0-9]/g, "");
  if (isRoomCode(compact)) return compact;

  const tokens = text.match(/[A-Z0-9]{6}/g) ?? [];
  return tokens.find((token) => isRoomCode(token)) ?? "";
}

function isRoomCode(value: string) {
  return value.length === 6 && [...value].every((char) => CODE_ALPHABET.includes(char));
}
