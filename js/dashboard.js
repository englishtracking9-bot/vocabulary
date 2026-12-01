// dashboard.js — 家長儀表板（整合第 5 步）
// 在家長專區一次看到每個孩子：今天完成度、近 7 天、卡住的字、圖卡進度、熟練度分布。
// 資料來源＝這台裝置的 IndexedDB（雲端同步會把 Justin／Sonya／LC 的紀錄都拉到這台）。只讀，不寫任何紀錄。

import { getAllProfiles, getDailyLogsByProfile, getDayPlan, getManualGroupsByProfile, getRecordsByProfile } from './db.js';
import { wordDayDone } from './daily.js';
import { loadPicCards } from './piccards.js';
import { getTodayReviews } from './quiz.js';
import { displayCategory, isIntroduced } from './srs.js';
import { esc, prettyDate, todayStr } from './util.js';
import { getById } from './vocab.js';

function daysAgo(n) { const d = new Date(); d.setDate(d.getDate() - n); return todayStr(d); }

async function profileStats(p, picIds) {
  const today = todayStr();
  const [recs, logs, manuals, auto] = await Promise.all([
    getRecordsByProfile(p.id), getDailyLogsByProfile(p.id), getManualGroupsByProfile(p.id), getDayPlan(p.id, today),
  ]);
  // 今天要學
  const plans = [];
  if (auto && auto.group.wordIds.length) plans.push(auto);
  manuals.filter((g) => g.date === today && g.group.wordIds.length).forEach((g) => plans.push(g));
  let learnTotal = 0, learnDone = 0;
  for (const pl of plans) for (const id of pl.group.wordIds) { learnTotal++; if (wordDayDone(pl, id)) learnDone++; }
  // 今日複習（有每日上限）
  const tr = await getTodayReviews(p).catch(() => ({ list: [], reviewed: 0 }));
  const logToday = logs.find((l) => l.date === today);
  const reviewed = logToday && logToday.reviewWords ? logToday.reviewWords.length : 0;
  const reviewTotal = tr.list.length + reviewed;
  // 近 7 天
  const from = daysAgo(6);
  const week = logs.filter((l) => l.date >= from && l.date <= today);
  const ans = week.reduce((a, l) => a + (l.answerCount || 0), 0);
  const ok = week.reduce((a, l) => a + (l.correctCount || 0), 0);
  const activeDays = week.filter((l) => (l.answerCount || 0) > 0).length;
  const newWords = week.reduce((a, l) => a + ((l.newWords || []).length), 0);
  const lastLog = logs.filter((l) => (l.answerCount || 0) > 0).sort((a, b) => (a.date < b.date ? 1 : -1))[0];
  // 熟練度分布
  const cnt = { new: 0, weak: 0, mastered: 0, proficient: 0 };
  recs.forEach((r) => { cnt[displayCategory(r.status)]++; });
  // 卡住的字：目前學習中／需加強、錯 2 次以上，錯最多的前 6 個
  const stuck = recs
    .filter((r) => displayCategory(r.status) === 'weak' && (r.attempts - r.correct) >= 2)
    .sort((a, b) => (b.attempts - b.correct) - (a.attempts - a.correct))
    .slice(0, 6)
    .map((r) => ({ e: getById(r.wordId), wrong: r.attempts - r.correct }))
    .filter((x) => x.e);
  // 圖卡進度
  const recMap = new Map(recs.map((r) => [r.wordId, r]));
  const picLearned = picIds.filter((id) => { const r = recMap.get(id); return r && isIntroduced(r); }).length;
  return { learnTotal, learnDone, reviewTotal, reviewed, ans, ok, activeDays, newWords, lastDate: lastLog && lastLog.date, cnt, stuck, picLearned, total: recs.length };
}

const pct = (a, b) => (b ? Math.round(a / b * 100) : 0);
const bar = (a, b) => `<div class="tb-bar db-bar"><i style="width:${pct(a, b)}%"></i></div>`;

export async function dashboardHTML() {
  const profiles = await getAllProfiles();
  const pic = await loadPicCards().catch(() => ({ days: [] }));
  const picIds = [...new Set((pic.days || []).flatMap((d) => d.wordIds || []))];
  const today = todayStr();
  const cards = [];
  for (const p of profiles) {
    let s;
    try { s = await profileStats(p, picIds); } catch (e) { console.warn('儀表板', p.id, e); continue; }
    const learnTxt = s.learnTotal ? `${s.learnDone}/${s.learnTotal}` : '沒排';
    const revTxt = s.reviewTotal ? `${s.reviewed}/${s.reviewTotal}` : '沒到期';
    const allDone = (!s.learnTotal || s.learnDone >= s.learnTotal) && (!s.reviewTotal || s.reviewed >= s.reviewTotal);
    const last = !s.lastDate ? '還沒有作答紀錄' : s.lastDate === today ? '今天有學 ✔' : `最後學習：${prettyDate(s.lastDate)}`;
    cards.push(`<div class="db-card ${allDone && s.lastDate === today ? 'ok' : ''}">
      <div class="db-head"><b>${esc(p.name)}</b><span class="db-last ${s.lastDate === today ? 'ok' : 'warn'}">${last}</span></div>
      <div class="db-grid">
        <div><small>今天要學</small><b>${learnTxt}</b>${bar(s.learnDone, s.learnTotal)}</div>
        <div><small>今日複習</small><b>${revTxt}</b>${bar(s.reviewed, s.reviewTotal)}</div>
        <div><small>近 7 天答對率</small><b>${s.ans ? pct(s.ok, s.ans) + '%' : '—'}</b><small>${s.ans} 題・${s.activeDays}/7 天</small></div>
        <div><small>近 7 天新學</small><b>${s.newWords}</b><small>字</small></div>
      </div>
      <div class="db-line">🌱 未測 ${s.cnt.new}　🌿 學習中 ${s.cnt.weak}　🌳 已熟記 ${s.cnt.mastered}　🌲 穩固 ${s.cnt.proficient}</div>
      ${picIds.length ? `<div class="db-line">🖼️ 圖解記憶卡：學過 ${s.picLearned}/${picIds.length} 字</div>` : ''}
      ${s.stuck.length ? `<div class="db-line">🧱 卡住的字：${s.stuck.map((x) => `<span class="pp-chip ng">${esc(x.e.word)} ✘${x.wrong}</span>`).join(' ')}</div>` : ''}
    </div>`);
  }
  return `<div class="card">
    <div class="grp-head"><h3 style="margin:0">📊 孩子學習儀表板</h3><button class="btn sm" id="db-sync">🔄 同步更新</button></div>
    <p class="hint-area">資料來自雲端同步；孩子在自己手機上學完、連網後就會出現在這裡。</p>
    ${cards.join('') || '<p class="hint-area">還沒有使用者。</p>'}
  </div>`;
}
