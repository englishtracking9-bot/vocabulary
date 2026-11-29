// sync.js — 雲端同步「階段 C＋D」：本地優先、背景同步（Supabase 表 sync_store）
//
// 原則
//  1. 本機 IndexedDB 永遠是主要儲存：離線照常學習；連得上就在背景把變更推上雲端、拉下其他裝置的更新。
//  2. 不改任何寫入流程：用「比對指紋」找出這台裝置改了什麼（syncState 記住上次同步時每筆資料的指紋），
//     所以 recordAnswer 等既有流程完全不用動。
//  3. 衝突：同一筆資料兩邊都改過 →
//       學習紀錄等有時間戳的資料：以「最後修改時間」較新的為準（逐字比，不會整批覆蓋）；
//       清單類設定（已完成的字、讀過的單元、錯題本、圖卡成績…）：兩邊「合併」，不丟任何一邊。
//  4. 第一次同步（階段 D）就是同一套流程：雲端沒有的上傳、雲端有的逐筆合併。
//  5. 任何錯誤都不丟例外、不擋學習；只在右上角顯示同步狀態。
//
// 雲端列：(family_id, profile, store, key) → data(jsonb), updated_at, deleted
//   profile：justin / sonya / lc（雲端身分）；'_family' 放全家共用的自訂單字
//   key：去掉本機身分前綴後的鍵（例如 records 用 wordId），所以不同裝置的本機身分編號不同也對得上

import { getSupabase } from './cloud.js';
import { currentSession, getCloudLinks, CLOUD_IDENTITIES } from './account.js';
import {
  getAllByProfile, putAndDeleteRows, getMeta, setMeta, getProfile, putProfile,
} from './db.js';
import { registerCustomWord } from './vocab.js';

// key 帶「身分前綴」的 store（keyPath 值＝`${pid}::${key}`）與用 id 當 key 的 store
const PREFIXED = ['records', 'dailyLog', 'dayPlans'];
const BY_ID = ['manualGroups', 'testResults', 'customBooks', 'tags'];
// 每個身分各自一份、存在 meta 的進度（meta key ＝ `${name}::${pid}`）
const PROFILE_META = ['doneWords', 'mistakes', 'ypDone', 'ypRead', 'ypTested', 'picScores', 'seenBadges', 'pausedTest', 'parentSchedule'];
// 清單／字典型的 meta：衝突時合併而不是覆蓋
const META_ARRAY_UNION = ['doneWords', 'ypRead', 'seenBadges'];
const META_OBJECT_MERGE = ['mistakes', 'ypDone', 'ypTested', 'picScores'];

const TABLE = 'sync_store';
const PAGE = 1000;
const OVERLAP_MS = 5 * 60 * 1000; // 拉取時往回多看 5 分鐘，容忍裝置時鐘誤差（重複套用是無害的）

let _running = null;
let _timer = null;
let _status = { state: 'idle', at: 0, msg: '', pulled: 0, pushed: 0 };
let _onRemoteChange = null; // (affectsActiveProfile:boolean) => void

export function syncStatus() { return { ..._status }; }

// ---------- 小工具 ----------
function stable(v) {
  if (v === null || typeof v !== 'object') return JSON.stringify(v);
  if (Array.isArray(v)) return '[' + v.map(stable).join(',') + ']';
  return '{' + Object.keys(v).sort().filter((k) => v[k] !== undefined).map((k) => JSON.stringify(k) + ':' + stable(v[k])).join(',') + '}';
}
// 指紋（忽略 meta 推送時附加的 _ts，避免兩台裝置互相判定「有改」而來回推）
function hash(v) {
  if (v && typeof v === 'object' && !Array.isArray(v) && v._ts !== undefined) { const { _ts, ...rest } = v; v = rest; }
  const s = stable(v);
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193); }
  return (h >>> 0).toString(36) + ':' + s.length;
}
const tsOf = (d) => (d && (d.updatedAt || d.createdAt || d._ts)) || 0;
const isPlain = (o) => o && typeof o === 'object' && !Array.isArray(o);
const valTs = (v) => (isPlain(v) ? (v.at || v.ts || v.updatedAt || v.lastAt || v.time || 0) : 0);

