#!/usr/bin/env python3
"""Parameterized static HTML generator for the work-visual review panel.

Usage:
    python3 build_panel.py --output index.html
    python3 build_panel.py --config panel_config.json --output out/index.html
"""
import argparse
import json
from pathlib import Path

DEFAULT_CONFIG = {
    "title": "Work-Visual · 多相机视频 + 实时曲线联动审核展示台（Demo）",
    "subtitle": "模板示例（1 条合成 Demo Case）：支持主模型 / GT 下拉 / 同系叠加切换、点击曲线跳帧、视频+曲线框联动全屏放大，以及本地审核分桶与 JSON/CSV 导出。",
    "metric_name": "TTS",
    "fps": 5.0,
    "video_aspect": "1600/618",
    "video_url_root": "./videos",
    "storage_key": "work_visual_demo_reviews_v1",
    "export_prefix": "work_visual_reviews",
    "catalog_scripts": ["./demo_catalog.js", "./demo_ready_videos.js"],
    "tabs": [
        {"id": "pos", "label": "Demo Cases (1)", "global_var": "POS_CATALOG", "is_safe": False},
    ],
    "models": [
        {"name": "Model-Primary", "color": "#f52828"},
        {"name": "Model-Compare", "color": "#3cd2ff"},
    ],
    "gt_options": [
        {"key": "gt_a", "label": "GT-Primary (real_8)"},
        {"key": "gt_b", "label": "GT-Alt (ackermann_8)"},
    ],
    "default_primary": "Model-Primary",
    "default_gt": "gt_a",
    "default_enabled": ["Model-Primary", "Model-Compare"],
    "thresholds": [1.0, 0.8, 0.6, 0.4, 0.2],
    "reasons": [
        "正常危险场景（真未召回）",
        "GT明显错位或异常（Pred较好，GT有问题）",
        "GT明显错位或异常（GT有问题，Pred也不好）",
        "Safe 真实误触（需压制）",
        "Safe 存在真实风险（非误触）",
        "其他/需复核",
    ],
    "charts": [],
}


def render_html(cfg: dict) -> str:
    tabs = cfg["tabs"]
    models = cfg["models"]
    gt_options = cfg["gt_options"]
    thresholds = cfg.get("thresholds", [1.0, 0.8, 0.6, 0.4, 0.2])
    charts = cfg.get("charts", [])
    fps = float(cfg.get("fps", 5.0))
    metric = cfg.get("metric_name", "TTS")
    aspect = cfg.get("video_aspect", "1600/618")

    tab_btns = "\n".join(
        f'  <button class="tab-btn{" active" if i == 0 else ""}" data-tab="{t["id"]}">{t["label"]}</button>'
        for i, t in enumerate(tabs)
    )
    if charts:
        tab_btns += '\n  <button class="tab-btn" data-tab="charts">总览指标图</button>'

    thr_opts = "\n".join(
        f'  <option value="{t:.1f}"{" selected" if i == 0 else ""}>阈值 {t:.1f}s</option>'
        for i, t in enumerate(thresholds)
    )
    charts_html = "\n".join(
        f'  <article style="margin-bottom:16px"><h2>{c["title"]}</h2><img src="{c["src"]}" alt="{c["title"]}"></article>'
        for c in charts
    )
    scripts_html = "\n".join(f'<script src="{s}"></script>' for s in cfg["catalog_scripts"])

    models_js = json.dumps([m["name"] for m in models], ensure_ascii=False)
    colors_js = json.dumps({m["name"]: m["color"] for m in models}, ensure_ascii=False)
    gt_opts_js = json.dumps(gt_options, ensure_ascii=False)
    tabs_js = json.dumps(tabs, ensure_ascii=False)
    reasons_js = json.dumps(cfg["reasons"], ensure_ascii=False)
    default_enabled_js = json.dumps(cfg.get("default_enabled", [models[0]["name"]]), ensure_ascii=False)

    return f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{cfg["title"]}</title>
