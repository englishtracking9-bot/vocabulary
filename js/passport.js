// passport.js — 單字護照（整合第 2 步）
// 點任何一個字，一眼看到：這個字出現在哪裡（學測6000／YP／圖卡／自訂／錯題本／群組）、
// 哪幾天排過、各區作答對錯、圖卡成績、下次複習。只讀資料，不寫任何紀錄。

import { getDaysByProfile, getManualGroupsByProfile, getMeta } from './db.js';
import { wordDayDone } from './daily.js';
import { getMistakes } from './mistakes.js';
import { loadPicCards, picDayOf } from './piccards.js';
import { loadPicScores } from './picquiz.js';
import { State } from './state.js';
import { getTags, tagsOfWord } from './tags.js';
import { esc, prettyDate } from './util.js';
import { getById } from './vocab.js';
import { ensureBooksLoaded, getBook, recordIdOf } from './ypbook.js';

const SRC_ZH = { daily: '每日學習', review: '複習', test: '測驗中心', yp: 'YP 課本', pics: '圖卡測驗', speak: '口說', book: '單字本', other: '其他' };

function md(t) { const x = new Date(t); return `${x.getMonth() + 1}/${x.getDate()}`; }
const chip = (txt, cls = '') => `<span class="pp-chip ${cls}">${txt}</span>`;

// YP 課本裡對應到這個字的條目（同一字可能出現在多個單元）
function ypEntriesOf(wordId) {
  const book = getBook();
  const out = [];
  if (!book) return out;
  for (const lv of book.levels) for (const u of lv.units) for (const e of u.entries) {
    if (e.id === wordId || recordIdOf(e) === wordId) out.push({ id: e.id, level: lv.level, unit: u.unit });
  }
  return out;
}

async function safe(p, dflt) { try { return await p; } catch (e) { return dflt; } }

export async function passportHTML(wordId, rec) {
  const pid = State.profile.id;
  const entry = getById(wordId);
  await Promise.all([safe(loadPicCards(), null), safe(ensureBooksLoaded(), null)]);
  const [days, manuals, mistakes, picScores, ypRead, tagIds, tags] = await Promise.all([
    safe(getDaysByProfile(pid), []), safe(getManualGroupsByProfile(pid), []),
    safe(getMistakes(pid), {}), safe(loadPicScores(), {}), safe(getMeta(`ypRead::${pid}`), []),
    safe(tagsOfWord(State.profile, wordId), []), safe(getTags(pid), []),
  ]);

  // ① 出現在
  const where = [];
  if (entry && !entry.custom && entry.level >= 1 && !String(wordId).startsWith('yp')) where.push(chip(`📚 學測6000 Lv${entry.level}`, 'six'));
  const readSet = new Set(ypRead || []);
  for (const y of ypEntriesOf(wordId)) where.push(chip(`📖 YP L${y.level}・U${y.unit}${readSet.has(y.id) ? '・已讀' : ''}`, 'yp'));
  const pd = picDayOf(wordId);
  if (pd != null) where.push(chip(`🎨 圖解記憶卡 ${pd ? `第 ${pd} 天` : '範例'}`, 'pic'));
  if (entry && entry.custom) where.push(chip('✍️ 自己查的字', 'own'));
  if (mistakes[wordId]) where.push(chip('❌ 錯題本', 'ng'));
  const tagName = new Map(tags.map((t) => [t.id, t.name]));
  for (const t of tagIds) if (tagName.has(t)) where.push(chip(`🏷 ${esc(tagName.get(t))}`, 'tag'));

  // ② 排過的日子（每日自動組＋家長出題／掃碼）
  const sched = [];
  for (const p of days) if ((p.group.wordIds || []).includes(wordId)) sched.push({ date: p.date, done: wordDayDone(p, wordId), name: p.source === 'pics' ? '圖卡' : '每日' });
  for (const g of manuals) if ((g.group.wordIds || []).includes(wordId)) sched.push({ date: g.date, done: wordDayDone(g, wordId), name: g.group.label || '家長出題' });
  sched.sort((a, b) => (a.date < b.date ? 1 : -1));

  // ③ 各區作答統計（來自作答履歷）
  const per = {};
  for (const h of (rec && rec.hist) || []) {
    const k = h.s || 'other';
    per[k] = per[k] || { n: 0, ok: 0 };
    per[k].n++; if (h.ok) per[k].ok++;
  }
  const perHTML = Object.keys(per).map((k) => chip(`${SRC_ZH[k] || k} ${per[k].ok}/${per[k].n}`, per[k].ok === per[k].n ? 'ok' : '')).join('');

  // ④ 圖卡成績
  const ps = picScores[wordId];
  const mark = (x) => (!x ? '—' : x.ok ? '✔' : '✘');
  const picHTML = ps ? `<div class="pp-line">🎨 圖卡測驗：拼字 ${mark(ps.spell)}　句子 ${mark(ps.sentence)}　口說 ${ps.speak ? `${ps.speak.total} 分（最佳 ${ps.speak.best || ps.speak.total}）` : '—'}</div>` : '';

  const stat = rec && rec.attempts
    ? `<div class="pp-line">📊 共作答 ${rec.attempts} 次，答對 ${rec.correct} 次（${Math.round(rec.correct / rec.attempts * 100)}%）${rec.due && rec.due < 9e12 ? `　下次複習 ${rec.due <= Date.now() ? '<b>今天</b>' : md(rec.due)}` : ''}</div>`
    : '<div class="pp-line">📊 還沒作答過</div>';

  const schedHTML = sched.length
    ? `<div class="pp-line">🗓 排過 ${sched.length} 次：${sched.slice(0, 4).map((s) => `${prettyDate(s.date)}（${esc(s.name)}${s.done ? '✔' : ''}）`).join('、')}${sched.length > 4 ? '…' : ''}</div>` : '';

  return `<div class="pp-box">
    <div class="pp-title">🛂 單字護照</div>
    <div class="pp-chips">${where.join('') || chip('（沒有出現在任何來源）')}</div>
    ${stat}
    ${perHTML ? `<div class="pp-chips">${perHTML}</div>` : ''}
    ${picHTML}
    ${schedHTML}
  </div>`;
}