// 字典合併：兩邊都有的 key → 有時間戳就取新的；沒時間戳的物件往下一層合併；其他保留本機
function mergeObj(local, remote) {
  const out = { ...(remote || {}) };
  for (const [k, lv] of Object.entries(local || {})) {
    if (!(k in out)) { out[k] = lv; continue; }
    const rv = out[k];
    if (isPlain(lv) && isPlain(rv) && !valTs(lv) && !valTs(rv)) out[k] = mergeObj(lv, rv);
    else if (valTs(rv) > valTs(lv)) out[k] = rv;
    else out[k] = lv;
  }
  return out;
}
function unionArr(a, b) {
  const seen = new Set(); const out = [];
  for (const x of [...(b || []), ...(a || [])]) { const k = stable(x); if (!seen.has(k)) { seen.add(k); out.push(x); } }
  return out;
}

// ---------- 本機 → 雲端中性格式 ----------
// 回傳 Map("store|key" → data)
async function collectLocal(pid) {
  const m = new Map();
  for (const store of PREFIXED) {
    for (const row of await getAllByProfile(store, pid)) {
      const key = String(row.key).startsWith(pid + '::') ? String(row.key).slice(pid.length + 2) : String(row.key);
      const { key: _k, profileId: _p, ...data } = row;
      m.set(`${store}|${key}`, data);
    }
  }
  for (const store of BY_ID) {
    for (const row of await getAllByProfile(store, pid)) {
      const { profileId: _p, ...data } = row;
      m.set(`${store}|${row.id}`, data);
    }
  }
  for (const name of PROFILE_META) {
    const v = await getMeta(`${name}::${pid}`, undefined);
    if (v !== undefined && v !== null) m.set(`meta|${name}`, { value: v });
  }
  const p = await getProfile(pid);
  if (p && p.settings) m.set('profile|settings', { settings: p.settings });
  return m;
}

async function collectFamily() {
  const m = new Map();
  const cw = await getMeta('customWords', null);
  if (cw && cw.length) m.set('meta|customWords', { value: cw });
  return m;
}

// 雲端資料寫回本機（pid＝這台裝置上對應的身分；pid 為 null 代表全家共用）
async function applyLocal(pid, store, key, data, deleted) {
  if (store === 'meta') {
    if (pid === null) {
      if (key === 'customWords') {
        const list = deleted ? [] : (data.value || []);
        await setMeta('customWords', list);
        for (const e of list) { try { registerCustomWord(e); } catch (er) { /* 重複註冊略過 */ } }
      }
      return;
    }
    await setMeta(`${key}::${pid}`, deleted ? null : data.value);
    return;
  }
  if (store === 'profile') {
    if (deleted || !data || !data.settings) return;
    const p = await getProfile(pid);
    if (p) { p.settings = { ...p.settings, ...data.settings }; await putProfile(p); }
    return;
  }
  if (PREFIXED.includes(store)) {
    const full = `${pid}::${key}`;
    if (deleted) await putAndDeleteRows(store, [], [full]);
    else await putAndDeleteRows(store, [{ ...data, key: full, profileId: pid }], []);
    return;
  }
  if (BY_ID.includes(store)) {
    if (deleted) await putAndDeleteRows(store, [], [key]);
    else await putAndDeleteRows(store, [{ ...data, id: key, profileId: pid }], []);
  }
}

// 衝突解決：回傳要保留的 data
function resolve(store, key, localData, remoteData) {
  if (store === 'meta') {
    if (META_ARRAY_UNION.includes(key) || key === 'customWords') {
      if (key === 'customWords') {
        const byId = new Map();
        for (const e of [...(remoteData.value || []), ...(localData.value || [])]) byId.set(e.id, e);
        return { value: [...byId.values()] };
      }
      return { value: unionArr(localData.value, remoteData.value) };
    }
    if (META_OBJECT_MERGE.includes(key)) return { value: mergeObj(localData.value, remoteData.value) };
    return (remoteData._ts || 0) > (localData._ts || 0) ? remoteData : localData;
  }
  return tsOf(remoteData) > tsOf(localData) ? remoteData : localData;
}

