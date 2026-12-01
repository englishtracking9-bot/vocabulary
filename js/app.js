// app.js — 入口：啟動、路由、身分切換、SW 註冊（G1 拆分後的常駐核心）
import { ensureAccount } from './account.js';
import { runSync, startSync } from './sync.js';
import { renderCustomBooks } from './books.js';
import { initCloud } from './cloud.js';
import { renderCalendar } from './daily.js';
import { renderFlash } from './flashcards.js';
import { getAllProfiles, getMeta, getProfile, openDB, putProfile, setMeta } from './db.js';
import { loadGroupsIndex, loadRoots } from './grouping.js';
import { renderHome, renderLearnHub, renderSixHub } from './home.js';
import { renderLookup } from './lookupui.js';
import { renderSettings } from './more.js';
import { renderGroups, renderMyWords } from './mywords.js';
import { scheduleForegroundReminder, syncReminderMeta } from './notify.js';
import { renderMistakes } from './mistakes.js';
import { renderManualBuilder, renderParentZone } from './parent.js';
import { loadPicCards, renderPicCards } from './piccards.js';
import { renderQuiz } from './quizui.js';
import { renderReport, resetReportDate } from './reportui.js';
import { renderRoots } from './rootsui.js';
import { renderScan } from './scan.js';
import { ensureBooksLoaded, renderYp } from './ypbook.js';
import { $main, DEFAULT_PROFILES, LEGACY_PROFILE_NAMES, State, refreshMastered } from './state.js';
import { esc } from './util.js';
import { loadVocab, registerCustomWord } from './vocab.js';


// ---------- 啟動 ----------
async function init() {
  try {
    await openDB();
    await loadVocab();
    await loadGroupsIndex();
    await loadRoots();
    await loadCustomWords();
    await loadPicCards(); // 🖼️ 圖解記憶卡（失敗不影響啟動）
    await ensureBooksLoaded(); // 預載 YP 單字書＋註冊 YP 專屬字（供報告/統計顯示）
    await ensureProfiles();

    // ☁️ 階段 B：家庭帳號登入＋這台裝置的身分對應（雲端連不上時可「先離線使用」，絕不擋住學習）
    const acct = await ensureAccount();
    // ☁️ 階段 C／D：開 App 先同步一次（最多等 6 秒，離線或太慢就先用本機資料，背景繼續同步）
    if (acct.mode === 'cloud') {
      await Promise.race([runSync('boot'), new Promise((r) => setTimeout(r, 6000))]);
    }

    const activeId = (await getMeta('activeProfile')) || DEFAULT_PROFILES[0].id;
    State.profile = (await getProfile(activeId)) || (await getProfile(DEFAULT_PROFILES[0].id));
    await refreshMastered();

    renderHeader();
    window.addEventListener('hashchange', route);
    // 導覽列：即使 hash 沒變也要重繪（例如在日曆子頁點「日曆」要回到月曆）
    document.querySelectorAll('.nav-btn').forEach((b) => {
      b.addEventListener('click', () => go(b.dataset.route));
    });
    if (!location.hash) location.hash = '#home';
    route();

    registerServiceWorker();
    if (acct.mode === 'cloud') startSync({ onRemoteChange: onRemoteSync });
    // 每日提醒：同步設定到 meta 供 SW 背景讀取，並在前景排程
    syncReminderMeta(State.profile);
    scheduleForegroundReminder(State.profile);
    // 雲端同步地基（階段 A）：只做一次安全探測，不改 UI、不阻塞、永不丟例外
    initCloud();
  } catch (e) {
    console.error(e);
    $main().innerHTML = `<div class="card"><p>⚠️ 啟動失敗：${esc(e.message)}</p>
      <p>請確認 data/vocab.json 已產生（執行 scripts/build_vocab.py）。</p></div>`;
  }
}

// 背景同步下載到別台裝置的更新後：更新目前身分的設定與「已熟記」集合；
// 只有在不會打斷作答的頁面才自動重畫（作答、測驗、日曆學習中不重畫）
const SAFE_REDRAW = new Set(['#home', '#report', '#six']); // 圖卡頁（測驗在頁內進行）、單字本等不自動重畫
async function onRemoteSync(activeTouched) {
  if (!activeTouched || !State.profile) return;
  const fresh = await getProfile(State.profile.id);
  if (fresh) State.profile = fresh;
  await refreshMastered();
  if (SAFE_REDRAW.has(location.hash || '#home') && !document.querySelector('#modal.show')) route();
}

async function ensureProfiles() {
  const existing = await getAllProfiles();
  if (!existing.length) {
    for (const p of DEFAULT_PROFILES) await putProfile(p);
    return;
  }
  // 一次性遷移：預設名改為 Justin / Sonya。只在名稱仍是舊預設時改，
  // 使用者在設定裡自訂過的名稱不動；進度資料（records 等）完全不碰。
  for (const p of existing) {
    if (LEGACY_PROFILE_NAMES[p.id] && p.name === LEGACY_PROFILE_NAMES[p.id]) {
      const def = DEFAULT_PROFILES.find((d) => d.id === p.id);
      if (def) { p.name = def.name; await putProfile(p); }
    }
  }
}

