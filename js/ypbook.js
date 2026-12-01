// ypbook.js — YP 單字書：完全獨立專區（S-1 瀏覽；S-2/S-3 測驗與進度另接）
// 資料來源 data/books.json（build_books.py 產出），與 6000 字庫分開；
// 但同一個字（拼字相符）共用同一筆 SM-2 記錄 → 不用背兩次。

import { go } from './app.js';
import { getMeta, getRecordsByProfile, setMeta } from './db.js';
import { speak } from './lookup.js';
import { qrSvg } from './parent.js';
import { recordAnswer } from './quiz.js';
import { copyToClipboard } from './report.js';
import { compareSentence } from './sentence.js';
import { startFlashcards } from './flashcards.js';
import { displayCategory, statusBadge } from './srs.js';
import { $main, State, refreshMastered } from './state.js';
import { esc, shuffle } from './util.js';
import { findByWord, getById, registerCustomWord } from './vocab.js';

let _book = null;                 // books.json（載入一次）
// 扁平化 YP 索引（依 books.json 順序，供 YP 完成碼跨裝置對位）
let _ypFlat = [];                 // idx -> entry id
const _ypById = new Map();        // id -> entry(含 level/unit)
const _ypIndex = new Map();       // id -> idx
const YP_TAG = { senior1: 1, junior3: 2 };
const YP_TAG_REV = { 1: 'senior1', 2: 'junior3' };
const Yp = { level: null, unit: null, progress: false }; // 導覽狀態：null=在上一層
const YpSel = { on: false, unit: null, ids: new Set() }; // 單元頁「挑字測驗」選取
const YpTest = { active: false, name: '', items: [], idx: 0, correct: 0, wrong: [], answered: false, backLv: null, backU: null };

async function loadBook() {
  if (_book) return _book;
  const res = await fetch('./data/books.json', { cache: 'no-cache' });
  if (!res.ok) throw new Error('無法載入 books.json：' + res.status);
  _book = await res.json();
  registerYpOnlyWords(_book); // YP 專屬字（不在 6000）註冊成 level-0 條目，供顯示與作答
  buildYpIndex(_book);
  return _book;
}

// 扁平化索引：child 與 parent 用同一份 books.json → 相同 idx，YP 完成碼才能對位
function buildYpIndex(book) {
  _ypFlat = []; _ypById.clear(); _ypIndex.clear();
  for (const lv of book.levels) for (const u of lv.units) for (const e of u.entries) {
    _ypIndex.set(e.id, _ypFlat.length);
    _ypById.set(e.id, { ...e, level: lv.level, unit: u.unit });
    _ypFlat.push(e.id);
  }
}

// ---------- YP 完成碼（孩子測完 → 傳給家長紀錄）----------
// 格式 YC1：學生代號(1，0=自訂後接 len+utf8) + [ypIdx(2) + flags(1)]×字
//   flags bit0 拼字測過 / bit1 拼字對 / bit2 造句測過 / bit3 造句對
function b64u(bytes) { let s = ''; for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); }
function unb64u(s) { const b = atob(s.replace(/-/g, '+').replace(/_/g, '/')); const o = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) o[i] = b.charCodeAt(i); return o; }

function encodeYpCompletion(profileId, results) {
  const tag = YP_TAG[profileId] || 0;
  const parts = [tag];
  if (tag === 0) { const b = new TextEncoder().encode(String(profileId)); parts.push(b.length, ...b); }
  for (const id in results) {
    const idx = _ypIndex.get(id);
    if (idx == null) continue;
    parts.push((idx >> 8) & 0xff, idx & 0xff, results[id] & 0xff);
  }
  return 'YC1' + b64u(new Uint8Array(parts));
}

// YP 完成碼 → { profileId, results:[{id, flags, entry}] }（供家長端）
function decodeYpCompletion(code) {
  const m = String(code || '').trim().match(/YC1([A-Za-z0-9\-_]+)/);
  if (!m) throw new Error('YP 完成碼格式不符（應以 YC1 開頭）');
  const bytes = unb64u(m[1]);
  let p = 0; const tag = bytes[p++]; let profileId;
  if (tag === 0) { const len = bytes[p++]; profileId = new TextDecoder().decode(bytes.slice(p, p + len)); p += len; }
  else { profileId = YP_TAG_REV[tag]; if (!profileId) throw new Error('YP 完成碼內的學生代號無法辨識'); }
  const results = [];
  for (; p + 2 < bytes.length; p += 3) {
    const idx = (bytes[p] << 8) | bytes[p + 1];
    const id = _ypFlat[idx];
    if (id) results.push({ id, flags: bytes[p + 2], entry: _ypById.get(id) });
  }
  return { profileId, results };
}

// 從貼上的文字抓出所有 YP 完成碼
function extractYpCompletions(text) { return String(text || '').match(/YC1[A-Za-z0-9\-_]{2,}/g) || []; }

// ---------- YP 出題碼（家長 → 孩子；沿用出題碼/QR/列印機制）----------
// 格式 YQ1：學生代號(1，0=自訂後接 len+utf8) + 題型旗標(1) + [ypIdx(2)]×字
function encodeYpQuiz(profileId, entryIds, types = { spelling: true, sentence: true }) {
  const tag = YP_TAG[profileId] || 0;
  const parts = [tag];
  if (tag === 0) { const b = new TextEncoder().encode(String(profileId)); parts.push(b.length, ...b); }
  parts.push((types.spelling !== false ? 1 : 0) | (types.sentence !== false ? 2 : 0) | (types.meaning ? 4 : 0) | (types.free ? 8 : 0));
  for (const id of entryIds) { const idx = _ypIndex.get(id); if (idx != null) parts.push((idx >> 8) & 0xff, idx & 0xff); }
  return 'YQ1' + b64u(new Uint8Array(parts));
}

// YP 出題碼 → { profileId, types, ids }
function decodeYpQuiz(code) {
  const m = String(code || '').trim().match(/YQ1([A-Za-z0-9\-_]+)/);
  if (!m) throw new Error('YP 出題碼格式不符（應以 YQ1 開頭）');
  const bytes = unb64u(m[1]);
  let p = 0; const tag = bytes[p++]; let profileId;
  if (tag === 0) { const len = bytes[p++]; profileId = new TextDecoder().decode(bytes.slice(p, p + len)); p += len; }
  else { profileId = YP_TAG_REV[tag] || null; }
  const flags = bytes[p++];
  let types = { spelling: !!(flags & 1), sentence: !!(flags & 2), meaning: !!(flags & 4), free: !!(flags & 8) };
  if (!types.spelling && !types.sentence && !types.meaning && !types.free) types = { spelling: true, sentence: true, meaning: false, free: false };
  const ids = [];
  for (; p + 1 < bytes.length; p += 2) { const id = _ypFlat[(bytes[p] << 8) | bytes[p + 1]]; if (id) ids.push(id); }
  return { profileId, types, ids };
}

function extractYpQuizzes(text) { return String(text || '').match(/YQ1[A-Za-z0-9\-_]{2,}/g) || []; }

// 供家長端取用書本結構與工具
function getBook() { return _book; }
function entriesByIds(ids) { return ids.map((id) => _ypById.get(id)).filter(Boolean); }
function levelEntries(level) { const lv = _book && _book.levels.find((l) => l.level === level); return lv ? lv.units.flatMap((u) => u.entries) : []; }
function unitEntries(level, unit) { const lv = _book && _book.levels.find((l) => l.level === level); const u = lv && lv.units.find((x) => x.unit === unit); return u ? u.entries.slice() : []; }