// ---------- 雲端存取 ----------
async function fetchRemote(sb, ident, sinceIso) {
  const rows = [];
  for (let from = 0; ; from += PAGE) {
    let q = sb.from(TABLE).select('store,key,data,updated_at,deleted').eq('profile', ident);
    if (sinceIso) q = q.gt('updated_at', sinceIso);
    const { data, error } = await q.order('updated_at', { ascending: true }).range(from, from + PAGE - 1);
    if (error) throw error;
    rows.push(...(data || []));
    if (!data || data.length < PAGE) break;
  }
  return rows;
}

async function pushRows(sb, rows) {
  for (let i = 0; i < rows.length; i += 400) {
    const { error } = await sb.from(TABLE).upsert(rows.slice(i, i + 400), { onConflict: 'family_id,profile,store,key' });
    if (error) throw error;
  }
}

// ---------- 同步一個雲端身分 ----------
async function syncOne(sb, familyId, ident, pid) {
  const stKey = `syncState::${ident}`;
  let st = await getMeta(stKey, null);
  if (!st || st.pid !== pid) st = { pid, cursor: null, hashes: {} };

  const local = pid === null ? await collectFamily() : await collectLocal(pid);
  const since = st.cursor ? new Date(new Date(st.cursor).getTime() - OVERLAP_MS).toISOString() : null;
  const remote = await fetchRemote(sb, ident, since);

  let pulled = 0;
  let maxCursor = st.cursor;
  // 1) 拉下來
  for (const r of remote) {
    if (!maxCursor || r.updated_at > maxCursor) maxCursor = r.updated_at;
    const k = `${r.store}|${r.key}`;
    const L = local.get(k);
    const base = st.hashes[k];
    const localDirty = L ? hash(L) !== base : base !== undefined;
    if (r.deleted) {
      if (L && !localDirty) { await applyLocal(pid, r.store, r.key, null, true); local.delete(k); pulled++; }
      if (!L || !localDirty) delete st.hashes[k];
      continue;
    }
    const rd = r.data || {};
    const rh = hash(rd);
    if (base !== undefined && rh === base) continue;             // 雲端這筆自上次同步後沒變 → 以本機為準（含本機刪除）
    if (L && hash(L) === rh) { st.hashes[k] = rh; continue; } // 內容一樣
    let keep;
    if (!L || !localDirty) keep = rd;           // 本機沒改過（或本機沒有）→ 用雲端
    else keep = resolve(r.store, r.key, L, rd); // 兩邊都改過 → 依規則合併／取新
    if (!L || hash(keep) !== hash(L)) { await applyLocal(pid, r.store, r.key, keep, false); pulled++; }
    local.set(k, keep);
    st.hashes[k] = rh; // 基準＝雲端版本；若 keep 不同於雲端，下面會再推上去
  }

  // 2) 推上去
  const now = new Date().toISOString();
  const rows = [];
  const newHashes = {};
  for (const [k, data] of local) {
    const h = hash(data);
    if (h === st.hashes[k]) continue;
    const i = k.indexOf('|');
    const store = k.slice(0, i), key = k.slice(i + 1);
    // meta／profile 沒有自己的時間戳 → 推送時附上「這次發現有改」的時間，供兩邊都改時判斷新舊
    const payload = (store === 'meta' || store === 'profile') ? { ...data, _ts: Date.now() } : data;
    rows.push({ family_id: familyId, profile: ident, store, key, data: payload, updated_at: now, deleted: false });
    newHashes[k] = h;
  }
  for (const k of Object.keys(st.hashes)) {
    if (local.has(k)) continue;
    const i = k.indexOf('|');
    rows.push({ family_id: familyId, profile: ident, store: k.slice(0, i), key: k.slice(i + 1), data: null, updated_at: now, deleted: true });
    newHashes[k] = null;
  }
  if (rows.length) await pushRows(sb, rows);
  for (const [k, h] of Object.entries(newHashes)) {
    if (h === null) delete st.hashes[k];
    else st.hashes[k] = h;
  }
  st.cursor = maxCursor;
  await setMeta(stKey, st);
  return { pulled, pushed: rows.length };
}

