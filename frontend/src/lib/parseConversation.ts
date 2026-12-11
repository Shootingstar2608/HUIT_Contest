import type { SpeakerRole } from "@/types/turnguard";

export const CONTACT: SpeakerRole = "Người liên hệ";
export const RECEIVER: SpeakerRole = "Người nhận tiền";
export const MAX_TEXT = 1000;
export const MAX_MESSAGES = 200;

export interface ParsedRow {
  speaker: SpeakerRole;
  text: string;
  /** dòng nguồn (bắt đầu từ 1) để báo lỗi chính xác */
  line: number;
  /** vai được đoán, cần người dùng kiểm tra */
  guessed: boolean;
}

export interface ParseResult {
  rows: ParsedRow[];
  errors: string[];
  notes: string[];
}

const norm = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .trim();

const CONTACT_ALIASES = ["nguoi lien he", "lien he", "other", "contact", "a", "nguoi la", "doi phuong"];
const RECEIVER_ALIASES = ["nguoi nhan tien", "nguoi nhan", "user", "receiver", "b", "toi", "minh", "me", "ban than"];

function roleFromName(name: string): SpeakerRole | null {
  const n = norm(name);
  if (CONTACT_ALIASES.includes(n)) return CONTACT;
  if (RECEIVER_ALIASES.includes(n)) return RECEIVER;
  return null;
}

/** Bỏ dấu thời gian ở đầu dòng, ví dụ "[10:21]" hoặc "10:21 -" */
const TIME_PREFIX = /^\s*(\[[^\]]{1,25}\]|\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM)?\s*[-–]?)\s*/i;
const SPEAKER_PREFIX = /^([^:：]{1,30})[:：]\s*(.*)$/;

export function parseText(input: string): ParseResult {
  const errors: string[] = [];
  const notes: string[] = [];
  const lines = input.replace(/\r\n?/g, "\n").split("\n");
  const rows: ParsedRow[] = [];
  const nameRole = new Map<string, SpeakerRole>();
  let anyPrefix = false;

  lines.forEach((raw, i) => {
    const line = raw.replace(TIME_PREFIX, "").trim();
    if (!line) return;
    const m = line.match(SPEAKER_PREFIX);
    if (m && m[2].trim() && !/^https?$/i.test(m[1].trim())) {
      anyPrefix = true;
      const name = m[1].trim();
      let role = roleFromName(name) ?? nameRole.get(norm(name)) ?? null;
      let guessed = false;
      if (!role) {
        const used = new Set(nameRole.values());
        role = !used.has(CONTACT) ? CONTACT : !used.has(RECEIVER) ? RECEIVER : null;
        if (!role) {
          errors.push(`Dòng ${i + 1}: có hơn 2 người nói ("${name}"). Hệ thống chỉ hỗ trợ 2 vai.`);
          return;
        }
        guessed = true;
        nameRole.set(norm(name), role);
        notes.push(`"${name}" được gán là ${role}. Kiểm tra lại nếu chưa đúng.`);
      }
      rows.push({ speaker: role, text: m[2].trim(), line: i + 1, guessed });
    } else if (rows.length && anyPrefix) {
      rows[rows.length - 1].text += `\n${line}`; // dòng tiếp theo của cùng tin nhắn
    } else {
      rows.push({ speaker: rows.length % 2 === 0 ? CONTACT : RECEIVER, text: line, line: i + 1, guessed: true });
    }
  });

  if (!anyPrefix && rows.length) {
    notes.push("Không thấy tên người nói ở đầu dòng: mỗi dòng là một tin, vai được đặt xen kẽ. Hãy kiểm tra.");
  }
  return finish(rows, errors, notes);
}

export function parseJson(input: string): ParseResult {
  let data: unknown;
  try {
    data = JSON.parse(input);
  } catch (e) {
    return { rows: [], errors: [`JSON không hợp lệ: ${(e as Error).message}`], notes: [] };
  }
  const obj = data as Record<string, unknown>;
  const list = Array.isArray(data)
    ? data
    : Array.isArray(obj?.messages)
      ? obj.messages
      : Array.isArray(obj?.history)
        ? obj.history
        : Array.isArray((obj?.conversation as Record<string, unknown>)?.messages)
          ? ((obj.conversation as Record<string, unknown>).messages as unknown[])
          : null;
  if (!list) {
    return {
      rows: [],
      errors: ['JSON cần là một mảng tin nhắn, hoặc có trường "messages"/"history".'],
      notes: [],
    };
  }
  const errors: string[] = [];
  const rows: ParsedRow[] = [];
  list.forEach((item, i) => {
    const it = (item ?? {}) as Record<string, unknown>;
    const who = String(it.speaker ?? it.role ?? it.from ?? "");
    const text = String(it.text ?? it.content ?? it.message ?? "").trim();
    const role = roleFromName(who);
    if (!role) errors.push(`Phần tử ${i + 1}: vai "${who || "(trống)"}" không nhận ra.`);
    else if (!text) errors.push(`Phần tử ${i + 1}: thiếu nội dung.`);
    else rows.push({ speaker: role, text, line: i + 1, guessed: false });
  });
  return finish(rows, errors, []);
}

function finish(rows: ParsedRow[], errors: string[], notes: string[]): ParseResult {
  rows.forEach((r) => {
    if (r.text.length > MAX_TEXT) errors.push(`Dòng ${r.line}: tin nhắn dài hơn ${MAX_TEXT} ký tự.`);
  });
  if (rows.length > MAX_MESSAGES) errors.push(`Tối đa ${MAX_MESSAGES} tin nhắn mỗi phiên (đang có ${rows.length}).`);
  return { rows, errors, notes };
}

export function parseAuto(input: string): ParseResult {
  const t = input.trim();
  if (!t) return { rows: [], errors: [], notes: [] };
  return t.startsWith("[") || t.startsWith("{") ? parseJson(t) : parseText(t);
}