// 掃到 YP 出題碼 → 直接載入 YP 測驗（沿用完成碼 YC1 回報）
async function startYpTestByIds(ids, name, types) {
  await loadBook();
  const entries = entriesByIds(ids);
  if (!entries.length) { alert('這個 YP 出題碼沒有可載入的字'); return; }
  const kinds = [];
  if (types.spelling) kinds.push('spelling');
  if (types.meaning) kinds.push('meaning');
  if (types.free) kinds.push('free');
  if (types.sentence) kinds.push('sentence');
  if (!kinds.length) kinds.push('spelling');
  Yp.level = null; Yp.unit = null; Yp.progress = false;
  if (location.hash !== '#yp') location.hash = '#yp';
  startYpTest(entries, name, kinds);
}

// 列印 YP 單字表（背誦版）
function printYpEntries(title, entries) {
  const rows = entries.map((e, i) => {
    const zh = e.senses.map((s) => s.zh).filter(Boolean).join('；');
    const ex = e.senses.find((s) => s.example) || {};
    return `<tr><td>${i + 1}</td><td>${esc(e.word)}</td><td>${esc(zh)}</td><td>${esc(ex.example || '')}</td></tr>`;
  }).join('');
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>${esc(title)}</title>
    <style>body{font-family:-apple-system,"Microsoft JhengHei",sans-serif;padding:16px;color:#111}
    h2{margin:0 0 10px} table{border-collapse:collapse;width:100%}
    td,th{border:1px solid #999;padding:6px 8px;font-size:14px;vertical-align:top} th{background:#f0f0f0}</style>
    </head><body><h2>${esc(title)}</h2>
    <table><thead><tr><th>#</th><th>單字</th><th>中文</th><th>例句</th></tr></thead><tbody>${rows}</tbody></table>
    </body></html>`;
  const w = window.open('', '_blank');
  if (!w) { alert('請允許開啟列印視窗'); return; }
  w.document.write(html); w.document.close(); w.focus();
  setTimeout(() => { try { w.print(); } catch (e) { /* ignore */ } }, 300);
}
// 供 app 啟動時預先載入（讓報告/統計即使沒開 YP 也能顯示 YP 專屬字）
async function ensureBooksLoaded() { try { await loadBook(); } catch (e) { /* 忽略 */ } }

// 把 6000 沒有的 YP 字，註冊成記憶體 level-0 條目（與「查過的字」同一機制，安全：
// level 0 不進 6000 每日排程；讓 getById/報告/統計能正常顯示這些字）。
function registerYpOnlyWords(book) {
  for (const lv of book.levels) for (const u of lv.units) for (const e of u.entries) {
    if (findByWord(e.word)) continue; // 6000 已有 → 用 6000 條目（共用記憶）
    const first = e.senses.find((s) => s.example) || e.senses[0] || {};
    registerCustomWord({
      id: e.id, word: e.word, level: 0, custom: true, yp: true,
      pos: e.senses[0] ? e.senses[0].pos : '',
      zh: e.senses.map((s) => s.zh).filter(Boolean).join('；'),
      answerKeys: [e.word],
      example: first.example || '', example_zh: first.example_zh || '',
      senses: e.senses, root: null, groupKeys: [], mnemonic: null, syllable: null,
    });
  }
}

// YP 字對應到 6000 的記錄 id（拼字相符就共用，否則用自己的 yp-id）
function vocabMatch(entry) { return findByWord(entry.word) || null; }
function recordIdOf(entry) { const m = vocabMatch(entry); return m ? m.id : entry.id; }
// 作答回寫用的「記錄目標」：共用 6000 記錄或 YP 專屬 level-0 記錄
function recordTarget(entry) { const m = findByWord(entry.word); return m ? { id: m.id, level: m.level } : { id: entry.id, level: 0 }; }

// 已讀集合（每身分一份，存 meta；新資料、不動既有學習進度）
async function getReadSet(pid) { return new Set((await getMeta(`ypRead::${pid}`)) || []); }
async function saveReadSet(pid, set) { await setMeta(`ypRead::${pid}`, [...set]); }

// ============================================================
// 進入點：依導覽狀態顯示 level → unit → 單字清單
// ============================================================
async function renderYp() {
  let book;
  try { book = await loadBook(); }
  catch (e) {
    $main().innerHTML = `<div class="card"><div class="daily-top"><button class="btn" id="yp-home">‹ 學習</button><b>📖 YP 單字書</b></div>
      <p>⚠️ 尚未匯入 YP 單字書資料。請在電腦執行 <code>python scripts/build_books.py</code> 產生 data/books.json。</p></div>`;
    document.getElementById('yp-home').onclick = () => go('#learn');
    return;
  }
  if (YpTest.active) return ypShow(); // 測驗進行中：繼續顯示題目
  if (Yp.progress) return renderYpProgress(book);
  if (Yp.level == null) return renderLevels(book);
  const lv = book.levels.find((l) => l.level === Yp.level);
  if (!lv) { Yp.level = null; return renderLevels(book); }
  if (Yp.unit == null) return renderUnits(lv);
  const u = lv.units.find((x) => x.unit === Yp.unit);
  if (!u) { Yp.unit = null; return renderUnits(lv); }
  return renderWords(lv, u);
}

// ---------- 第一層：選 Level ----------
function renderLevels(book) {
  const tiles = book.levels.map((lv) => `
    <button class="block-btn yp yp-tile" data-level="${lv.level}">
      <span class="blk-ic">📖</span>
      <span class="blk-txt"><span class="blk-tt">Level ${lv.level}</span>
      <span class="blk-sub">${lv.unitCount} 單元・${lv.wordCount} 字</span></span>
    </button>`).join('');
  $main().innerHTML = `
    <div class="card">
      <div class="daily-top"><button class="btn" id="yp-home">‹ 學習</button><b>📖 YP 單字書</b></div>
      <p class="hint-area">YP 單字書是獨立專區，進度與 6000 字相通（同一個字不用背兩次）。選一個 Level 開始。</p>
      <div class="btn-row"><button class="btn" id="yp-progress">📊 看 YP 學習進度</button></div>
    </div>
    <div class="home-sec"><div class="block-grid yp-grid">${tiles || '<p class="hint-area">還沒有資料</p>'}</div></div>`;
  document.getElementById('yp-home').onclick = () => go('#learn');
  document.getElementById('yp-progress').onclick = () => { Yp.progress = true; renderYp(); };
  $main().querySelectorAll('.yp-tile[data-level]').forEach((b) => {
    b.onclick = () => { Yp.level = +b.dataset.level; Yp.unit = null; renderYp(); };
  });
}

// ---------- S-3：YP 專屬進度（各生獨立；已熟記/需加強/未測驗＋讀過/測過比例）----------
async function renderYpProgress(book) {
  const recs = await getRecordsByProfile(State.profile.id);
  const recMap = new Map(recs.map((r) => [r.wordId, r]));
  const read = await getReadSet(State.profile.id);

  // 統計一組 entries：{tot, mastered, weak, untested, readN, testedN}
  const tally = (entries) => {
    const t = { tot: 0, mastered: 0, weak: 0, untested: 0, readN: 0, testedN: 0 };
    for (const e of entries) {
      t.tot++;
      if (read.has(e.id)) t.readN++;
      const r = recMap.get(recordIdOf(e));
      if (r && r.attempts > 0) {
        t.testedN++;
        const c = displayCategory(r.status);
        if (c === 'mastered' || c === 'proficient') t.mastered++;
        else t.weak++;
      } else t.untested++;
    }
    return t;
  };
  const bar = (t) => {
    const pct = (n) => t.tot ? Math.round(n / t.tot * 100) : 0;
    return `<div class="yp-prog-bar">
      <i class="seg mastered" style="width:${pct(t.mastered)}%"></i>
      <i class="seg weak" style="width:${pct(t.weak)}%"></i>
      <i class="seg untested" style="width:${pct(t.untested)}%"></i></div>`;
  };

  let body = '';
  for (const lv of book.levels) {
    const lt = tally(lv.units.flatMap((u) => u.entries));
    const unitRows = lv.units.map((u) => {
      const t = tally(u.entries);
      return `<div class="row"><div class="row-main">
          <span class="row-word">Unit ${u.unit}</span>${bar(t)}</div>
        <div class="row-meta"><span>🌳${t.mastered}</span><span>🌿${t.weak}</span><span>未測${t.untested}</span>
          <span>讀${t.readN}/${t.tot}</span></div></div>`;
    }).join('');
    body += `<div class="card">
        <div class="mw-head"><h3>Level ${lv.level}</h3>
          <span class="row-meta">熟 ${lt.mastered}・加強 ${lt.weak}・未測 ${lt.untested}（共 ${lt.tot} 字）</span></div>
        ${bar(lt)}
        <div class="detail-list">${unitRows}</div>
      </div>`;
  }

  $main().innerHTML = `
    <div class="card">
      <div class="daily-top"><button class="btn" id="yp-back">‹ 返回</button><b>📊 YP 學習進度・${esc(State.profile.name)}</b></div>
      <p class="hint-area">🌳 已熟記（含穩固）　🌿 需加強　未測＝還沒考過。與 6000 共用的字，這裡與平常進度同步。</p>
    </div>
    ${body}`;
  document.getElementById('yp-back').onclick = () => { Yp.progress = false; renderYp(); };
}

// ---------- 第二層：選 Unit（顯示每單元 讀X／測Y）----------
async function renderUnits(lv) {
  const recs = await getRecordsByProfile(State.profile.id);
  const recMap = new Map(recs.map((r) => [r.wordId, r]));
  const read = await getReadSet(State.profile.id);

  const rows = lv.units.map((u) => {
    let readN = 0, testN = 0;
    for (const e of u.entries) {
      if (read.has(e.id)) readN++;
      const r = recMap.get(recordIdOf(e));
      if (r && r.attempts > 0) testN++;
    }
    return `<div class="row tap yp-unit" data-unit="${u.unit}"><div class="row-main">
        <span class="row-word">Unit ${u.unit}</span>
        <span class="row-zh">${u.count} 字</span></div>
      <div class="row-meta"><span>讀 ${readN}/${u.count}</span><span>測 ${testN}/${u.count}</span><span>›</span></div></div>`;
  }).join('');

  $main().innerHTML = `
    <div class="card">
      <div class="daily-top"><button class="btn" id="yp-back">‹ Level</button><b>📖 YP・Level ${lv.level}</b></div>
      <p class="hint-area">共 ${lv.unitCount} 單元、${lv.wordCount} 字。選一個 Unit 看單字。</p>
    </div>
    <div class="card"><div class="detail-list">${rows}</div></div>
    <div class="card center">
      <button class="btn" id="yp-testlv">📝 測整個 Level ${lv.level}（${lv.wordCount} 字）</button>
    </div>`;
  document.getElementById('yp-back').onclick = () => { Yp.level = null; renderYp(); };
  $main().querySelectorAll('.yp-unit[data-unit]').forEach((b) => {
    b.onclick = () => { Yp.unit = +b.dataset.unit; renderYp(); };
  });
  document.getElementById('yp-testlv').onclick = () => {
    const all = lv.units.flatMap((x) => x.entries);
    openYpTypePicker(all, `Level ${lv.level}`);
  };
}

// ---------- 第三層：單元單字清單 ----------
function rootHTML(entry) {
  const vm = vocabMatch(entry);
  if (!vm) return '';
  let out = '';
  if (Array.isArray(vm.root) && vm.root.length) {
    const seg = vm.root.map((p) => `<b>${esc(p.part)}</b>(${esc(p.mean)})`).join(' + ');
    out += `<div class="root">🔧 字根拆解：${seg}</div>`;
  } else if (typeof vm.root === 'string' && vm.root) {
    out += `<div class="root">🔧 字根拆解：${esc(vm.root)}</div>`;
  }
  if (vm.syllable) out += `<div class="syllable">🔡 照音節拼：<b>${esc(vm.syllable)}</b></div>`;
  return out;
}

async function renderWords(lv, u) {
  if (YpSel.unit !== u.unit) { YpSel.on = false; YpSel.ids.clear(); YpSel.unit = u.unit; } // 換單元清空選取
  const recs = await getRecordsByProfile(State.profile.id);
  const recMap = new Map(recs.map((r) => [r.wordId, r]));
  const read = await getReadSet(State.profile.id);
  const sel = YpSel.on;

  const cardHTML = (e) => {
    const isRead = read.has(e.id);
    const rec = recMap.get(recordIdOf(e));
    const tested = rec && rec.attempts > 0;
    const readBadge = `<span class="yp-badge ${isRead ? 'on' : ''}">${isRead ? '✅ 讀過' : '未讀'}</span>`;
    const testBadge = tested ? statusBadge(rec.status) : '<span class="yp-badge">未測</span>';
    const check = sel ? `<input type="checkbox" class="yp-chk" ${YpSel.ids.has(e.id) ? 'checked' : ''}/> ` : '';
    const senses = e.senses.map((s) => `
      <div class="yp-sense">
        <div class="pos">${esc(s.pos)}${s.pos && s.zh ? '　' : ''}${esc(s.zh)}</div>
        ${s.example ? `<div class="examples"><div class="ex-en">${esc(s.example)}
          <button class="btn icon sm" data-say="${esc(s.example)}">🔊</button></div>
          ${s.example_zh ? `<div class="ex-zh">${esc(s.example_zh)}</div>` : ''}</div>` : ''}
      </div>`).join('');
    return `<div class="read-card yp-card ${sel ? 'selrow' : ''}" data-id="${esc(e.id)}">
        <div class="word-head">
          <span class="word-en">${check}${esc(e.word)}</span>
          <button class="btn icon" data-say="${esc(e.word)}">🔊</button>
        </div>
        <div class="yp-badges">${readBadge}${testBadge}</div>
        ${senses}
        ${rootHTML(e)}
      </div>`;
  };

  $main().innerHTML = `
    <div class="card memo-card">
      <div class="daily-top"><button class="btn" id="yp-back">‹ Unit</button><b>📖 YP・Lv${lv.level} Unit ${u.unit}（${u.count} 字）</b></div>
      <div class="memo">💡 ${sel ? '勾選要考的字，再按「測選取的字」。' : '點卡片＝標記「讀過」；🔊 聽發音。'}</div>
      <div class="btn-row">
        <button class="btn primary" id="yp-test">📝 測這個單元</button>
        <button class="btn" id="yp-flash">🎴 閃卡</button>
        <button class="btn" id="yp-select">${sel ? '✕ 取消挑字' : '☑ 挑字測驗'}</button>
        <button class="btn" id="yp-readall">✅ 全部已讀</button>
      </div>
      ${sel ? `<div class="btn-row"><span class="row-meta">已選 <b id="yp-selcount">${YpSel.ids.size}</b> 字</span>
        <button class="btn primary" id="yp-testsel">測選取的字</button>
        <button class="btn" id="yp-flashsel">🎴 閃卡選取</button></div>` : ''}
    </div>
    ${u.entries.map(cardHTML).join('')}`;

  document.getElementById('yp-back').onclick = () => { Yp.unit = null; renderYp(); };
  // 🔊 發音（不觸發「讀過」/選取）
  $main().querySelectorAll('[data-say]').forEach((b) => {
    b.onclick = (ev) => { ev.stopPropagation(); speak(b.dataset.say); };
  });
  // 點卡片：挑字模式＝選取；一般模式＝標記讀過
  $main().querySelectorAll('.yp-card[data-id]').forEach((card) => {
    card.onclick = async () => {
      const id = card.dataset.id;
      if (YpSel.on) {
        if (YpSel.ids.has(id)) YpSel.ids.delete(id); else YpSel.ids.add(id);
        const chk = card.querySelector('.yp-chk'); if (chk) chk.checked = YpSel.ids.has(id);
        const c = document.getElementById('yp-selcount'); if (c) c.textContent = YpSel.ids.size;
      } else {
        const set = await getReadSet(State.profile.id);
        if (!set.has(id)) {
          set.add(id); await saveReadSet(State.profile.id, set);
          const badge = card.querySelector('.yp-badge');
          if (badge) { badge.textContent = '✅ 讀過'; badge.classList.add('on'); }
        }
      }
    };
  });
  document.getElementById('yp-test').onclick = () => openYpTypePicker(u.entries, `Lv${lv.level} Unit ${u.unit}`);
  document.getElementById('yp-flash').onclick = () => startFlashcards(u.entries, '#yp', `YP Lv${lv.level} Unit ${u.unit}`);
  document.getElementById('yp-select').onclick = () => { YpSel.on = !YpSel.on; YpSel.ids.clear(); renderWords(lv, u); };
  const testSel = document.getElementById('yp-testsel');
  if (testSel) testSel.onclick = () => {
    const picked = u.entries.filter((e) => YpSel.ids.has(e.id));
    if (!picked.length) { alert('請先勾選要考的字'); return; }
    openYpTypePicker(picked, `Lv${lv.level} Unit ${u.unit}・選取 ${picked.length} 字`);
  };
  const flashSel = document.getElementById('yp-flashsel');
  if (flashSel) flashSel.onclick = () => {
    const picked = u.entries.filter((e) => YpSel.ids.has(e.id));
    if (!picked.length) { alert('請先勾選要看的字'); return; }
    startFlashcards(picked, '#yp', `YP Lv${lv.level} Unit ${u.unit}・選取 ${picked.length} 字`);
  };
  document.getElementById('yp-readall').onclick = async () => {
    const set = await getReadSet(State.profile.id);
    u.entries.forEach((e) => set.add(e.id));
    await saveReadSet(State.profile.id, set);
    renderWords(lv, u);
  };
}

// ============================================================
// S-2：YP 專屬測驗（獨立、自帶內容；拼字/意思/造句分開；回寫 SM-2、共用 6000 記憶）
// ============================================================
// ---- 看英文答中文：把 senses 合併成「意思格」 ----
// 中文正規化：去括號註解、去空白
function zhCore(zh) {
  return String(zh || '').replace(/[（(【\[].*?[)）】\]]/g, '').replace(/\s/g, '').trim();
}
// 拆成「意思詞」：頓號/斜線/逗號分隔，各自去尾綴 的/地
function zhTerms(zh) {
  return zhCore(zh).split(/[、,，;；/／]+/).map((s) => s.replace(/[的地]$/, '').trim()).filter(Boolean);
}
// 依「共享意思詞」合併義項：真的不同義才分格；近義／只是詞性不同→合併一格
function meaningBoxes(entry) {
  const groups = [];
  for (const s of entry.senses || []) {
    const terms = zhTerms(s.zh);
    if (!terms.length) continue;
    let g = groups.find((G) => terms.some((tm) => G.terms.has(tm)));
    if (!g) { g = { senses: [], terms: new Set(), pos: new Set() }; groups.push(g); }
    g.senses.push(s);
    terms.forEach((tm) => g.terms.add(tm));
    if (s.pos) g.pos.add(s.pos);
  }
  return groups.map((g) => {
    const withEx = g.senses.find((s) => s.example) || {};
    return {
      pos: [...g.pos].join(' / '),
      accept: [...g.terms],
      display: g.senses.map((s) => s.zh).filter(Boolean)[0] || [...g.terms][0] || '',
      example: withEx.example || '',
    };
  });
}
// 中文寬鬆比對：去標點空白；含關鍵字／被含／共享 2+ 字子串 → 判對（能寬就寬）
function zhLoose(input, accept) {
  const clean = (s) => String(s || '').replace(/[\s，,。.、;；:：!！?？「」『』"'`（）()/／]/g, '');
  const I = clean(input);
  if (!I) return false;
  for (const t of accept) {
    const T = clean(t);
    if (!T) continue;
    if (I.includes(T) || T.includes(I)) return true;
    for (let i = 0; i + 1 < T.length; i++) { if (I.includes(T.slice(i, i + 2))) return true; }
  }
  return false;
}