// ---------- 對外：執行一次同步 ----------
export async function runSync(reason = '') {
  if (_running) return _running;
  _running = (async () => {
    const sb = getSupabase();
    const sess = currentSession();
    if (!sb || !sess) { setStatus('off'); return null; }
    if (typeof navigator !== 'undefined' && navigator.onLine === false) { setStatus('offline'); return null; }
    const links = (await getCloudLinks()) || {};
    setStatus('syncing');
    let pulled = 0, pushed = 0, activeTouched = false;
    try {
      const familyId = sess.user.id;
      const activePid = (await getMeta('activeProfile', null));
      for (const idt of CLOUD_IDENTITIES) {
        const pid = links[idt.key];
        if (!pid) continue;
        const r = await syncOne(sb, familyId, idt.key, pid);
        pulled += r.pulled; pushed += r.pushed;
        if (r.pulled && pid === activePid) activeTouched = true;
      }
      const f = await syncOne(sb, familyId, '_family', null);
      pulled += f.pulled; pushed += f.pushed;
      _status = { state: 'ok', at: Date.now(), msg: '', pulled, pushed };
      paint();
      if (pulled && _onRemoteChange) { try { _onRemoteChange(activeTouched); } catch (e) { /* */ } }
      return { pulled, pushed };
    } catch (e) {
      const m = String((e && (e.message || e.code)) || e);
      console.warn('[sync] 同步失敗', reason, e);
      setStatus(/fetch|network|failed|load failed/i.test(m) ? 'offline' : 'error', m);
      return null;
    }
  })();
  try { return await _running; } finally { _running = null; }
}

// 啟動背景同步（登入且設定好對應後呼叫一次）
export function startSync({ onRemoteChange } = {}) {
  _onRemoteChange = onRemoteChange || null;
  ensurePill();
  if (_timer) clearInterval(_timer);
  _timer = setInterval(() => { if (document.visibilityState === 'visible') runSync('interval'); }, 60 * 1000);
  document.addEventListener('visibilitychange', () => { runSync(document.visibilityState === 'visible' ? 'visible' : 'hidden'); });
  window.addEventListener('online', () => runSync('online'));
  window.addEventListener('offline', () => setStatus('offline'));
}

// ---------- 右上角同步狀態 ----------
function setStatus(state, msg = '') { _status = { ..._status, state, msg }; paint(); }

function ensurePill() {
  if (document.getElementById('sync-pill')) return;
  const header = document.querySelector('.app-header .title');
  if (!header) return;
  const b = document.createElement('button');
  b.id = 'sync-pill';
  b.className = 'sync-pill';
  b.type = 'button';
  b.onclick = () => { location.hash = '#settings'; };
  header.appendChild(b);
  paint();
}

function paint() {
  const b = document.getElementById('sync-pill');
  if (!b) return;
  const s = _status.state;
  const map = {
    idle: ['☁️', '尚未同步', ''], syncing: ['☁️⟳', '同步中…', 'busy'], ok: ['☁️✓', '已同步', 'ok'],
    offline: ['☁️✕', '離線，連網後會自動同步', 'off'], error: ['☁️!', '同步失敗', 'err'], off: ['', '', 'hide'],
  };
  const [icon, title, cls] = map[s] || map.idle;
  b.textContent = icon;
  b.title = title;
  b.dataset.state = cls;
  b.style.display = cls === 'hide' ? 'none' : '';
}

export function syncStatusText() {
  const s = _status;
  const t = s.at ? new Date(s.at).toLocaleTimeString('zh-TW', { hour: '2-digit', minute: '2-digit' }) : '';
  switch (s.state) {
    case 'syncing': return '同步中…';
    case 'ok': return `已同步（${t}）${s.pulled ? `，下載 ${s.pulled} 筆更新` : ''}`;
    case 'offline': return '目前離線：紀錄先存在這台裝置，連網後會自動同步。';
    case 'error': return `同步失敗：${s.msg}（不影響學習，稍後會自動再試）`;
    default: return '尚未同步';
  }
}