async function loadCustomWords() {
  const custom = (await getMeta('customWords')) || [];
  for (const e of custom) registerCustomWord(e);
}

// ---------- 身分切換 ----------
// 切換作答身分（頂部按鈕與「掃到別人的題」的一鍵切換共用這一個入口）
async function switchProfile(pid) {
  State.profile = await getProfile(pid);
  await setMeta('activeProfile', State.profile.id);
  State.session = null;
  resetReportDate(); // 報告日期回到今天
  await refreshMastered();
  syncReminderMeta(State.profile);
  scheduleForegroundReminder(State.profile);
  renderHeader();
}

function renderHeader() {
  const el = document.getElementById('profile-switch');
  el.innerHTML = '';
  // 取得身分清單後渲染按鈕
  getAllProfiles().then((profiles) => {
    el.innerHTML = profiles.map((p) =>
      `<button class="pf-btn ${p.id === State.profile.id ? 'active' : ''}" data-pid="${p.id}">${esc(p.name)}</button>`
    ).join('');
    el.querySelectorAll('.pf-btn').forEach((b) => {
      b.addEventListener('click', async () => {
        await switchProfile(b.dataset.pid);
        route();
      });
    });
  });
}

// ---------- 路由 ----------
const ROUTES = {
  '#home': renderHome,
  '#quiz': renderQuiz,
  '#calendar': renderCalendar,
  '#lookup': renderLookup,
  '#mywords': renderMyWords,
  '#groups': renderGroups,
  '#manual': renderManualBuilder,
  '#roots': renderRoots,
  '#report': renderReport,
  '#more': renderHome,   // 舊「更多」頁併入新首頁大按鈕；保留路由避免舊書籤/返回失效
  '#six': renderSixHub,  // 📚 學測6000 專區入口
  '#yp': renderYp,       // 📖 YP 單字書獨立專區
  '#parent': renderParentZone,
  '#custombook': renderCustomBooks,
  '#scan': renderScan,
  '#mistakes': renderMistakes,
  '#flash': renderFlash,
  '#settings': renderSettings,
  '#pics': renderPicCards, // 🖼️ 圖解記憶卡
  '#learn': renderLearnHub, // 📚 學習分頁（第 4 步）
};

// 不在底部導覽的子頁：一律歸「首頁」分頁高亮（都從首頁大按鈕進出）
// 第 4 步：底部 4 分頁＝今天(#home)／學習(#learn)／測驗(#quiz)／單字總表(#mywords)，子頁歸到所屬分頁高亮
const NAV_OF = {
  '#calendar': '#home', '#report': '#home', '#settings': '#home', '#more': '#home', '#parent': '#home', '#manual': '#home',
  '#six': '#learn', '#yp': '#learn', '#custombook': '#learn', '#pics': '#learn', '#lookup': '#learn', '#roots': '#learn', '#flash': '#learn',
  '#scan': '#quiz', '#mistakes': '#quiz',
  '#groups': '#mywords',
};

function route() {
  const hash = location.hash || '#home';
  const fn = ROUTES[hash] || renderHome;
  const navHash = NAV_OF[hash] || hash;
  document.querySelectorAll('.nav-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.route === navHash);
  });
  fn();
}

// 導覽：設定 hash 並強制重繪（即使 hash 未變）
function go(hash) {
  if (location.hash === hash) route();
  else location.hash = hash;
}

// ---------- Service Worker（含自動更新到新版） ----------
function registerServiceWorker() {
  if (!('serviceWorker' in navigator)) return;
  const hadController = !!navigator.serviceWorker.controller;
  let firstInstall = !hadController;
  let refreshing = false;

  navigator.serviceWorker.register('./service-worker.js')
    .then((reg) => {
      reg.update();
      // iOS/Android PWA 常從記憶體恢復而不重新載入頁面 → 回到前景時主動檢查更新
      document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') reg.update().catch(() => {});
      });
      // 若新版 SW 已下載完在等待（舊版卡住的情況），直接請它接管 → 觸發 controllerchange 重整
      if (reg.waiting) reg.waiting.postMessage('skipWaiting');
      reg.addEventListener('updatefound', () => {
        const nw = reg.installing;
        if (!nw) return;
        nw.addEventListener('statechange', () => {
          if (nw.state === 'installed' && navigator.serviceWorker.controller) nw.postMessage('skipWaiting');
        });
      });
    })
    .catch((e) => console.warn('SW 註冊失敗', e));

  // 當新版 SW 接管時自動重整一次（首次安裝不重整，避免無謂刷新）
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (firstInstall) { firstInstall = false; return; }
    if (refreshing) return;
    refreshing = true;
    location.reload();
  });
}

window.addEventListener('DOMContentLoaded', init);

export { go, renderHeader, route, switchProfile };