// 詞性歸類：把各種寫法（n./名詞、vt./vi./v./動詞、a./adj./形容詞…）收斂成同一家族
function posFamilies(str) {
  const map = [
    [/(^|[^a-z])(n|noun)([^a-z]|$)|名詞|名$/i, 'noun'],
    [/(^|[^a-z])(v|vt|vi|verb)([^a-z]|$)|動詞|動$/i, 'verb'],
    [/(^|[^a-z])(adj|a)([^a-z]|$)|形容詞|形$/i, 'adj'],
    [/(^|[^a-z])(adv|ad)([^a-z]|$)|副詞|副$/i, 'adv'],
    [/(^|[^a-z])(prep)([^a-z]|$)|介係詞|介詞|介$/i, 'prep'],
    [/(^|[^a-z])(conj)([^a-z]|$)|連接詞|連$/i, 'conj'],
    [/(^|[^a-z])(pron)([^a-z]|$)|代名詞|代$/i, 'pron'],
    [/片語|詞組|phr/i, 'phr'],
  ];
  const s = String(str || '');
  const fam = new Set();
  for (const [re, f] of map) if (re.test(s)) fam.add(f);
  return fam;
}
function posMatch(studentPos, sensePos) {
  const a = posFamilies(studentPos), b = posFamilies(sensePos);
  if (!a.size || !b.size) return false;
  for (const f of a) if (b.has(f)) return true;
  return false;
}