<style>
body{{margin:24px;background:#131c25;color:#e9eff4;font:16px system-ui;line-height:1.65}}
a{{color:#93d5ff}}
button,select,input,textarea{{font:inherit;border:1px solid #536778;border-radius:5px;background:#233140;color:#f3f7fa;padding:6px 10px}}
button{{cursor:pointer}}button:hover{{background:#3b5265}}
button.active{{border-color:#93d5ff;background:#2c4a63}}
button.keep{{border-color:#5cae8a}}button.exclude{{border-color:#d99382}}
button:disabled{{opacity:.45;cursor:not-allowed}}
textarea{{width:calc(100% - 24px);min-height:55px}}
header{{max-width:1360px}}
.bar{{position:sticky;top:0;background:#18232e;padding:12px;z-index:2;display:flex;gap:10px;flex-wrap:wrap;align-items:center;border-bottom:1px solid #2e4152}}
.bucket-stats{{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;padding:10px;background:#1a2632;border-radius:6px;font-size:13px}}
.bchip{{background:#253848;border:1px solid #3c5468;border-radius:4px;padding:3px 8px;cursor:pointer}}
.bchip:hover{{background:#324c61}}
.bchip.active{{border-color:#93d5ff;background:#2c4a63}}
main{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(580px,100%),1fr));gap:18px;margin-top:18px}}
article{{background:#1c2935;padding:16px;border:1px solid #374d60;border-radius:8px}}
article img{{width:100%;background:#0e151c;min-height:180px}}
h2{{font-size:18px;margin:0 0 6px}}
.small{{color:#b4c5d4;font-size:14px}}.saved{{color:#8ee4b9}}
.actions{{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0;align-items:center}}
#pager{{margin:20px;display:flex;gap:16px;align-items:center}}
.placeholder{{padding:28px;background:#283745;color:#c8d6e0;border-radius:6px}}
label{{display:inline-flex;gap:6px;align-items:center}}
.status{{min-height:25px}}#search{{min-width:190px}}
.chip{{background:#2a4052;border-radius:4px;padding:2px 7px;display:inline-block}}
.curve-box{{background:#0e151c;border:1px solid #2e4152;border-radius:6px;padding:6px;margin-top:8px}}
.curve-box canvas{{width:100%;display:block;cursor:pointer}}
.media-stage{{display:flex;flex-direction:column}}
.media-stage.zoomed,.media-stage:fullscreen{{position:fixed;inset:0;z-index:9999;background:#0b131b;padding:14px 20px;box-sizing:border-box;width:100vw;height:100vh;overflow:hidden;gap:6px}}
.media-stage.zoomed video,.media-stage:fullscreen video{{flex:1 1 auto;min-height:0;width:100%;height:100%;aspect-ratio:auto !important;object-fit:contain;margin-top:0 !important}}
.media-stage.zoomed .curve-box,.media-stage:fullscreen .curve-box{{flex:0 0 auto;margin-top:4px;padding:8px 10px}}
.media-stage.zoomed .curve-box canvas,.media-stage:fullscreen .curve-box canvas{{height:300px}}
.media-stage.zoomed .actions,.media-stage:fullscreen .actions{{margin:4px 0 0}}
.zoom-btn{{border-color:#50e1ff;color:#93eaff;font-weight:600}}
.readout{{font-size:13px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;color:#cfe2f3;margin-top:6px;display:flex;gap:12px;flex-wrap:wrap}}
.hidden{{display:none !important}}
.dot{{width:8px;height:8px;border-radius:50%;display:inline-block}}
.ctrl-lbl{{font-size:13px;color:#9fb3c4}}
</style>
<header>
<h1>{cfg["title"]}</h1>
<p class="small">{cfg["subtitle"]}</p>
<div class="actions">
{tab_btns}
</div>
<p id="scope-summary">正在加载数据…</p>
<div id="outcome-stats" class="bucket-stats"></div>
<div id="bucket-stats" class="bucket-stats"></div>
</header>

<div id="bar-main" class="bar">
<span class="ctrl-lbl">主模型</span>
<select id="primary-model" title="选择主模型"></select>
<span class="ctrl-lbl">GT</span>
<select id="gt-select" title="选择 GT 口径"></select>
<span class="ctrl-lbl">叠加曲线</span>
<span id="model-toggles" style="display:inline-flex;gap:6px;flex-wrap:wrap;align-items:center"></span>
<select id="thr-select" title="触发阈值">
{thr_opts}
</select>
<select id="outcome-filter" title="按命中结果筛选">
  <option value="all">全部样本</option>
  <option value="Early FP@Total">Early FP@Total</option>
  <option value="In-Window TP@Total">In-Window TP@Total</option>
  <option value="Late FN@Total">Late FN@Total</option>
  <option value="Not Recall@Total">Not Recall@Total</option>
  <option value="SafeFP">SafeFP（仅安全集）</option>
  <option value="SafeTN">SafeTN（仅安全集）</option>
</select>
<select id="bucket-filter"><option value="">按审核分桶筛选（全部）</option></select>
<label><input id="only-ready" type="checkbox" checked> 仅看已就绪视频</label>
<label><input id="unreviewed" type="checkbox"> 仅看未审核</label>
<input id="search" type="search" placeholder="搜索 clip_id / 备注">
<button id="export">导出审核 JSON</button>
<button id="export-csv">导出分桶 CSV</button>
<span id="counts" class="small"></span>
</div>

<div id="view-charts" class="hidden" style="max-width:1280px;margin-top:16px">
{charts_html}
</div>

<main id="cards"></main>
<div id="pager"><button id="prev">上一页</button><span id="page"></span><button id="next">下一页</button></div>

{scripts_html}
<script>
const reasons = {reasons_js};
const decisions = {{keep:'保留（真未召回）', exclude:'剔除（非有效样本）', uncertain:'待定'}};
const TABS = {tabs_js};
const MODELS = {models_js};
const MODEL_COLORS = {colors_js};
const GT_OPTIONS = {gt_opts_js};
const GT_COLOR = '#78dc78', WIN_COLOR = '#50e1ff', FIRST_TRIG_COLOR = '#cd73fa';
const VIDEO_URL_ROOT = {json.dumps(cfg["video_url_root"].rstrip("/"))};
const FPS = {fps};
const READY_SET = new Set(window.READY_VIDEOS || []);
const STORAGE_KEY = {json.dumps(cfg["storage_key"])};

let curTab = TABS[0].id, curThr = {thresholds[0]}, primaryModel = {json.dumps(cfg["default_primary"])}, curGtKey = {json.dumps(cfg["default_gt"])};
let enabledModels = new Set({default_enabled_js});
let reviews = {{}}, page = 0; const size = 6;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}}[c]));

function getGtArr(clip, gtKey){{
  if(clip.gt && clip.gt[gtKey]) return clip.gt[gtKey];
  return clip[gtKey] || clip.gt_tts || [];
}}
function getGtLabel(gtKey){{ return (GT_OPTIONS.find(o => o.key === gtKey) || {{label:gtKey}}).label; }}

try{{ reviews = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{{}}'); }}catch(e){{ reviews = {{}}; }}

function classifyClip(clip, mname, gtKey, T){{
  const md = clip.models?.[mname];
  if(!md) return {{cat:'Other', label:'—', anchor:null, firstTrig:null, win:null}};
  const pts = md.pred_tts;
  const firstIdx = pts.findIndex(v => v !== null && v <= T);
  if(clip.split === 'safe'){{
    const vals = pts.filter(v => v !== null);
    const minT = vals.length ? Math.min(...vals) : 2.0;
    if(firstIdx >= 0) return {{cat:'SafeFP', label:`SafeFP（最低 ${{minT.toFixed(2)}}s）`, anchor:null, firstTrig:firstIdx, win:null}};
    return {{cat:'SafeTN', label:`SafeTN（最低 ${{minT.toFixed(2)}}s）`, anchor:null, firstTrig:null, win:null}};
  }}
  const gtArr = getGtArr(clip, gtKey);
  const anchorIdx = gtArr.findIndex(v => v !== null && v <= T + 1e-6);
  if(anchorIdx < 0) return {{cat:'NoAnchor', label:'No Anchor', anchor:null, firstTrig:firstIdx>=0?firstIdx:null, win:null}};
  const st = Math.max(anchorIdx - 1, 0), en = Math.min(anchorIdx + 1, clip.n_frames - 1);
  if(firstIdx < 0) return {{cat:'Not Recall@Total', label:'Not Recall@Total', anchor:anchorIdx, firstTrig:null, win:[st, en]}};
  if(firstIdx < st) return {{cat:'Early FP@Total', label:`Early FP@Total（早 ${{st-firstIdx}} 帧）`, anchor:anchorIdx, firstTrig:firstIdx, win:[st, en]}};
  if(firstIdx <= en) return {{cat:'In-Window TP@Total', label:'In-Window TP@Total', anchor:anchorIdx, firstTrig:firstIdx, win:[st, en]}};
  return {{cat:'Late FN@Total', label:`Late FN@Total（晚 ${{firstIdx-en}} 帧）`, anchor:anchorIdx, firstTrig:firstIdx, win:[st, en]}};
}}

function drawCurve(canvas, clip, curIdx){{
  const ctx = canvas.getContext('2d'), W = canvas.width, H = canvas.height;
  ctx.clearRect(0, 0, W, H); ctx.fillStyle = '#0e151c'; ctx.fillRect(0, 0, W, H);
  const padL = 46, padR = 16, topT = 14, gap = 24, botPad = 18;
  const avail = Math.max(120, H - topT - gap - botPad);
  const topH = Math.round(avail * 0.62), botT = topT + topH + gap, botH = avail - topH;
  const pw = W - padL - padR, n = Math.max(clip.n_frames, 2);
  const xOf = i => padL + (i / (n - 1)) * pw;
  const yTts = v => topT + (1 - Math.max(0, Math.min(2, v)) / 2) * topH;
  const yDec = v => botT + (1 - Math.max(0, Math.min(1, v))) * botH;

  ctx.strokeStyle = '#243444'; ctx.lineWidth = 1; ctx.fillStyle = '#9fb3c4'; ctx.font = '10.5px monospace';
  for(const yv of [0, 0.5, 1.0, 1.5, 2.0]){{
    const y = yTts(yv); ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(yv.toFixed(1)+'s', 4, y + 3.5);
  }}
  const cls = classifyClip(clip, primaryModel, curGtKey, curThr);
  if(cls.win){{
    const x1 = Math.max(padL, xOf(cls.win[0]) - pw/(n*2)), x2 = Math.min(W - padR, xOf(cls.win[1]) + pw/(n*2));
    ctx.fillStyle = 'rgba(80,225,255,0.18)'; ctx.fillRect(x1, topT, x2 - x1, topH);
    ctx.strokeStyle = WIN_COLOR; ctx.lineWidth = 1.6; ctx.strokeRect(x1, topT, x2 - x1, topH);
    ctx.fillStyle = 'rgba(80,225,255,0.12)'; ctx.fillRect(x1, botT, x2 - x1, botH);
  }}
  if(cls.firstTrig !== null){{
    const fx = xOf(cls.firstTrig), hw = Math.max(3, pw/(n*2));
    ctx.strokeStyle = FIRST_TRIG_COLOR; ctx.lineWidth = 1.8;
    ctx.strokeRect(fx - hw, topT + 2, hw * 2, topH - 4);
  }}
  ctx.save(); ctx.strokeStyle = '#94a3b8'; ctx.setLineDash([5, 4]); ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(padL, yTts(curThr)); ctx.lineTo(W - padR, yTts(curThr)); ctx.stroke(); ctx.restore();

  function plot(arr, yFn, col, w, dash=[]){{
    if(!arr || !arr.length) return;
    ctx.save(); ctx.strokeStyle = col; ctx.lineWidth = w; if(dash.length) ctx.setLineDash(dash);
    ctx.beginPath(); let on = false;
    for(let i=0; i<arr.length; i++){{
      const v = arr[i]; if(v == null){{ on = false; continue; }}
      if(!on){{ ctx.moveTo(xOf(i), yFn(v)); on = true; }} else ctx.lineTo(xOf(i), yFn(v));
    }}
    ctx.stroke(); ctx.restore();
  }}

  if(clip.split !== 'safe') plot(getGtArr(clip, curGtKey), yTts, GT_COLOR, 2.3);
  for(const m of MODELS){{
    if((!enabledModels.has(m) && m !== primaryModel) || !clip.models?.[m]) continue;
    const isPrim = (m === primaryModel);
    plot(clip.models[m].pred_tts, yTts, MODEL_COLORS[m], isPrim ? 2.6 : 1.6, isPrim ? [] : [4, 2]);
  }}

  ctx.fillStyle = '#9fb3c4'; ctx.font = '10px monospace';
  ctx.fillText('Decision Score (0~1)', padL, botT - 4);
  ctx.strokeStyle = '#243444'; ctx.lineWidth = 1;
  for(const yv of [0, 0.5, 1.0]){{
    const y = yDec(yv); ctx.beginPath(); ctx.moveTo(padL, y); ctx.lineTo(W - padR, y); ctx.stroke();
    ctx.fillText(yv.toFixed(1), 10, y + 3.5);
  }}
  for(const m of MODELS){{
    if((!enabledModels.has(m) && m !== primaryModel) || !clip.models?.[m]) continue;
    const isPrim = (m === primaryModel);
    plot(clip.models[m].decision, yDec, MODEL_COLORS[m], isPrim ? 2.4 : 1.5, isPrim ? [] : [4, 2]);
  }}

  const cx = xOf(Math.max(0, Math.min(n - 1, curIdx)));
  ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 1.8;
  ctx.beginPath(); ctx.moveTo(cx, topT); ctx.lineTo(cx, topT + topH); ctx.moveTo(cx, botT); ctx.lineTo(cx, botT + botH); ctx.stroke();

  ctx.fillStyle = '#9fb3c4'; ctx.font = '10px monospace';
  const step = Math.max(1, Math.floor(n / 8));
  for(let i=0; i<n; i+=step) ctx.fillText('f'+clip.frame_indices[i], xOf(i)-8, H - 3);
}}

function currentTabObj(){{ return TABS.find(t => t.id === curTab) || TABS[0]; }}
function currentRows(){{ return window[currentTabObj().global_var] || []; }}

function syncControls(){{
  $('primary-model').innerHTML = MODELS.map(m => `<option value="${{esc(m)}}"${{m===primaryModel?' selected':''}}>${{esc(m)}}</option>`).join('');
  $('gt-select').innerHTML = GT_OPTIONS.map(o => `<option value="${{esc(o.key)}}"${{o.key===curGtKey?' selected':''}}>${{esc(o.label)}}</option>`).join('');
  enabledModels.add(primaryModel);
  $('model-toggles').innerHTML = MODELS.map(m => {{
    const isPrim = m === primaryModel;
    return `<label class="bchip"${{isPrim?' style="border-color:#93d5ff"':''}}><input type="checkbox" data-m="${{esc(m)}}" ${{(enabledModels.has(m)||isPrim)?'checked':''}} ${{isPrim?'disabled':''}}><span class="dot" style="background:${{MODEL_COLORS[m]}}"></span>${{esc(m)}}${{isPrim?' (主·实线)':''}}</label>`;
  }}).join('');
  $('model-toggles').querySelectorAll('input[data-m]').forEach(cb => cb.onchange = () => {{
    if(cb.checked) enabledModels.add(cb.dataset.m); else enabledModels.delete(cb.dataset.m);
    render();
  }});
}}

function save(card, decision){{
  const id = card.dataset.id, reason = card.querySelector('.reason').value, notes = card.querySelector('.notes').value.trim();
  if(decision === 'reset') delete reviews[id];
  else {{
    if(!reason){{ alert('请先选择分桶原因'); return; }}
    reviews[id] = {{clip_id:id, tab:curTab, primary_model:primaryModel, gt_key:curGtKey, threshold_s:curThr, decision, reason, notes, updated_at:new Date().toISOString()}};
  }}
  localStorage.setItem(STORAGE_KEY, JSON.stringify(reviews));
  render();
}}

function render(){{
  const isCharts = (curTab === 'charts');
  $('view-charts').classList.toggle('hidden', !isCharts);
  $('bar-main').classList.toggle('hidden', isCharts);
  $('cards').classList.toggle('hidden', isCharts);
  $('pager').classList.toggle('hidden', isCharts);
  $('outcome-stats').classList.toggle('hidden', isCharts);
  $('bucket-stats').classList.toggle('hidden', isCharts);
  if(isCharts) return;

  const tabObj = currentTabObj();
  const allRows = currentRows();
  const readyCount = allRows.filter(r => READY_SET.has(r.video_name)).length;
  const gtLbl = getGtLabel(curGtKey);
  $('scope-summary').innerHTML = `当前页签：<strong>${{esc(tabObj.label)}}</strong>（共 ${{allRows.length}} 条，已就绪视频 <strong>${{readyCount}}</strong> 条） · 主模型：<strong>${{esc(primaryModel)}}</strong> · GT：<strong>${{esc(gtLbl)}}</strong> · 阈值：<strong>${{curThr.toFixed(1)}}s</strong>`;

  const oCounts = {{}};
  for(const r of allRows){{ const c = classifyClip(r, primaryModel, curGtKey, curThr).cat; oCounts[c] = (oCounts[c]||0)+1; }}
  const curOf = $('outcome-filter').value;
  let oHtml = `<strong>按当前模型/GT/阈值分布（点击筛选）：</strong> <span class="bchip ${{curOf==='all'?'active':''}}" data-of="all">全部 (${{allRows.length}})</span>`;
  const oOrder = tabObj.is_safe ? ['SafeFP','SafeTN'] : ['Early FP@Total','In-Window TP@Total','Late FN@Total','Not Recall@Total','NoAnchor'];
  for(const k of oOrder){{ if(!oCounts[k]) continue; oHtml += ` <span class="bchip ${{curOf===k?'active':''}}" data-of="${{esc(k)}}">${{esc(k)}} (${{oCounts[k]}}, ${{(100*oCounts[k]/Math.max(1,allRows.length)).toFixed(1)}}%)</span>`; }}
  $('outcome-stats').innerHTML = oHtml;
  $('outcome-stats').querySelectorAll('.bchip').forEach(el => el.onclick = () => {{ $('outcome-filter').value = el.dataset.of; page = 0; render(); }});

  const bCounts = {{}}; let revTotal = 0;
  for(const r of allRows){{ const rv = reviews[r.clip_id]; if(rv && rv.reason){{ bCounts[rv.reason] = (bCounts[rv.reason]||0)+1; revTotal++; }} }}
  const curBf = $('bucket-filter').value;
  let bHtml = `<strong>人工审核分桶（已审 ${{revTotal}} / ${{allRows.length}}）：</strong> <span class="bchip ${{curBf===''?'active':''}}" data-b="">全部</span>`;
  for(const r of reasons) bHtml += ` <span class="bchip ${{curBf===r?'active':''}}" data-b="${{esc(r)}}">${{esc(r)}} (${{bCounts[r]||0}})</span>`;
  $('bucket-stats').innerHTML = bHtml;
  $('bucket-stats').querySelectorAll('.bchip').forEach(el => el.onclick = () => {{ $('bucket-filter').value = el.dataset.b; page = 0; render(); }});

  const onlyReady = $('only-ready').checked, ofVal = $('outcome-filter').value, bf = $('bucket-filter').value, onlyUnrev = $('unreviewed').checked, q = $('search').value.trim().toLowerCase();
  const filtered = allRows.filter(r => {{
    if(onlyReady && !READY_SET.has(r.video_name)) return false;
    const cls = classifyClip(r, primaryModel, curGtKey, curThr);
    if(ofVal !== 'all' && cls.cat !== ofVal) return false;
    const rv = reviews[r.clip_id];
    if(onlyUnrev && rv) return false;
    if(bf && (!rv || rv.reason !== bf)) return false;
    if(q && !r.clip_id.toLowerCase().includes(q) && !(rv?.notes||'').toLowerCase().includes(q)) return false;
    return true;
  }});

  page = Math.max(0, Math.min(page, Math.max(0, Math.ceil(filtered.length / size) - 1)));
  $('cards').innerHTML = '';

  for(const row of filtered.slice(page * size, (page + 1) * size)){{
    const old = reviews[row.clip_id] || {{}};
    const res = classifyClip(row, primaryModel, curGtKey, curThr);
    const ready = READY_SET.has(row.video_name);
    const vurl = `${{VIDEO_URL_ROOT}}/${{row.video_name}}`;
    const card = document.createElement('article');
    card.dataset.id = row.clip_id;
    card.innerHTML = `
      <h2>#${{row.number}} ${{esc(row.clip_id)}}</h2>
      <span class="chip">${{esc(res.label)}}</span>
      <span class="small">${{res.anchor!==null ? `${{esc(gtLbl)}} f${{row.frame_indices[res.anchor]}}，3帧窗 [f${{row.frame_indices[res.win[0]]}}, f${{row.frame_indices[res.win[1]]}}]` : 'Safe 样本'}} · 首次触发 ${{res.firstTrig!==null ? 'f'+row.frame_indices[res.firstTrig] : '无'}}</span>
      <div class="media-stage">
        ${{ready ? `<video controls controlsList="nofullscreen" playsinline preload="metadata" src="${{vurl}}" style="width:100%;aspect-ratio:{aspect};background:#0b131b;margin-top:8px" title="双击视频可联动放大视频+曲线"></video>` : `<div class="placeholder" style="margin-top:8px">视频加载中…</div>`}}
        <div class="curve-box">
          <div class="small" style="display:flex;justify-content:space-between;margin-bottom:3px;flex-wrap:wrap;gap:6px">
            <span>实时 {metric} &amp; Decision 曲线（<span style="color:#78dc78">绿=${{esc(gtLbl)}}</span> · 粗实线=主模型 · 细虚线=叠加 · <span style="color:#50e1ff">青框=3帧窗</span>）</span>
            <span class="f-label">f${{row.frame_indices[0]}}</span>
          </div>
          <canvas class="curve-cv" width="660" height="232"></canvas>
        </div>
        <div class="readout"></div>
        <div class="actions">
          <button class="zoom-btn" data-zoom="1">⛶ 放大全屏（视频+曲线联动）</button>
          <button data-jump="anchor" ${{res.anchor===null?'disabled':''}}>GT 关键帧</button>
          <button data-jump="deadline" ${{res.win===null?'disabled':''}}>评测截止</button>
          <button data-jump="first" ${{res.firstTrig===null?'disabled':''}}>预测首次触发</button>
          <button data-step="-1">上一帧</button>
          <button data-step="1">下一帧</button>
          ${{ready ? `<a href="${{vurl}}" target="_blank" rel="noopener">视频直链</a>` : ''}}
        </div>
      </div>
      <select class="reason"><option value="">选择分桶原因</option>${{reasons.map(r => `<option${{r===old.reason?' selected':''}}>${{esc(r)}}</option>`).join('')}}</select>
      <textarea class="notes" placeholder="可选备注">${{esc(old.notes || '')}}</textarea>
      <div class="actions">
        <button class="keep" data-decision="keep">保留</button>
        <button class="exclude" data-decision="exclude">剔除</button>
        <button data-decision="uncertain">待定</button>
        <button data-decision="reset">撤销审核</button>
      </div>
      <div class="status ${{old.decision?'saved':'small'}}">${{old.decision ? esc(decisions[old.decision]+' · '+old.reason) : '尚未人工审核'}}</div>
    `;
    const stage = card.querySelector('.media-stage'), zoomBtn = card.querySelector('[data-zoom]');
    const video = card.querySelector('video'), curveCv = card.querySelector('.curve-cv'), fLabel = card.querySelector('.f-label'), readout = card.querySelector('.readout');
    let curIdx = res.anchor !== null ? res.anchor : (res.firstTrig !== null ? res.firstTrig : 0);
    function resizeCurveCanvas(){{
      const isZoomed = (document.fullscreenElement === stage) || stage.classList.contains('zoomed');
      const cssW = Math.max(660, Math.round(curveCv.clientWidth || 660));
      const targetW = isZoomed ? cssW : 660, targetH = isZoomed ? 300 : 232;
      if(curveCv.width !== targetW || curveCv.height !== targetH){{ curveCv.width = targetW; curveCv.height = targetH; }}
      zoomBtn.textContent = isZoomed ? '✕ 退出联动全屏 (Esc)' : '⛶ 放大全屏（视频+曲线联动）';
    }}
    async function toggleZoom(){{
      const isFs = document.fullscreenElement === stage, isCls = stage.classList.contains('zoomed');
      if(isFs){{ try{{ await document.exitFullscreen(); }}catch(_e){{}} stage.classList.remove('zoomed'); }}
      else if(isCls){{ stage.classList.remove('zoomed'); }}
      else {{
        if(stage.requestFullscreen){{ try{{ await stage.requestFullscreen(); }}catch(_e){{ stage.classList.add('zoomed'); }} }}
        else stage.classList.add('zoomed');
      }}
      requestAnimationFrame(() => {{ resizeCurveCanvas(); syncVis(curIdx); }});
    }}
    zoomBtn.onclick = toggleZoom;
    if(video) video.addEventListener('dblclick', toggleZoom);
    stage.addEventListener('fullscreenchange', () => {{
      if(document.fullscreenElement !== stage) stage.classList.remove('zoomed');
      requestAnimationFrame(() => {{ resizeCurveCanvas(); syncVis(curIdx); }});
    }});
    window.addEventListener('keydown', ev => {{
      if(ev.key === 'Escape' && stage.classList.contains('zoomed')){{ stage.classList.remove('zoomed'); requestAnimationFrame(() => {{ resizeCurveCanvas(); syncVis(curIdx); }}); }}
    }});
    function syncVis(idx){{
      curIdx = Math.max(0, Math.min(row.n_frames - 1, idx));
      resizeCurveCanvas();
      fLabel.textContent = `f${{row.frame_indices[curIdx]}} (${{curIdx+1}}/${{row.n_frames}})`;
      drawCurve(curveCv, row, curIdx);
      const gtV = getGtArr(row, curGtKey)[curIdx];
      let h = `<span>帧: f${{row.frame_indices[curIdx]}}</span>`;
      if(row.split !== 'safe') h += `<span style="color:#78dc78">${{esc(gtLbl)}}: ${{gtV==null?'—':gtV.toFixed(2)+'s'}}</span>`;
      for(const m of MODELS){{
        if((!enabledModels.has(m) && m !== primaryModel) || !row.models?.[m]) continue;
        const pv = row.models[m].pred_tts[curIdx], dv = row.models[m].decision[curIdx];
        h += `<span style="color:${{MODEL_COLORS[m]}}">${{m}}: ${{pv==null?'—':pv.toFixed(2)+'s'}} (dec=${{dv==null?'—':dv.toFixed(2)}})</span>`;
      }}
      readout.innerHTML = h;
    }}
    function seekIdx(idx){{
      const t = Math.max(0, Math.min(row.n_frames - 1, idx));
      if(video){{
        const sec = t / FPS + 0.01;
        video.pause();
        if(video.readyState) video.currentTime = sec;
        else {{ video.addEventListener('loadedmetadata', () => {{ video.currentTime = sec; }}, {{once:true}}); video.load(); }}
      }}
      syncVis(t);
    }}
    curveCv.addEventListener('click', ev => {{
      const rc = curveCv.getBoundingClientRect();
      const x = (ev.clientX - rc.left) / rc.width * curveCv.width;
      const frac = Math.max(0, Math.min(1, (x - 46) / (curveCv.width - 62)));
      seekIdx(Math.round(frac * (row.n_frames - 1)));
    }});
    if(video){{
      let raf = null;
      function tick(){{
        const idx = Math.min(row.n_frames - 1, Math.floor(video.currentTime * FPS + 0.05));
        if(idx !== curIdx) syncVis(idx);
        if(!video.paused && !video.ended) raf = requestAnimationFrame(tick);
      }}
      video.addEventListener('play', () => {{ cancelAnimationFrame(raf); raf = requestAnimationFrame(tick); }});
      video.addEventListener('pause', () => {{ cancelAnimationFrame(raf); syncVis(Math.floor(video.currentTime * FPS + 0.05)); }});
      video.addEventListener('seeked', () => {{ syncVis(Math.floor(video.currentTime * FPS + 0.05)); }});
    }}
    card.querySelector('[data-jump="anchor"]').onclick = () => {{ if(res.anchor!==null) seekIdx(res.anchor); }};
    card.querySelector('[data-jump="deadline"]').onclick = () => {{ if(res.win!==null) seekIdx(res.win[1]); }};
    card.querySelector('[data-jump="first"]').onclick = () => {{ if(res.firstTrig!==null) seekIdx(res.firstTrig); }};
    card.querySelector('[data-step="-1"]').onclick = () => seekIdx(curIdx - 1);
    card.querySelector('[data-step="1"]').onclick = () => seekIdx(curIdx + 1);
    card.querySelectorAll('[data-decision]').forEach(b => b.onclick = () => save(card, b.dataset.decision));
    syncVis(curIdx);
    $('cards').append(card);
  }}
  if(!filtered.length) $('cards').textContent = '当前筛选没有结果。';
  $('counts').textContent = `当前筛选 ${{filtered.length}} 段（已就绪 ${{readyCount}} / ${{allRows.length}}）`;
  $('page').textContent = `第 ${{filtered.length?page+1:0}} / ${{Math.ceil(filtered.length/size)}} 页`;
  $('prev').disabled = page === 0;
  $('next').disabled = (page + 1) * size >= filtered.length;
}}

$('bucket-filter').innerHTML = '<option value="">按审核分桶筛选（全部）</option>' + reasons.map(r => `<option value="${{esc(r)}}">${{esc(r)}}</option>`).join('');
$('primary-model').onchange = () => {{ primaryModel = $('primary-model').value; syncControls(); page = 0; render(); }};
$('gt-select').onchange = () => {{ curGtKey = $('gt-select').value; page = 0; render(); }};
document.querySelectorAll('.tab-btn').forEach(btn => btn.onclick = () => {{
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  curTab = btn.dataset.tab;
  page = 0; $('outcome-filter').value = 'all'; render();
}});
$('thr-select').onchange = () => {{ curThr = parseFloat($('thr-select').value); render(); }};
['outcome-filter','bucket-filter','only-ready','unreviewed','search'].forEach(id => $(id).addEventListener(id==='search'?'input':'change', () => {{ page = 0; render(); }}));
$('prev').onclick = () => {{ page--; render(); }};
$('next').onclick = () => {{ page++; render(); }};
$('export').onclick = () => {{
  const blob = new Blob([JSON.stringify({{exported_at:new Date().toISOString(), reviews}}, null, 2)], {{type:'application/json'}});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '{cfg["export_prefix"]}.json'; a.click();
}};
$('export-csv').onclick = () => {{
  const rows = [['clip_id','tab','primary_model','gt_key','threshold_s','decision','reason','notes','updated_at']];
  for(const r of Object.values(reviews)) rows.push([r.clip_id,r.tab||'',r.primary_model||'',r.gt_key||'',r.threshold_s||'',r.decision||'',r.reason||'',r.notes||'',r.updated_at||''].map(v => '"'+String(v).replaceAll('"','""')+'"'));
  const blob = new Blob(['\\uFEFF' + rows.map(r => r.join(',')).join('\\n')], {{type:'text/csv;charset=utf-8'}});
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '{cfg["export_prefix"]}.csv'; a.click();
}};
syncControls();
render();
</script></html>"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", type=Path, default=None, help="JSON config file (optional; defaults to built-in demo config)")
    ap.add_argument("--output", type=Path, required=True, help="Output HTML path")
    args = ap.parse_args()
    cfg = dict(DEFAULT_CONFIG)
    if args.config:
        cfg.update(json.loads(args.config.read_text()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_html(cfg))
    print(f"Generated panel HTML -> {args.output}")


if __name__ == "__main__":
    main()
