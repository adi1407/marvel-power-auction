const MUTE_KEY = "mav-mute";

type Cue = "slam" | "raise" | "skip" | "tick" | "hammer" | "walkout" | "horn";

let context: AudioContext | null = null;

function audio(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const Ctor = window.AudioContext || (window as Window & { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
  if (!Ctor) return null;
  if (!context) context = new Ctor();
  if (context.state === "suspended") void context.resume();
  return context;
}

export function isMuted() {
  if (typeof window === "undefined") return false;
  return localStorage.getItem(MUTE_KEY) === "1";
}

export function setMuted(muted: boolean) {
  localStorage.setItem(MUTE_KEY, muted ? "1" : "0");
}

export function unlockAudio() {
  audio();
}

function tone(freq: number, duration: number, type: OscillatorType, gainValue: number, slide = 0) {
  const ctx = audio();
  if (!ctx || isMuted()) return;
  const now = ctx.currentTime;
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = type;
  osc.frequency.setValueAtTime(freq, now);
  if (slide) osc.frequency.exponentialRampToValueAtTime(Math.max(40, freq + slide), now + duration);
  gain.gain.setValueAtTime(gainValue, now);
  gain.gain.exponentialRampToValueAtTime(0.001, now + duration);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now);
  osc.stop(now + duration);
}

export function playCue(cue: Cue) {
  if (isMuted()) return;
  if (cue === "slam") {
    tone(90, 0.28, "sawtooth", 0.08, -40);
    tone(180, 0.18, "triangle", 0.05);
    return;
  }
  if (cue === "raise") {
    tone(420, 0.12, "square", 0.04, 80);
    return;
  }
  if (cue === "skip") {
    tone(240, 0.16, "triangle", 0.045, -90);
    return;
  }
  if (cue === "tick") {
    tone(880, 0.05, "square", 0.03);
    return;
  }
  if (cue === "walkout") {
    tone(196, 0.22, "sawtooth", 0.05, 40);
    tone(294, 0.28, "triangle", 0.05, 60);
    tone(392, 0.36, "square", 0.035);
    return;
  }
  if (cue === "horn") {
    tone(174, 0.45, "sawtooth", 0.07, 20);
    tone(261, 0.5, "square", 0.05, 30);
    tone(349, 0.55, "triangle", 0.04);
    return;
  }
  tone(140, 0.22, "square", 0.07, -70);
  tone(520, 0.12, "triangle", 0.04);
}