function openYpTypePicker(entries, name, origin) {
  const list = entries.slice();
  if (!list.length) { alert('沒有可測的字'); return; }
  const m = document.getElementById('modal');
  m.innerHTML = `<div class="modal-box">
      <h3>${origin === 'mistakes' ? '重考錯題' : 'YP 測驗'}：${esc(name)}（${list.length} 字）</h3>
      <p class="hint-area">要測什麼？（造句只測有例句的字）</p>
      <div class="btn-row"><button class="btn primary big-copy" data-k="spelling,meaning,sentence">📝 全部都測（拼字＋意思＋造句）</button></div>
      <div class="btn-row">
        <button class="btn" data-k="spelling">✏️ 只測拼字<small>看中文拼英文</small></button>
        <button class="btn" data-k="meaning">📖 看英文答中文<small>引導式（給詞性/格數）</small></button>
      </div>
      <div class="btn-row">
        <button class="btn" data-k="free">✍️ 看英文自由作答<small>自己判斷有幾個意思</small></button>
        <button class="btn" data-k="sentence">🧩 只測造句<small>默寫例句</small></button>
      </div>
      <button class="btn" id="ypt-close">取消</button>
    </div>`;
  m.classList.add('show');
  m.querySelectorAll('[data-k]').forEach((b) => {
    b.onclick = () => { m.classList.remove('show'); startYpTest(list, name, b.dataset.k.split(','), origin); };
  });
  document.getElementById('ypt-close').onclick = () => m.classList.remove('show');
}

