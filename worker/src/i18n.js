// Reader languages (Step 9). Every string a user reads lives in config/i18n/<lang>.json (one file
// per language); config/languages.json says which languages are enabled. A missing key falls back
// to English. Pure functions, no Intl (costly on a cold Worker): plural rules and times by hand.
// The Admin tab and the owner's health alerts stay English (owner only).
import LANGS from "../../config/languages.json" with { type: "json" };
import EN from "../../config/i18n/en.json" with { type: "json" };
import RU from "../../config/i18n/ru.json" with { type: "json" };

export { LANGS };
export const DICTS = { en: EN, ru: RU };   // the order users see (Step 21: French and Armenian removed)

// Owner rule: never an em dash (nor an en dash, a figure dash or a horizontal bar), in any language.
export const FORBIDDEN = /[\u2012-\u2015]/;

// The owner rule applied to a text: a spaced long dash becomes a comma, any other a hyphen.
export const noDashes = (s) => String(s ?? "").replace(/\s+[\u2012-\u2015]\s+/g, ", ").replace(/[\u2012-\u2015]/g, "-");

// Multi-line text a person wrote (an announcement, a reader's feedback): \r\n as \n, no control
// characters except new lines, at most two line breaks in a row, trimmed.
export const keepLines = (s) => String(s ?? "").replace(/\r\n?/g, "\n")
  .replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, "").replace(/\n{3,}/g, "\n\n").trim();

const lookup = (dict, key) => {
  let v = dict;
  for (const k of key.split(".")) v = v == null ? undefined : v[k];
  return v;
};

// The value for `key` in `lang`, else in English.
export function raw(lang, key) {
  return lookup(DICTS[lang] ?? EN, key) ?? lookup(EN, key);
}

// Only what `lang` itself defines (no English fallback).
export function own(lang, key) {
  return lookup(DICTS[lang] ?? {}, key);
}

export function fill(s, vars = {}) {
  return String(s).replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
}

export function t(lang, key, vars) {
  const v = raw(lang, key);
  return typeof v === "string" ? fill(v, vars) : key;
}

// CLDR plural categories for the forms our dictionaries use: Russian one/few/many
// (1 история, 2 истории, 5 историй, 11 историй, 21 история), English one for 1 only.
export function pluralCategory(lang, n) {
  const i = Math.abs(Math.trunc(n));
  if (lang === "ru") {
    const a = i % 10, b = i % 100;
    if (a === 1 && b !== 11) return "one";
    if (a >= 2 && a <= 4 && (b < 12 || b > 14)) return "few";
    return "many";
  }
  return i === 1 ? "one" : "other";
}

// forms = {one, few, many, other}; the right one for n, filled with vars (and {count}).
export function plural(lang, n, key, vars = {}) {
  const forms = raw(lang, key) ?? {};
  const cat = pluralCategory(lang, n);
  const s = forms[cat] ?? forms.other ?? forms.many ?? forms.one ?? key;
  return fill(s, { count: n, ...vars });
}

export const isEnabled = (lang) => LANGS.enabled.includes(lang);

// A user's first language: Telegram's language_code ("ru", "ru-RU", "pt-br") if we support it,
// else English. Used once, when the user is created; never again after that.
export function chooseLang(code) {
  const primary = String(code ?? "").toLowerCase().split(/[-_]/)[0];
  return isEnabled(primary) ? primary : LANGS.default;
}

// The language a user actually gets: their choice if it is enabled, else English.
export function effectiveLang(user) {
  return isEnabled(user?.lang) ? user.lang : LANGS.default;
}

// "2 PM" / "2:30 PM" in English (owner's format B), "14:00" everywhere else.
export function timeText(lang, p) {
  if (lang === "en") {
    const h = p.hour % 12 || 12;
    const ap = p.hour < 12 ? "AM" : "PM";
    return p.minute ? `${h}:${String(p.minute).padStart(2, "0")} ${ap}` : `${h} ${ap}`;
  }
  return `${String(p.hour).padStart(2, "0")}:${String(p.minute).padStart(2, "0")}`;
}

// "Yerevan" -> "Ереван": common cities from the dictionary, otherwise the zone's own city name.
export function zoneName(lang, tz) {
  const city = String(tz ?? "").split("/").pop().replace(/_/g, " ");
  const v = own(lang, `zones.${city}`);
  return typeof v === "string" ? v : city;
}

// "09:00, 14:00 and 20:00" in the language's own "and".
export function listJoin(lang, items, key = "bot.and") {
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")}${t(lang, key)}${items[items.length - 1]}`;
}

// Topic label in a language: the dictionary's, else the English label from the topics table.
export function topicLabel(lang, tag, labelEn) {
  if (lang !== "en") {
    const v = own(lang, `topics.${tag}`);
    if (typeof v === "string") return v;
  }
  return labelEn ?? raw("en", `topics.${tag}`) ?? tag;
}

// Bot command descriptions for setMyCommands. Step 18 (owner): /support and /paysupport are not in the
// visible menu any more; both still work when typed (src/bot.js), as Telegram requires for Stars, and
// Support Axiom stays in Settings.
export function commandList(lang) {
  return [
    { command: "start", description: t(lang, "commands.start") },
    { command: "settings", description: t(lang, "commands.settings") },
    { command: "terms", description: t(lang, "commands.terms") },
  ];
}