// kinds：['spelling','meaning','free','sentence'] 的子集（也接受逗號字串）
// origin：'yp'（預設，測完可傳完成碼）或 'mistakes'（重考錯題，測完回錯題本）
function startYpTest(entries, name, kinds, origin = 'yp') {
  const K = Array.isArray(kinds) ? kinds : String(kinds).split(',');
  const items = [];
  for (const e of entries) {
    if (!e || !e.senses) continue;
    if (K.includes('spelling')) items.push({ e, kind: 'spelling' });
    if (K.includes('meaning')) { const boxes = meaningBoxes(e); if (boxes.length) items.push({ e, kind: 'meaning', boxes }); }
    if (K.includes('free')) { const boxes = meaningBoxes(e); if (boxes.length) items.push({ e, kind: 'free', boxes }); }
    if (K.includes('sentence')) { const sense = e.senses.find((s) => s.example); if (sense) items.push({ e, kind: 'sentence', sense }); }
  }
  if (!items.length) { alert('這些字目前沒有可測的題目'); return; }
  Object.assign(YpTest, {
    active: true, name, origin, items: shuffle(items), idx: 0, correct: 0, wrong: [], answered: false,
    backLv: Yp.level, backU: Yp.unit, results: {},
  });
  if (location.hash !== '#yp') location.hash = '#yp';
  ypShow();
}

function ypShow() {
  const t = YpTest;
  if (t.idx >= t.items.length) return ypDone();
  t.answered = false;
  t.hintUsed = false;
  const it = t.items[t.idx];
  const e = it.e;
  const kindLabel = it.kind === 'spelling' ? '✏️ 拼字' : it.kind === 'meaning' ? '📖 意思' : it.kind === 'free' ? '✍️ 自由作答' : '🧩 造句';
  const head = `<div class="quiz-progress"><span>${t.origin === 'mistakes' ? '重考錯題' : 'YP 測驗'}</span><span>第 ${t.idx + 1} / ${t.items.length} 題</span><span>${kindLabel}</span></div>`;
  const zhAll = e.senses.map((s) => s.zh).filter(Boolean).join('；');
  if (it.kind === 'spelling') {
    $main().innerHTML = `${head}
      <div class="card quiz-card">
        <div class="zh-prompt">${esc(zhAll) || '（無中文）'}</div>
        <div class="pos">${esc(e.senses[0] ? e.senses[0].pos : '')}</div>
        <input id="yp-ans" class="answer-input" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" spellcheck="false" inputmode="latin" placeholder="輸入英文拼字…" />
        <div class="btn-row"><button class="btn primary" id="yp-submit">送出</button><button class="btn" id="yp-say">🔊 聽發音<small>(算提示)</small></button></div>
        <button class="btn save-exit" id="yp-quit">結束測驗</button>
      </div>`;
    const inp = document.getElementById('yp-ans'); inp.focus();
    inp.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') ypSubmit(); });
    document.getElementById('yp-say').onclick = () => speak(e.word);
  } else if (it.kind === 'meaning') {
    const boxes = it.boxes;
    const one = boxes.length === 1;
    const rows = boxes.map((b, i) => `
      <div class="mn-box">
        <label class="mn-label">${one ? '中文意思' : `第 ${i + 1} 個意思`}${b.pos ? ` <span class="mn-pos">(${esc(b.pos)})</span>` : ''}</label>
        <input class="answer-input mn-input" data-bi="${i}" type="text" autocomplete="off" autocapitalize="off" autocorrect="off" placeholder="這個字的中文意思…" />
      </div>`).join('');
    $main().innerHTML = `${head}
      <div class="card quiz-card">
        <div class="zh-prompt">${esc(e.word)}</div>
        <div class="btn-row" style="justify-content:center"><button class="btn icon" id="yp-say">🔊 發音</button></div>
        <p class="hint-area">${one ? '寫出這個字的中文意思' : `這個字有 <b>${boxes.length}</b> 個不同意思，請分別寫出`}（近義也算對）。</p>
        ${rows}
        <div class="btn-row"><button class="btn primary" id="yp-submit">送出</button><button class="btn" id="yp-hint">💡 提示<small>看例句(算提示)</small></button></div>
        <div id="yp-hint-area" class="hint-area"></div>
        <button class="btn save-exit" id="yp-quit">結束測驗</button>
      </div>`;
    const first = $main().querySelector('.mn-input'); if (first) first.focus();
    $main().querySelectorAll('.mn-input').forEach((el) => el.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') ypSubmit(); }));
    document.getElementById('yp-say').onclick = () => speak(e.word);
    document.getElementById('yp-hint').onclick = () => {
      t.hintUsed = true;
      const exs = boxes.filter((b) => b.example).map((b) => `<div class="ex-en">${esc(b.example)}</div>`).join('');
      document.getElementById('yp-hint-area').innerHTML = exs || '（這個字沒有例句可提示）';
    };
  } else if (it.kind === 'free') {
    return renderFreeCount(); // 自由作答走自己的兩步流程（先問幾個意思→填答）
  } else {
    const s = it.sense;
    $main().innerHTML = `${head}
      <div class="card quiz-card">
        <p class="hint-area">把這個句子的英文完整默寫出來（含 <b>${esc(e.word)}</b>）：</p>
        <div class="zh-prompt sent-zh">${esc(s.example_zh || '')}</div>
        <div class="pos">關鍵字：${esc(e.word)}</div>
        <textarea id="yp-sent" class="answer-input sent-input" rows="2" autocapitalize="sentences" autocorrect="off" spellcheck="false" placeholder="輸入完整英文句子…"></textarea>
        <div class="btn-row"><button class="btn primary" id="yp-submit">送出</button></div>
        <button class="btn save-exit" id="yp-quit">結束測驗</button>
      </div>`;
    document.getElementById('yp-sent').focus();
  }
  document.getElementById('yp-submit').onclick = ypSubmit;
  bindQuit();
}

// 「結束測驗」共用：依 origin 回單元或回錯題本
function bindQuit() {
  const q = document.getElementById('yp-quit');
  if (!q) return;
  q.onclick = () => {
    if (!confirm('結束這次測驗？（已作答的字已回寫進度）')) return;
    const t = YpTest; t.active = false;
    if (t.origin === 'mistakes') { go('#mistakes'); return; }
    Yp.level = t.backLv; Yp.unit = t.backU; renderYp();
  };
}

async function ypSubmit() {
  const t = YpTest;
  if (t.answered) return;
  const it = t.items[t.idx];
  if (it.kind === 'meaning') return ypSubmitMeaning();
  if (it.kind === 'free') return ypSubmitFree();
  const e = it.e;
  let correct, val, answer, banner, detail = '';
  if (it.kind === 'spelling') {
    const inp = document.getElementById('yp-ans'); val = inp.value;
    if (!val.trim()) { inp.focus(); return; }
    t.answered = true;
    answer = e.word;
    correct = val.trim().toLowerCase() === e.word.trim().toLowerCase();
    banner = correct ? `<div class="result ok">✅ 答對了！</div>`
      : `<div class="result no">❌ 答錯，你寫「${esc(val) || '(空白)'}」，正解：<b>${esc(answer)}</b></div>`;
  } else {
    const ta = document.getElementById('yp-sent'); val = ta.value;
    if (!val.trim()) { ta.focus(); return; }
    t.answered = true;
    const s = it.sense; answer = s.example;
    const res = compareSentence(val, s.example);
    correct = res.correct;
    banner = correct ? `<div class="result ok">✅ 完全正確！</div>` : `<div class="result no">❌ 有些地方不一樣</div>`;
    detail = `<div class="card">
      <div class="sent-block"><b>你的句子</b><div class="sent-line">${res.userHtml}</div></div>
      <div class="sent-block"><b>正確例句</b><div class="sent-line">${res.standardHtml}</div></div></div>`;
  }
  await recordAnswer(State.profile, recordTarget(e), correct, false, false, Date.now(), { input: val, answer, kind: it.kind, src: 'yp' });
  await markYpTested(State.profile.id, e.id, it.kind);
  await refreshMastered();
  // 累積本次測驗結果（供 YP 完成碼）：flags bit0 拼字測/1 拼字對/2 造句測/3 造句對
  const add = it.kind === 'spelling' ? (1 | (correct ? 2 : 0)) : (4 | (correct ? 8 : 0));
  t.results[e.id] = (t.results[e.id] || 0) | add;
  if (correct) t.correct++;
  else t.wrong.push({ word: e.word, zh: e.senses.map((s) => s.zh).filter(Boolean).join('；'), input: val, answer, kind: it.kind });

  const last = t.idx + 1 >= t.items.length;
  $main().innerHTML = `${banner}${detail}
    <div class="card"><div class="word-head"><span class="word-en">${esc(e.word)}</span>
      <button class="btn icon" id="yp-say2">🔊</button></div>
      <div class="pos">${esc(e.senses[0] ? e.senses[0].pos : '')}　${esc(e.senses.map((s) => s.zh).filter(Boolean).join('；'))}</div></div>
    <div class="btn-row"><button class="btn primary" id="yp-next">${last ? '看成績 →' : '下一題 →'}</button></div>`;
  document.getElementById('yp-say2').onclick = () => speak(e.word);
  document.getElementById('yp-next').onclick = () => { t.idx++; ypShow(); };
}

// 看英文答中文：送出 → 第一層電腦寬鬆自動判；有不確定的格 → 第二層孩子自評
function ypSubmitMeaning() {
  const t = YpTest;
  if (t.answered) return;
  const it = t.items[t.idx];
  const boxes = it.boxes;
  const inputs = [...$main().querySelectorAll('.mn-input')].map((el) => el.value);
  if (inputs.every((v) => !v.trim())) { const f = $main().querySelector('.mn-input'); if (f) f.focus(); return; }
  t.answered = true;
  const boxState = boxes.map((b, i) => {
    const ok = zhLoose(inputs[i], b.accept);
    return { box: b, input: inputs[i], verdict: ok ? 'ok' : 'unsure' };
  });
  if (boxState.some((s) => s.verdict === 'unsure')) return renderMeaningSelfEval(boxState);
  return finalizeMeaning(boxState);
}

// 第二層：電腦判不準的格，讓孩子自己按「我對了／我錯了」
function renderMeaningSelfEval(boxState) {
  const t = YpTest; const e = t.items[t.idx].e;
  const rows = boxState.map((s, i) => s.verdict === 'ok'
    ? `<div class="mn-result ok">✅ ${esc(s.box.display)}<span class="row-meta">你寫：${esc(s.input) || '(空白)'}</span></div>`
    : `<div class="mn-result unsure" data-si="${i}">
        <div>正解：<b>${esc(s.box.display)}</b>${s.box.pos ? `（${esc(s.box.pos)}）` : ''}</div>
        <div class="row-meta">你寫：${esc(s.input) || '(空白)'}</div>
        <div class="btn-row"><button class="btn" data-se="${i}" data-v="1">✅ 我對了</button><button class="btn danger" data-se="${i}" data-v="0">❌ 我錯了</button></div>
      </div>`).join('');
  $main().innerHTML = `
    <div class="card">
      <p class="hint-area">電腦不確定的格子，你自己判斷一下（避免明明答對卻被誤判）：</p>
      <div class="word-head"><span class="word-en">${esc(e.word)}</span><button class="btn icon" id="yp-say3">🔊</button></div>
      ${rows}
      <div class="btn-row"><button class="btn primary" id="yp-mn-done" disabled>完成這題 →</button></div>
    </div>`;
  document.getElementById('yp-say3').onclick = () => speak(e.word);
  const refresh = () => { const d = document.getElementById('yp-mn-done'); if (d) d.disabled = boxState.some((s) => s.verdict === 'unsure'); };
  $main().querySelectorAll('[data-se]').forEach((b) => {
    b.onclick = () => {
      const i = +b.dataset.se;
      boxState[i].verdict = b.dataset.v === '1' ? 'ok' : 'wrong';
      const cell = b.closest('.mn-result');
      cell.className = 'mn-result ' + (boxState[i].verdict === 'ok' ? 'ok' : 'no');
      cell.innerHTML = (boxState[i].verdict === 'ok' ? '✅ ' : '❌ ') + esc(boxState[i].box.display)
        + `<span class="row-meta">你寫：${esc(boxState[i].input) || '(空白)'}</span>`;
      refresh();
    };
  });
  document.getElementById('yp-mn-done').onclick = () => finalizeMeaning(boxState);
}

// 結算「看英文答中文」：全部格對才算對；回寫 SM-2（提示→hard）
async function finalizeMeaning(boxState) {
  const t = YpTest; const e = t.items[t.idx].e;
  const correct = boxState.every((s) => s.verdict === 'ok');
  const answerStr = boxState.map((s) => s.box.display).join('；');
  const inputStr = boxState.map((s) => s.input || '(空白)').join('；');
  await recordAnswer(State.profile, recordTarget(e), correct, !!t.hintUsed, false, Date.now(), { input: inputStr, answer: answerStr, kind: 'meaning', src: 'yp' });
  await markYpTested(State.profile.id, e.id, 'meaning');
  await refreshMastered();
  t.results[e.id] = (t.results[e.id] || 0) | (16 | (correct ? 32 : 0)); // bit4 意思測 / bit5 意思對
  if (correct) t.correct++;
  else t.wrong.push({ word: e.word, zh: answerStr, input: inputStr, answer: answerStr, kind: 'meaning' });
  const last = t.idx + 1 >= t.items.length;
  const banner = correct ? `<div class="result ok">✅ 答對了！</div>` : `<div class="result no">❌ 有格子不對，這個字會再複習</div>`;
  $main().innerHTML = `${banner}
    <div class="card"><div class="word-head"><span class="word-en">${esc(e.word)}</span><button class="btn icon" id="yp-say2">🔊</button></div>
      <div class="pos">${esc(answerStr)}</div></div>
    <div class="btn-row"><button class="btn primary" id="yp-next">${last ? '看成績 →' : '下一題 →'}</button></div>`;
  document.getElementById('yp-say2').onclick = () => speak(e.word);
  document.getElementById('yp-next').onclick = () => { t.idx++; ypShow(); };
}

// 看英文自由作答（學生自己決定幾個意思）——步驟1：問「有幾個意思」
function renderFreeCount() {
  const t = YpTest; const e = t.items[t.idx].e;
  const head = `<div class="quiz-progress"><span>${t.origin === 'mistakes' ? '重考錯題' : 'YP 測驗'}</span><span>第 ${t.idx + 1} / ${t.items.length} 題</span><span>✍️ 自由作答</span></div>`;
  $main().innerHTML = `${head}
    <div class="card quiz-card">
      <div class="zh-prompt">${esc(e.word)}</div>
      <div class="btn-row" style="justify-content:center"><button class="btn icon" id="yp-say">🔊 發音</button></div>
      <p class="hint-area">像考試一樣：先想這個字<b>有幾個不同意思</b>，再分別寫出（沒有提示格數）。</p>
      <div class="mn-box"><label class="mn-label">你覺得這個字有幾個意思？</label>
        <input id="yp-free-n" class="answer-input" type="number" min="1" max="9" value="1" inputmode="numeric" /></div>
      <div class="btn-row"><button class="btn primary" id="yp-free-next">下一步：填答案 →</button><button class="btn" id="yp-hint">💡 提示<small>看例句(算提示)</small></button></div>
      <div id="yp-hint-area" class="hint-area"></div>
      <button class="btn save-exit" id="yp-quit">結束測驗</button>
    </div>`;
  const nInput = document.getElementById('yp-free-n'); nInput.focus(); try { nInput.select(); } catch (e2) { /* ignore */ }
  nInput.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') document.getElementById('yp-free-next').click(); });
  document.getElementById('yp-say').onclick = () => speak(e.word);
  document.getElementById('yp-hint').onclick = showFreeHint;
  document.getElementById('yp-free-next').onclick = () => {
    let n = parseInt(document.getElementById('yp-free-n').value, 10) || 1;
    n = Math.max(1, Math.min(9, n));
    renderFreeGroups(n);
  };
  bindQuit();
}

function showFreeHint() {
  YpTest.hintUsed = true;
  const e = YpTest.items[YpTest.idx].e;
  const exs = e.senses.filter((s) => s.example).map((s) => `<div class="ex-en">${esc(s.example)}</div>`).join('');
  const area = document.getElementById('yp-hint-area');
  if (area) area.innerHTML = exs || '（這個字沒有例句可提示）';
}

// 步驟2：依 N 出現 N 組（詞性＋中文）填答格
function renderFreeGroups(n) {
  const t = YpTest; const e = t.items[t.idx].e;
  const head = `<div class="quiz-progress"><span>${t.origin === 'mistakes' ? '重考錯題' : 'YP 測驗'}</span><span>第 ${t.idx + 1} / ${t.items.length} 題</span><span>✍️ 自由作答</span></div>`;
  const rows = Array.from({ length: n }, (_, i) => `
    <div class="fr-group"><div class="mn-label">第 ${i + 1} 組</div>
      <div class="fr-inputs">
        <input class="answer-input fr-pos" data-gi="${i}" autocapitalize="off" autocorrect="off" placeholder="詞性 n./v./adj." />
        <input class="answer-input fr-zh" data-gi="${i}" autocapitalize="off" autocorrect="off" placeholder="中文意思" />
      </div></div>`).join('');
  $main().innerHTML = `${head}
    <div class="card quiz-card">
      <div class="zh-prompt">${esc(e.word)}</div>
      <div class="btn-row" style="justify-content:center"><button class="btn icon" id="yp-say">🔊 發音</button></div>
      <p class="hint-area">你說有 <b>${n}</b> 個意思，請分別寫「詞性＋中文」（不用照順序）。</p>
      ${rows}
      <div class="btn-row"><button class="btn primary" id="yp-submit">送出</button><button class="btn" id="yp-hint">💡 提示<small>看例句(算提示)</small></button></div>
      <div id="yp-hint-area" class="hint-area"></div>
      <div class="btn-row"><button class="btn" id="yp-free-back">‹ 改個數</button><button class="btn save-exit" id="yp-quit">結束測驗</button></div>
    </div>`;
  const first = $main().querySelector('.fr-pos'); if (first) first.focus();
  document.getElementById('yp-say').onclick = () => speak(e.word);
  document.getElementById('yp-hint').onclick = showFreeHint;
  document.getElementById('yp-submit').onclick = ypSubmit;
  document.getElementById('yp-free-back').onclick = () => renderFreeCount();
  bindQuit();
}

// 一組答案對一個意思格的相符強度：0 不符、1 共享2字、2 互相包含、3 完全相同（詞性不符＝0）
function scoreMatch(g, box) {
  if (!(g.pos.trim() || g.zh.trim())) return 0;
  if (!posMatch(g.pos, box.pos)) return 0;
  const clean = (s) => String(s || '').replace(/[\s，,。.、;；:：!！?？「」『』"'`（）()/／]/g, '');
  const I = clean(g.zh);
  if (!I) return 0;
  let best = 0;
  for (const t of box.accept) {
    const T = clean(t);
    if (!T) continue;
    if (I === T) { best = Math.max(best, 3); continue; }
    if (I.includes(T) || T.includes(I)) { best = Math.max(best, 2); continue; }
    for (let i = 0; i + 1 < T.length; i++) { if (I.includes(T.slice(i, i + 2))) { best = Math.max(best, 1); break; } }
  }
  return best;
}

// 最大二分匹配：每組只認領它「最相符」等級的意思格（避免 電影院 去對到 電影 那格）；一格只認領一次
function maxMatchGroups(groups, boxes) {
  const score = groups.map((g) => boxes.map((b) => scoreMatch(g, b)));
  const best = score.map((row) => row.reduce((a, b) => Math.max(a, b), 0));
  const boxToGroup = new Array(boxes.length).fill(-1);
  const matched = new Array(groups.length).fill(false);
  const can = (gi, bi) => best[gi] > 0 && score[gi][bi] === best[gi];
  const aug = (gi, seen) => {
    for (let bi = 0; bi < boxes.length; bi++) {
      if (seen[bi] || !can(gi, bi)) continue;
      seen[bi] = true;
      if (boxToGroup[bi] === -1 || aug(boxToGroup[bi], seen)) { boxToGroup[bi] = gi; return true; }
    }
    return false;
  };
  for (let gi = 0; gi < groups.length; gi++) if (aug(gi, new Array(boxes.length).fill(false))) matched[gi] = true;
  return matched;
}

// 送出：逐組比對（不照順序、一個意思只認領一次）；全部命中＝算對
function ypSubmitFree() {
  const t = YpTest;
  if (t.answered) return;
  const it = t.items[t.idx]; const boxes = it.boxes;
  const posEls = [...$main().querySelectorAll('.fr-pos')];
  const zhEls = [...$main().querySelectorAll('.fr-zh')];
  const groups = posEls.map((el, i) => ({ pos: el.value, zh: (zhEls[i] || {}).value || '' }));
  if (groups.every((g) => !g.pos.trim() && !g.zh.trim())) { if (posEls[0]) posEls[0].focus(); return; }
  t.answered = true;
  const matched = maxMatchGroups(groups, boxes);
  const autoAllHit = groups.length > 0 && matched.every(Boolean);
  renderFreeReveal({ groups, matched, autoAllHit, boxes });
}

// 判定 → 攤開完整義項（並告知實際有幾個意思、漏了哪些）→ 學生自評（優先）
function renderFreeReveal(st) {
  const t = YpTest; const e = t.items[t.idx].e; const boxes = st.boxes;
  const hitN = st.matched.filter(Boolean).length;
  const groupN = st.groups.length;
  const verdict = st.autoAllHit
    ? `<div class="result ok">✅ 你填的 ${groupN} 個都對！</div>`
    : `<div class="result no">🤔 有 ${groupN - hitN} 組沒對上（看完整解答再自評）</div>`;
  const yourRows = st.groups.map((g, i) => `<div class="row-meta">第 ${i + 1} 組：${esc(g.pos) || '(空)'}　${esc(g.zh) || '(空)'}　${st.matched[i] ? '✅' : '❌'}</div>`).join('');
  const senseRows = boxes.map((b) => `
    <div class="fr-sense"><div><span class="mn-pos">${esc(b.pos) || '—'}</span>　${esc(b.display)}</div>
      ${b.example ? `<div class="ex-en">${esc(b.example)}</div>` : ''}</div>`).join('');
  const missNote = groupN < boxes.length
    ? `<p class="hint-area">💡 你只寫了 ${groupN} 個，這個字其實有 <b>${boxes.length}</b> 個意思——順便把其他的也記起來！</p>`
    : `<p class="hint-area">這個字其實有 <b>${boxes.length}</b> 個意思。</p>`;
  $main().innerHTML = `${verdict}
    <div class="card">
      <div class="word-head"><span class="word-en">${esc(e.word)}</span><button class="btn icon" id="yp-say3">🔊</button></div>
      <div class="detail-list">${yourRows}</div>
      ${missNote}
      <p class="hint-area">完整的意思：</p>
      ${senseRows}
      <p class="hint-area">你答對了嗎？（自己認定為準）</p>
      <div class="btn-row">
        <button class="btn primary" id="yp-free-ok">✅ 我答對</button>
        <button class="btn danger" id="yp-free-no">❌ 我答錯</button>
      </div>
    </div>`;
  document.getElementById('yp-say3').onclick = () => speak(e.word);
  document.getElementById('yp-free-ok').onclick = () => finalizeFree(st, true);
  document.getElementById('yp-free-no').onclick = () => finalizeFree(st, false);
}

async function finalizeFree(st, correct) {
  const t = YpTest; const e = t.items[t.idx].e;
  const answerStr = st.boxes.map((b) => `${b.pos || ''}${b.display}`).filter(Boolean).join('；');
  const inputStr = st.groups.map((g) => `${g.pos || ''} ${g.zh || ''}`.trim()).filter(Boolean).join('；') || '(空白)';
  await recordAnswer(State.profile, recordTarget(e), correct, !!t.hintUsed, false, Date.now(), { input: inputStr, answer: answerStr, kind: 'free', src: 'yp' });
  await markYpTested(State.profile.id, e.id, 'free');
  await refreshMastered();
  t.results[e.id] = (t.results[e.id] || 0) | (64 | (correct ? 128 : 0)); // bit6 自由測 / bit7 自由對
  if (correct) t.correct++;
  else t.wrong.push({ word: e.word, zh: st.boxes.map((b) => b.display).filter(Boolean).join('；'), input: inputStr, answer: answerStr, kind: 'free' });
  const last = t.idx + 1 >= t.items.length;
  const banner = correct ? `<div class="result ok">✅ 答對了！</div>` : `<div class="result no">❌ 這個字會再複習</div>`;
  $main().innerHTML = `${banner}
    <div class="card"><div class="word-head"><span class="word-en">${esc(e.word)}</span><button class="btn icon" id="yp-say2">🔊</button></div>
      <div class="pos">${esc(answerStr)}</div></div>
    <div class="btn-row"><button class="btn primary" id="yp-next">${last ? '看成績 →' : '下一題 →'}</button></div>`;
  document.getElementById('yp-say2').onclick = () => speak(e.word);
  document.getElementById('yp-next').onclick = () => { t.idx++; ypShow(); };
}

async function ypDone() {
  const t = YpTest; t.active = false;
  const total = t.items.length;
  const pct = total ? Math.round(t.correct / total * 100) : 0;
  const kindZh = (k) => k === 'sentence' ? '造句' : k === 'meaning' ? '意思' : k === 'free' ? '自由' : '拼字';
  const wrongRows = t.wrong.length
    ? t.wrong.map((w) => `<div class="row"><div class="row-main">
        <span class="row-word">${esc(w.word)}</span><span class="row-zh">${esc(w.zh)}</span></div>
      <div class="row-meta"><span>${kindZh(w.kind)}</span>
        <span>你寫：${esc(w.input) || '(空白)'}</span>${w.answer ? `<span>正解：${esc(w.answer)}</span>` : ''}</div></div>`).join('')
    : '<p class="hint-area">全部答對，太強了！🎉</p>';
  const isMistakes = t.origin === 'mistakes';
  $main().innerHTML = `
    <div class="card center">
      <h2>${isMistakes ? '重考完成 🎯' : 'YP 測驗完成 🎉'}</h2>
      <p class="big">${pct} 分</p>
      <p>${t.correct} / ${total} 題答對</p>
      <div class="btn-row" style="justify-content:center">
        ${isMistakes ? '' : '<button class="btn primary" id="yp-sendcode">📤 傳完成碼給家長</button>'}
        <button class="btn ${isMistakes ? 'primary' : ''}" id="yp-back-unit">${isMistakes ? '回錯題本' : '回單元'}</button>
      </div>
    </div>
    <div class="card"><h3>❌ 答錯的字（${t.wrong.length}）— 已回寫進度、排入複習</h3>
      <div class="detail-list">${wrongRows}</div></div>`;
  document.getElementById('yp-back-unit').onclick = () => {
    if (isMistakes) { YpTest.origin = 'yp'; go('#mistakes'); return; }
    Yp.level = t.backLv; Yp.unit = t.backU; renderYp();
  };
  const sc = document.getElementById('yp-sendcode');
  if (sc) sc.onclick = () => showYpCompletionCode(t.name, t.results, pct, t.correct, total);
}

// 測完 → 產生 YP 完成碼給家長（含 QR、可複製，附一行白話摘要）
function showYpCompletionCode(name, results, pct, correct, total) {
  const code = encodeYpCompletion(State.profile.id, results);
  const wordN = Object.keys(results).length;
  let spT = 0, spOk = 0, seT = 0, seOk = 0, mnT = 0, mnOk = 0, frT = 0, frOk = 0;
  for (const id in results) {
    const f = results[id];
    if (f & 1) { spT++; if (f & 2) spOk++; }
    if (f & 4) { seT++; if (f & 8) seOk++; }
    if (f & 16) { mnT++; if (f & 32) mnOk++; }
    if (f & 64) { frT++; if (f & 128) frOk++; }
  }
  const summary = `【YP 測驗】${esc(State.profile.name)}・${esc(name)}\n`
    + `做了 ${wordN} 字，得分 ${pct} 分（${correct}/${total}）\n`
    + (spT ? `拼字 ${spOk}/${spT}　` : '') + (mnT ? `意思 ${mnOk}/${mnT}　` : '') + (frT ? `自由 ${frOk}/${frT}　` : '') + (seT ? `造句 ${seOk}/${seT}` : '') + '\n'
    + `YP完成碼（請貼到家長電腦「家長專區→輸入完成碼」）：\n${code}`;
  const m = document.getElementById('modal');
  m.innerHTML = `
    <div class="modal-box center">
      <h3>📤 YP 完成碼</h3>
      <p class="hint-area">傳給家長貼進電腦「家長專區 → 輸入完成碼」，就會記錄 ${esc(State.profile.name)} 做過的 YP 字。</p>
      ${code.length <= 800 ? qrSvg(code) : '<p class="hint-area">字數較多，請用下方文字複製傳送。</p>'}
      <textarea class="answer-input code-box" readonly rows="5">${esc(summary)}</textarea>
      <div class="btn-row">
        <button class="btn primary" id="ypc-copy">複製完成碼</button>
        <button class="btn" id="ypc-close">關閉</button>
      </div>
    </div>`;
  m.classList.add('show');
  document.getElementById('ypc-copy').onclick = async () => {
    const ok = await copyToClipboard(summary);
    document.getElementById('ypc-copy').textContent = ok ? '✅ 已複製' : '請長按上方文字複製';
  };
  document.getElementById('ypc-close').onclick = () => m.classList.remove('show');
}

// YP 測驗類型追蹤（哪些字測過拼字/造句），供 S-3 進度用
async function getYpTested(pid) { return (await getMeta(`ypTested::${pid}`)) || {}; }
async function markYpTested(pid, id, kind) {
  const m = await getYpTested(pid);
  if (!m[id]) m[id] = {};
  m[id][kind] = true;
  await setMeta(`ypTested::${pid}`, m);
}

export { renderYp, Yp, loadBook, ensureBooksLoaded, recordIdOf, recordTarget, vocabMatch, getYpTested, encodeYpCompletion, decodeYpCompletion, extractYpCompletions, encodeYpQuiz, decodeYpQuiz, extractYpQuizzes, startYpTestByIds, getBook, levelEntries, unitEntries, printYpEntries, openYpTypePicker, startYpTest };
