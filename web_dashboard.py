"""Self-contained OAuth-protected RCPD IA message/embed builder.

The dashboard deliberately keeps its HTML/CSS/JS in this file so panel deployments
cannot accidentally omit a separate web/ asset directory.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import time
from datetime import datetime
from typing import Any
from urllib.parse import urlencode

import aiohttp
import discord
from aiohttp import web

log = logging.getLogger("rcpd-ia.web")
DISCORD_API = "https://discord.com/api/v10"

HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RCPD • Message Studio</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@500;600;700&display=swap');
:root{color-scheme:dark;--bg:#0e1014;--panel:#171b22;--panel2:#202630;--line:#303946;--text:#eef1f5;--muted:#9aa4b2;--red:#a51e2d;--red2:#d33c4d;--green:#57c58a;--blue:#5865f2}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px 'DM Sans',sans-serif}button,input,textarea,select{font:inherit}
.topbar{height:68px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:0 clamp(16px,3vw,42px);background:#11151b;position:sticky;top:0;z-index:5}
.brand{display:flex;align-items:center;gap:11px}.brand-mark{width:37px;height:37px;border-radius:9px;background:linear-gradient(145deg,#c22b3c,#65121d);display:grid;place-items:center;font:700 13px 'Space Grotesk'}
.brand strong,.brand small{display:block;letter-spacing:.1em}.brand strong{font:700 11px 'Space Grotesk'}.brand small{font-size:9px;color:var(--muted);margin-top:4px}
.top-actions{display:flex;align-items:center;gap:12px}.user-label{font-size:11px;color:var(--muted)}
.toolbar{display:flex;gap:7px;align-items:center;padding:11px clamp(16px,3vw,42px);border-bottom:1px solid var(--line);background:#141820;flex-wrap:wrap}
.workspace{max-width:1680px;margin:0 auto;padding:24px clamp(14px,2.4vw,36px);display:grid;grid-template-columns:minmax(500px,1.05fr) minmax(390px,.95fr);gap:28px}
.editor-column{min-width:0}.section-heading,.preview-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:18px}
.eyebrow{font-size:9px;letter-spacing:.18em;color:#d15a67;font-weight:700;margin:0 0 6px}
h1,h2,h3{font-family:'Space Grotesk';margin:0}.section-heading h1{font-size:24px}.preview-head h2{font-size:15px}
.secure-pill,.live-pill{font-size:9px;letter-spacing:.1em;color:var(--green);border:1px solid #2e694d;background:#153124;padding:6px 9px;border-radius:20px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:15px;margin-bottom:13px}
.panel-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:13px}.panel-head strong{font:600 12px 'Space Grotesk'}
.field-label{display:block;color:#dce1e8;font-size:11px;font-weight:600;margin:0 0 11px}
.field-label small{float:right;color:var(--muted);font-size:9px;font-weight:400}
input:not([type=checkbox]):not([type=color]),textarea,select{width:100%;margin-top:6px;background:#0e1218;border:1px solid var(--line);border-radius:6px;color:var(--text);padding:9px 10px;outline:none;min-height:37px}
textarea{resize:vertical;line-height:1.45}input:focus,textarea:focus,select:focus{border-color:#a63a47;box-shadow:0 0 0 2px #a63a4720}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:0 12px}.full{grid-column:1/-1}
.btn{border:0;border-radius:6px;padding:9px 12px;font-weight:700;font-size:10px;cursor:pointer;text-decoration:none;display:inline-flex;justify-content:center;align-items:center;gap:6px;transition:.15s}
.btn:hover{filter:brightness(1.13)}.btn:disabled{opacity:.45;cursor:not-allowed}.primary{background:var(--red);color:white}.secondary{background:#28313d;color:#e5e9ef;border:1px solid #3a4553}.ghost{background:transparent;color:var(--muted);border:1px solid var(--line)}.danger{color:#ff8790;background:#321a20;border:1px solid #67303a}.tiny{padding:6px 8px;font-size:9px}
.tabs{display:flex;gap:5px;border-bottom:1px solid var(--line);margin:0 0 13px;padding-bottom:9px}.tab{background:transparent;border:0;color:var(--muted);padding:7px 10px;font-size:10px;font-weight:700;cursor:pointer;border-radius:5px}.tab.active{background:#342027;color:#ffb5bd}
.embed-card{background:#131820;border:1px solid #2c3541;border-radius:8px;padding:14px;margin:10px 0}
.embed-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}.embed-head strong{font:600 11px 'Space Grotesk'}
.color-row{display:flex;gap:8px;align-items:center}.color-row input[type=color]{width:40px;height:36px;margin-top:6px;padding:2px;background:#0e1218;border:1px solid var(--line);border-radius:5px}.color-row input[type=text]{flex:1}
.fields-head,.buttons-head{display:flex;justify-content:space-between;align-items:center;margin:15px 0 8px;font-size:10px;font-weight:700}
.field-row{display:grid;grid-template-columns:1fr 1.3fr auto auto;gap:8px;align-items:end;background:#0e131a;border:1px solid #29313b;border-radius:6px;padding:8px;margin:7px 0}
.field-row .field-label{margin:0;font-size:9px}.field-row input,.field-row textarea{font-size:10px;padding:7px}.inline-check{display:flex;gap:5px;align-items:center;font-size:9px;color:var(--muted);padding-bottom:10px}
.button-row{display:grid;grid-template-columns:1fr 1.5fr .7fr auto;gap:8px;align-items:end;background:#0e131a;border:1px solid #29313b;border-radius:6px;padding:8px;margin:7px 0}
.button-row .field-label{margin:0;font-size:9px}.button-row input,.button-row select{font-size:10px;padding:7px}
.publish-row{position:sticky;bottom:8px;background:#11161d;border:1px solid var(--line);border-radius:9px;padding:12px 14px;margin-top:18px;display:flex;align-items:center;justify-content:space-between;gap:12px;box-shadow:0 -8px 28px #0005;z-index:3}
.publish-row strong,.publish-row small{display:block}.publish-row strong{font-size:11px}.publish-row small{font-size:9px;color:var(--muted);margin-top:4px}
.status{min-height:18px;font-size:10px;color:var(--muted);margin:8px 0}.status.error{color:#ff7c87}.status.success{color:var(--green)}
.preview-column{position:sticky;top:92px;align-self:start;min-width:0}.discord-window{border:1px solid #303844;border-radius:9px;overflow:hidden;background:#313338;min-height:390px;box-shadow:0 14px 50px #0004}
.channel-head{height:44px;background:#2b2d31;border-bottom:1px solid #202225;display:flex;align-items:center;padding:0 14px;gap:8px}.hash{font-size:22px;color:#92969e}.channel-head strong{font-size:11px}.channel-meta{font-size:8px;color:#858990;margin-left:auto;letter-spacing:.1em}
.message-preview{display:flex;gap:11px;padding:17px 14px}.bot-avatar{width:38px;height:38px;flex:none;border-radius:50%;background:#92202c;display:grid;place-items:center;font:700 11px 'Space Grotesk';overflow:hidden}.bot-avatar img{width:100%;height:100%;object-fit:cover}
.message-body{min-width:0;flex:1}.message-author{font-size:11px;font-weight:600;margin:2px 0 7px}.bot-tag{font-size:8px;background:#5865f2;padding:2px 4px;border-radius:3px;margin-left:4px}.message-author time{font-size:9px;color:#949ba4;font-weight:400;margin-left:6px}
.message-content{font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.45;margin-bottom:8px}
.preview-embed{position:relative;background:#2b2d31;border-left:4px solid #a51e2d;border-radius:4px;padding:11px 13px;margin:8px 0;max-width:540px;overflow:hidden}
.preview-author{display:flex;align-items:center;gap:7px;font-size:10px;font-weight:600;margin-bottom:7px}.preview-author img,.preview-footer img{width:19px;height:19px;border-radius:50%;object-fit:cover}
.preview-title{font-size:13px;color:#00a8fc;font-weight:700;margin:4px 0 6px;overflow-wrap:anywhere}.preview-description{font-size:11px;line-height:1.45;white-space:pre-wrap;overflow-wrap:anywhere;color:#dbdee1}
.preview-thumb{float:right;max-width:82px;max-height:82px;object-fit:cover;border-radius:4px;margin:0 0 8px 11px}.preview-image{display:block;max-width:100%;max-height:260px;object-fit:contain;margin-top:9px;border-radius:4px}
.preview-fields{display:grid;gap:8px 11px;margin-top:9px}.preview-field strong{display:block;font-size:10px;margin-bottom:3px}.preview-field span{font-size:10px;white-space:pre-wrap;overflow-wrap:anywhere}
.preview-footer{display:flex;align-items:center;gap:6px;font-size:9px;color:#b5bac1;margin-top:10px}.preview-buttons{display:flex;flex-wrap:wrap;gap:5px;margin:8px 0}.preview-button{background:#4e5058;color:white;border-radius:4px;padding:7px 11px;font-size:10px;opacity:.95}
.preview-note{font-size:9px;color:var(--muted);line-height:1.5}.hidden{display:none!important}.login-wrap{min-height:calc(100vh - 68px);display:grid;place-items:center;padding:24px}.login-card{width:min(420px,100%);background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:34px;text-align:center}.login-card .brand-mark{margin:0 auto 20px}.login-card h1{font-size:25px;margin-bottom:9px}.muted{color:var(--muted);line-height:1.6;font-size:12px}
.json-panel textarea{font-family:ui-monospace,monospace;font-size:10px;min-height:240px}.hint{font-size:9px;color:var(--muted);line-height:1.5;margin:6px 0}
@media(max-width:1050px){.workspace{grid-template-columns:1fr}.preview-column{position:static;grid-row:1}.preview-column .discord-window{min-height:250px}}
@media(max-width:620px){.workspace{padding:15px 10px}.grid2{grid-template-columns:1fr}.full{grid-column:auto}.field-row{grid-template-columns:1fr 1fr}.button-row{grid-template-columns:1fr 1fr}.publish-row{align-items:flex-start;flex-direction:column}.publish-row .btn{width:100%}.user-label{display:none}.section-heading h1{font-size:20px}}
</style>
</head>
<body>
<header class="topbar"><div class="brand"><span class="brand-mark">IA</span><div><strong>RCPD INTERNAL AFFAIRS</strong><small>MESSAGE DESIGN STUDIO</small></div></div><div class="top-actions"><span id="user-label" class="user-label"></span><button id="logout" class="btn ghost hidden">Log out</button></div></header>
<main id="login-view" class="login-wrap hidden"><section class="login-card"><div class="brand-mark" style="width:54px;height:54px;margin-left:auto;margin-right:auto">IA</div><p class="eyebrow">INTERNAL AFFAIRS • COMMUNICATIONS</p><h1>Message Studio</h1><p class="muted">Build rich Discord messages, preview them live and publish directly to an RCPD channel.</p><a class="btn primary" style="width:100%;margin:12px 0" href="/auth/login">Continue with Discord</a><p class="hint">Restricted to server administrators and configured IA config moderators.</p></section></main>
<main id="app-view" class="hidden">
<div class="toolbar">
<label class="field-label" style="margin:0;min-width:230px">Post to channel<select id="channel-select"><option>Loading channels…</option></select></label>
<button id="new-message" class="btn secondary">＋ New</button><button id="save-draft" class="btn secondary">Save draft</button><button id="load-draft" class="btn secondary">Load draft</button><button id="json-toggle" class="btn secondary">JSON</button>
<span style="margin-left:auto" class="secure-pill">● BOT CONNECTED</span>
</div>
<div class="workspace">
<section class="editor-column">
<div class="section-heading"><div><p class="eyebrow">COMPOSER</p><h1>Build a message</h1></div><span class="live-pill">LIVE PREVIEW</span></div>
<div class="panel">
<div class="panel-head"><strong>MESSAGE</strong><span class="hint">Content and sender appearance</span></div>
<div class="grid2">
<label class="field-label full">Message content <small>Optional · 2,000 characters</small><textarea id="message-content" rows="3" maxlength="2000" placeholder="Write your message…"></textarea></label>
<label class="field-label">Webhook display name <small>Optional</small><input id="sender-name" maxlength="80" placeholder="Default: RCPD bot"></label>
<label class="field-label">Webhook avatar URL <small>Optional · HTTPS</small><input id="sender-avatar" type="url" placeholder="https://…"></label>
</div><p class="hint">A custom name or avatar sends through a temporary channel webhook. The bot needs Manage Webhooks in the selected channel.</p>
</div>
<div class="tabs"><button class="tab active" data-tab="embeds">Embeds</button><button class="tab" data-tab="buttons">Link buttons</button><button class="tab" data-tab="json">JSON</button></div>
<section id="tab-embeds">
<div class="panel-head"><strong>EMBEDS <span id="embed-count" class="hint">1 / 10</span></strong><button id="add-embed" class="btn secondary tiny">＋ Add embed</button></div>
<div id="embed-editors"></div>
</section>
<section id="tab-buttons" class="hidden">
<div class="panel"><div class="panel-head"><strong>LINK BUTTONS</strong><button id="add-button" class="btn secondary tiny">＋ Add button</button></div><p class="hint">Up to 25 link buttons in 5 rows. These open a URL; interactive role/action buttons are not enabled in this builder.</p><div id="button-editors"></div></div>
</section>
<section id="tab-json" class="hidden">
<div class="panel json-panel"><div class="panel-head"><strong>MESSAGE JSON</strong><div><button id="export-json" class="btn secondary tiny">Refresh JSON</button><button id="import-json" class="btn primary tiny">Apply JSON</button></div></div><textarea id="json-editor" spellcheck="false"></textarea><p class="hint">Import/export the editable message payload. Channel selection and sender settings remain controlled by the controls above.</p></div>
</section>
<div class="publish-row"><div><strong id="target-label">Select a destination</strong><small>Only channels where you and the bot can post are listed</small></div><button id="publish" class="btn primary">Publish message ↗</button></div>
<p id="status" class="status" role="status"></p>
</section>
<aside class="preview-column"><div class="preview-head"><div><p class="eyebrow">DISCORD RENDERING</p><h2>Live message preview</h2></div><span class="live-pill">LIVE</span></div>
<div class="discord-window"><div class="channel-head"><span class="hash">#</span><strong id="preview-channel">select-channel</strong><span class="channel-meta">RCPD SERVER</span></div>
<div class="message-preview"><div class="bot-avatar" id="preview-avatar">IA</div><div class="message-body"><div class="message-author"><span id="preview-name">RCPD Internal Affairs</span><span class="bot-tag">BOT</span><time>Today</time></div><div id="preview-content" class="message-content"></div><div id="preview-embeds"></div><div id="preview-buttons" class="preview-buttons"></div></div></div></div>
<p class="preview-note">Discord's final rendering can differ slightly by client. Link buttons are supported; interactive buttons, select menus and Components V2 are not part of this release.</p>
</aside>
</div>
</main>
<template id="embed-template"><article class="embed-card">
<div class="embed-head"><strong>Embed <span class="embed-number"></span></strong><button class="remove-embed btn danger tiny" type="button">Remove</button></div>
<div class="grid2">
<label class="field-label">Title<input data-key="title" maxlength="256" placeholder="Title"></label>
<label class="field-label">Title URL<input data-key="url" type="url" placeholder="https://…"></label>
<label class="field-label full">Description<textarea data-key="description" rows="4" maxlength="4096" placeholder="Embed description (Markdown supported)…"></textarea></label>
<label class="field-label">Accent color<div class="color-row"><input data-key="color" type="color" value="#a51e2d"><input data-key="colorText" type="text" value="#a51e2d" maxlength="7"></div></label>
<label class="field-label">Timestamp<input data-key="timestamp" type="datetime-local"></label>
<label class="field-label">Author name<input data-key="author.name" maxlength="256" placeholder="Author"></label>
<label class="field-label">Author URL<input data-key="author.url" type="url" placeholder="https://…"></label>
<label class="field-label">Author icon URL<input data-key="author.icon_url" type="url" placeholder="https://…"></label>
<label class="field-label">Thumbnail URL<input data-key="thumbnail.url" type="url" placeholder="https://…"></label>
<label class="field-label">Image URL<input data-key="image.url" type="url" placeholder="https://…"></label>
<label class="field-label">Footer text<input data-key="footer.text" maxlength="2048" placeholder="Footer text"></label>
<label class="field-label">Footer icon URL<input data-key="footer.icon_url" type="url" placeholder="https://…"></label>
</div>
<div class="fields-head"><span>FIELDS <span class="field-count">0 / 25</span></span><button class="add-field btn secondary tiny" type="button">＋ Add field</button></div><div class="fields-list"></div>
</article></template>
<template id="field-template"><div class="field-row">
<label class="field-label">Name<input data-field="name" maxlength="256" placeholder="Field name"></label>
<label class="field-label">Value<textarea data-field="value" rows="2" maxlength="1024" placeholder="Field value"></textarea></label>
<label class="inline-check"><input data-field="inline" type="checkbox"> Inline</label>
<button class="remove-field btn danger tiny" type="button">×</button></div></template>
<template id="button-template"><div class="button-row">
<label class="field-label">Label<input data-button="label" maxlength="80" placeholder="Open website"></label>
<label class="field-label">URL<input data-button="url" type="url" placeholder="https://…"></label>
<label class="field-label">Row<select data-button="row"><option value="0">Row 1</option><option value="1">Row 2</option><option value="2">Row 3</option><option value="3">Row 4</option><option value="4">Row 5</option></select></label>
<button class="remove-button btn danger tiny" type="button">×</button></div></template>
<script>
const $=(s,r=document)=>r.querySelector(s), $$=(s,r=document)=>[...r.querySelectorAll(s)];
const state={content:'',embeds:[],buttons:[],sender_name:'',sender_avatar:''};
const blankEmbed=()=>({title:'',url:'',description:'',color:0xa51e2d,author:{name:'',url:'',icon_url:''},thumbnail:{url:''},image:{url:''},footer:{text:'',icon_url:''},fields:[],timestamp:''});
const validUrl=v=>{if(!v)return '';try{const u=new URL(v);return ['http:','https:'].includes(u.protocol)?u.href:''}catch{return ''}};
const hex=n=>'#'+Number(n||0).toString(16).padStart(6,'0').slice(-6);
const status=(m,k='')=>{const e=$('#status');e.textContent=m;e.className='status '+k};
const node=(t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!==undefined)e.textContent=txt;return e};
function safeImg(url,cls){const u=validUrl(url);if(!u)return null;const i=node('img',cls);i.src=u;i.alt='';i.onerror=()=>i.remove();return i}
function setPath(obj,path,value){const p=path.split('.');let t=obj;for(const k of p.slice(0,-1))t=t[k]??(t[k]={});t[p.at(-1)]=value}
function getPath(obj,path){return path.split('.').reduce((o,k)=>o?.[k],obj)??''}
function renderEditors(){
 const root=$('#embed-editors');root.replaceChildren();
 state.embeds.forEach((data,index)=>{
  const card=$('#embed-template').content.firstElementChild.cloneNode(true);$('.embed-number',card).textContent=index+1;
  const paths=['title','url','description','author.name','author.url','author.icon_url','thumbnail.url','image.url','footer.text','footer.icon_url'];
  for(const p of paths){const el=$(`[data-key="${p}"]`,card);el.value=getPath(data,p);el.addEventListener('input',()=>{setPath(data,p,el.value);renderPreview()})}
  const ts=$('[data-key="timestamp"]',card);ts.value=data.timestamp?new Date(data.timestamp).toISOString().slice(0,16):'';
  ts.addEventListener('input',()=>{data.timestamp=ts.value?new Date(ts.value).toISOString():'';renderPreview()});
  const color=$('[data-key="color"]',card),hexbox=$('[data-key="colorText"]',card);color.value=hex(data.color);hexbox.value=hex(data.color);
  color.addEventListener('input',()=>{data.color=parseInt(color.value.slice(1),16);hexbox.value=color.value;renderPreview()});
  hexbox.addEventListener('change',()=>{if(/^#[0-9a-f]{6}$/i.test(hexbox.value)){data.color=parseInt(hexbox.value.slice(1),16);color.value=hexbox.value;renderPreview()}else hexbox.value=hex(data.color)});
  $('.remove-embed',card).addEventListener('click',()=>{if(state.embeds.length<=1){status('Keep at least one embed, or clear its fields.','error');return}state.embeds.splice(index,1);renderEditors();renderPreview()});
  const list=$('.fields-list',card);data.fields.forEach(f=>addField(list,data,f));
  $('.add-field',card).addEventListener('click',()=>{if(data.fields.length>=25)return;const f={name:'',value:'',inline:false};data.fields.push(f);addField(list,data,f);updateFieldCount(card,data);renderPreview()});
  updateFieldCount(card,data);root.append(card);
 });
 $('#embed-count').textContent=`${state.embeds.length} / 10`;$('#add-embed').disabled=state.embeds.length>=10;
}
function addField(list,embed,field){
 const row=$('#field-template').content.firstElementChild.cloneNode(true);
 $('[data-field="name"]',row).value=field.name||'';$('[data-field="value"]',row).value=field.value||'';$('[data-field="inline"]',row).checked=!!field.inline;
 $$('[data-field]',row).forEach(el=>el.addEventListener('input',()=>{field[el.dataset.field]=el.type==='checkbox'?el.checked:el.value;renderPreview()}));
 $('.remove-field',row).addEventListener('click',()=>{const i=embed.fields.indexOf(field);if(i>=0)embed.fields.splice(i,1);renderEditors();renderPreview()});list.append(row);
}
function updateFieldCount(card,data){$('.field-count',card).textContent=`${data.fields.length} / 25`;$('.add-field',card).disabled=data.fields.length>=25}
function renderButtonEditors(){
 const root=$('#button-editors');root.replaceChildren();
 state.buttons.forEach((b,i)=>{const row=$('#button-template').content.firstElementChild.cloneNode(true);
 $$('[data-button]',row).forEach(el=>{el.value=b[el.dataset.button]??0;el.addEventListener('input',()=>{b[el.dataset.button]=el.dataset.button==='row'?Number(el.value):el.value;renderPreview()})});
 $('.remove-button',row).addEventListener('click',()=>{state.buttons.splice(i,1);renderButtonEditors();renderPreview()});root.append(row)});
 $('#add-button').disabled=state.buttons.length>=25;
}
function renderPreview(){
 $('#preview-content').textContent=state.content;
 $('#preview-name').textContent=state.sender_name||'RCPD Internal Affairs';
 const avatar=$('#preview-avatar');avatar.replaceChildren();
 const img=safeImg(state.sender_avatar,'');if(img)avatar.append(img);else avatar.textContent='IA';
 $('#preview-embeds').replaceChildren();
 state.embeds.forEach(e=>{
  const card=node('div','preview-embed');card.style.borderLeftColor=hex(e.color);
  if(e.author?.name){const a=node('div','preview-author');const im=safeImg(e.author.icon_url,'');if(im)a.append(im);const name=node('span','',e.author.name);a.append(name);card.append(a)}
  const thumb=safeImg(e.thumbnail?.url,'preview-thumb');if(thumb)card.append(thumb);
  if(e.title){const title=node('div','preview-title',e.title);const url=validUrl(e.url);if(url){const a=node('a','');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.append(title);card.append(a)}else card.append(title)}
  if(e.description)card.append(node('div','preview-description',e.description));
  if(e.fields?.length){const fs=node('div','preview-fields');fs.style.gridTemplateColumns=e.fields.some(f=>f.inline)?'repeat(3,minmax(0,1fr))':'1fr';e.fields.forEach(f=>{if(!f.name&&!f.value)return;const x=node('div','preview-field');x.append(node('strong','',f.name||' '),node('span','',f.value));fs.append(x)});card.append(fs)}
  const im=safeImg(e.image?.url,'preview-image');if(im)card.append(im);
  if(e.footer?.text||e.footer?.icon_url){const f=node('div','preview-footer');const fi=safeImg(e.footer.icon_url,'');if(fi)f.append(fi);f.append(node('span','',e.footer.text||''));if(e.timestamp){const d=new Date(e.timestamp);f.append(node('span','',' · '+d.toLocaleString()))}card.append(f)}
  else if(e.timestamp)card.append(node('div','preview-footer',new Date(e.timestamp).toLocaleString()));
  $('#preview-embeds').append(card);
 });
 const buttons=$('#preview-buttons');buttons.replaceChildren();state.buttons.forEach(b=>{if(!b.label||!validUrl(b.url))return;const x=node('span','preview-button',b.label);x.style.order=String(b.row||0);buttons.append(x)});
}
function getPayload(){
 const buttons=state.buttons.map(b=>({...b,row:Number(b.row||0)}));
 const rows=[...new Set(buttons.map(b=>b.row))].sort((a,b)=>a-b).map(row=>({type:1,components:buttons.filter(b=>b.row===row).map(b=>({type:2,style:5,label:b.label,url:b.url}))}));
 return {content:state.content,embeds:state.embeds.map(e=>({...e,color:Number(e.color),timestamp:e.timestamp||undefined,fields:(e.fields||[]).filter(f=>f.name?.trim()&&f.value?.trim())})),components:rows,buttons,sender_name:state.sender_name,sender_avatar:validUrl(state.sender_avatar)||''}
}
function applyPayload(p){
 if(!p||typeof p!=='object')throw new Error('JSON must be an object');
 state.content=String(p.content||'');state.sender_name=String(p.sender_name||'');state.sender_avatar=String(p.sender_avatar||'');
 state.embeds=Array.isArray(p.embeds)&&p.embeds.length?p.embeds.map(e=>({...blankEmbed(),...e,author:{...blankEmbed().author,...(e.author||{})},footer:{...blankEmbed().footer,...(e.footer||{})},thumbnail:{url:e.thumbnail?.url||''},image:{url:e.image?.url||''},fields:Array.isArray(e.fields)?e.fields:[]})):[blankEmbed()];
 if(Array.isArray(p.buttons))state.buttons=p.buttons;
 else if(Array.isArray(p.components))state.buttons=p.components.flatMap((row,rowIndex)=>(row.components||[]).filter(c=>c.type===2&&c.url).map(c=>({label:c.label||'Open link',url:c.url,row:rowIndex})));
 else state.buttons=[];
 $('#message-content').value=state.content;$('#sender-name').value=state.sender_name;$('#sender-avatar').value=state.sender_avatar;renderEditors();renderButtonEditors();renderPreview();$('#json-editor').value=JSON.stringify(getPayload(),null,2);
}
async function api(url,opts={}){const r=await fetch(url,{credentials:'same-origin',...opts});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||d.message||`Request failed (${r.status})`);return d}
async function loadChannels(){
 const data=await api('/api/channels');const sel=$('#channel-select');sel.replaceChildren();
 for(const group of data.groups){const og=document.createElement('optgroup');og.label=group.name;group.channels.forEach(c=>{const o=document.createElement('option');o.value=c.id;o.textContent='# '+c.name;og.append(o)});sel.append(og)}
 if(data.default_channel)sel.value=String(data.default_channel);
 updateTarget();
}
function updateTarget(){const s=$('#channel-select');const opt=s.selectedOptions[0];$('#target-label').textContent=opt?`Destination: ${opt.textContent} · ${opt.parentElement.label}`:'No channel selected';$('#preview-channel').textContent=opt?opt.textContent.replace(/^# /,''):'select-channel'}
function setTab(tab){$$('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));['embeds','buttons','json'].forEach(t=>$('#tab-'+t).classList.toggle('hidden',t!==tab));if(tab==='json')$('#json-editor').value=JSON.stringify(getPayload(),null,2)}
$('#message-content').addEventListener('input',()=>{state.content=$('#message-content').value;renderPreview()});
$('#sender-name').addEventListener('input',()=>{state.sender_name=$('#sender-name').value;renderPreview()});
$('#sender-avatar').addEventListener('input',()=>{state.sender_avatar=$('#sender-avatar').value;renderPreview()});
$('#channel-select').addEventListener('change',updateTarget);
$('#add-embed').addEventListener('click',()=>{if(state.embeds.length<10){state.embeds.push(blankEmbed());renderEditors();renderPreview()}});
$('#add-button').addEventListener('click',()=>{if(state.buttons.length<25){state.buttons.push({label:'',url:'',row:0});renderButtonEditors();renderPreview()}});
$$('.tab').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
$('#json-toggle').addEventListener('click',()=>setTab('json'));
$('#export-json').addEventListener('click',()=>$('#json-editor').value=JSON.stringify(getPayload(),null,2));
$('#import-json').addEventListener('click',()=>{try{applyPayload(JSON.parse($('#json-editor').value));status('JSON applied to the editor.','success')}catch(e){status('Invalid JSON: '+e.message,'error')}});
$('#new-message').addEventListener('click',()=>{if(confirm('Start a new message? Unsaved edits will be replaced.'))applyPayload({content:'',embeds:[blankEmbed()],buttons:[]})});
$('#save-draft').addEventListener('click',()=>{state.content=$('#message-content').value;localStorage.setItem('rcpd-embed-draft',JSON.stringify(getPayload()));status('Draft saved in this browser.','success')});
$('#load-draft').addEventListener('click',()=>{try{const d=JSON.parse(localStorage.getItem('rcpd-embed-draft')||'null');if(!d)throw new Error('No saved draft found in this browser.');applyPayload(d);status('Draft loaded.','success')}catch(e){status(e.message,'error')}});
$('#publish').addEventListener('click',async()=>{
 const b=$('#publish');b.disabled=true;status('Publishing message…');
 try{
  state.content=$('#message-content').value;state.sender_name=$('#sender-name').value;state.sender_avatar=$('#sender-avatar').value;
  const payload=getPayload();payload.channel_id=$('#channel-select').value;
  const result=await api('/api/send',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
  status(`Published in #${result.channel}.`,'success');const a=document.createElement('a');a.href=result.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=' Open message';a.style.color='#69a9ff';$('#status').append(a);
 }catch(e){status(e.message,'error')}finally{b.disabled=false}
});
$('#logout').addEventListener('click',async()=>{await fetch('/auth/logout',{method:'POST'});location.reload()});
async function init(){
 try{
  const me=await api('/api/me');$('#login-view').classList.add('hidden');$('#app-view').classList.remove('hidden');$('#logout').classList.remove('hidden');$('#user-label').textContent=`Signed in as ${me.name}`;
  await loadChannels();
 }catch(e){$('#login-view').classList.remove('hidden');$('#app-view').classList.add('hidden')}
 applyPayload({content:'',embeds:[blankEmbed()],buttons:[]});
}
init();
</script>
</body></html>"""


class EmbedDashboard:
    def __init__(self, bot: discord.Client):
        self.bot = bot
        self.client_id = os.getenv("DISCORD_CLIENT_ID", "").strip()
        self.client_secret = os.getenv("DISCORD_CLIENT_SECRET", "").strip()
        self.base_url = os.getenv("WEB_BASE_URL", "").strip().rstrip("/")
        self.session_secret = os.getenv("WEB_SESSION_SECRET", "").strip()
        # Hosting panels expose a public allocation IP; it is not necessarily
        # assigned inside the container. Bind on all container interfaces.
        self.host = "0.0.0.0"
        self.port = int(os.getenv("WEB_PORT", os.getenv("PORT", "8080")))
        self.guild_id = int(os.getenv("GUILD_ID", "0") or 0)
        self.states: dict[str, float] = {}
        self.http: aiohttp.ClientSession | None = None
        self.runner: web.AppRunner | None = None
        self.webhooks: dict[int, discord.Webhook] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.client_id and self.client_secret and self.base_url and self.session_secret)

    @property
    def redirect_uri(self) -> str:
        return f"{self.base_url}/auth/callback"

    def _sign(self, payload: dict[str, Any]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
        sig = hmac.new(self.session_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
        return f"{raw}.{sig}"

    def _unsign(self, value: str) -> dict[str, Any] | None:
        try:
            raw, signature = value.rsplit(".", 1)
            expected = hmac.new(self.session_secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(signature, expected):
                return None
            payload = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
            if int(payload.get("exp", 0)) < int(time.time()):
                return None
            return payload
        except (ValueError, TypeError, json.JSONDecodeError):
            return None

    def _cookie(self, response: web.StreamResponse, user_id: int) -> None:
        response.set_cookie(
            "rcpd_embed_session",
            self._sign({"uid": user_id, "exp": int(time.time()) + 8 * 60 * 60}),
            httponly=True, secure=self.base_url.startswith("https://"),
            samesite="Lax", max_age=8 * 60 * 60, path="/",
        )

    def _get_guild(self) -> discord.Guild | None:
        guild = self.bot.get_guild(self.guild_id) if self.guild_id else None
        if guild is None:
            try:
                from core import load_config
                channel = self.bot.get_channel(int(load_config().get("release_channel_id") or 0))
                if isinstance(channel, discord.abc.GuildChannel):
                    guild = channel.guild
            except Exception:
                log.exception("Could not resolve configured RCPD guild")
        return guild

    async def _member(self, request: web.Request) -> tuple[discord.Member, discord.Guild] | None:
        session = self._unsign(request.cookies.get("rcpd_embed_session", ""))
        if not session:
            return None
        guild = self._get_guild()
        if guild is None:
            return None
        try:
            member = guild.get_member(int(session["uid"])) or await guild.fetch_member(int(session["uid"]))
        except (discord.NotFound, discord.Forbidden, discord.HTTPException, ValueError, KeyError):
            return None
        from core import load_config
        config = load_config()
        roles = {int(x) for x in config.get("config_admin_role_ids", [])}
        if not member.guild_permissions.administrator and not any(r.id in roles for r in member.roles):
            return None
        return member, guild

    @web.middleware
    async def auth_middleware(self, request: web.Request, handler):
        if request.path in {"/", "/auth/login", "/auth/callback", "/health"}:
            return await handler(request)
        result = await self._member(request)
        if result is None:
            if request.path.startswith("/api/"):
                raise web.HTTPUnauthorized(text="Your session expired or you do not have permission.")
            raise web.HTTPFound("/")
        request["member"], request["guild"] = result
        return await handler(request)

    async def start(self) -> None:
        if not self.enabled:
            log.info("Embed dashboard disabled; configure DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, WEB_BASE_URL and WEB_SESSION_SECRET.")
            return
        self.http = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15))
        app = web.Application(middlewares=[self.auth_middleware], client_max_size=1024 * 1024)
        app.router.add_get("/", self.index)
        app.router.add_get("/health", lambda _: web.json_response({"ok": True}))
        app.router.add_get("/auth/login", self.login)
        app.router.add_get("/auth/callback", self.callback)
        app.router.add_post("/auth/logout", self.logout)
        app.router.add_get("/api/me", self.me)
        app.router.add_get("/api/channels", self.channels)
        app.router.add_post("/api/send", self.send_message)
        self.runner = web.AppRunner(app, access_log=log)
        try:
            await self.runner.setup()
            site = web.TCPSite(self.runner, self.host, self.port)
            await site.start()
        except Exception:
            await self.runner.cleanup()
            self.runner = None
            if self.http:
                await self.http.close()
                self.http = None
            raise
        log.info("RCPD Message Studio listening on %s:%s (public URL: %s)", self.host, self.port, self.base_url)

    async def close(self) -> None:
        if self.runner:
            await self.runner.cleanup()
            self.runner = None
        if self.http:
            await self.http.close()
            self.http = None

    async def index(self, request: web.Request) -> web.Response:
        return web.Response(text=HTML, content_type="text/html")

    async def login(self, request: web.Request) -> web.Response:
        state = base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
        self.states[state] = time.time() + 300
        query = urlencode({
            "client_id": self.client_id, "redirect_uri": self.redirect_uri,
            "response_type": "code", "scope": "identify", "state": state,
        })
        response = web.HTTPFound(f"https://discord.com/oauth2/authorize?{query}")
        response.set_cookie("rcpd_oauth_state", state, httponly=True,
                            secure=self.base_url.startswith("https://"),
                            samesite="Lax", max_age=300, path="/")
        raise response

    async def callback(self, request: web.Request) -> web.Response:
        state = request.query.get("state", "")
        expected = request.cookies.get("rcpd_oauth_state", "")
        expiry = self.states.pop(state, 0)
        if not state or not hmac.compare_digest(state, expected) or expiry < time.time():
            raise web.HTTPBadRequest(text="OAuth state validation failed. Please try logging in again.")
        if request.query.get("error"):
            raise web.HTTPForbidden(text="Discord authorization was cancelled.")
        code = request.query.get("code", "")
        if not self.http:
            raise web.HTTPServiceUnavailable(text="HTTP session is unavailable.")
        async with self.http.post(f"{DISCORD_API}/oauth2/token", data={
            "client_id": self.client_id, "client_secret": self.client_secret,
            "grant_type": "authorization_code", "code": code, "redirect_uri": self.redirect_uri,
        }, headers={"Content-Type": "application/x-www-form-urlencoded"}) as response:
            token_data = await response.json()
            if response.status != 200:
                log.warning("Discord OAuth token exchange failed: %s", response.status)
                raise web.HTTPUnauthorized(text="Discord login failed.")
        async with self.http.get(f"{DISCORD_API}/users/@me", headers={
            "Authorization": f"Bearer {token_data['access_token']}"
        }) as response:
            user = await response.json()
            if response.status != 200:
                raise web.HTTPUnauthorized(text="Could not verify your Discord account.")
        guild = self._get_guild()
        if guild is None:
            raise web.HTTPServiceUnavailable(text="The configured RCPD server is not available to the bot.")
        try:
            member = guild.get_member(int(user["id"])) or await guild.fetch_member(int(user["id"]))
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            raise web.HTTPForbidden(text="You must be a member of the RCPD Discord server.")
        from core import load_config
        config = load_config()
        roles = {int(x) for x in config.get("config_admin_role_ids", [])}
        if not member.guild_permissions.administrator and not any(r.id in roles for r in member.roles):
            raise web.HTTPForbidden(text="You are not authorized to use the RCPD Message Studio.")
        result = web.HTTPFound("/")
        self._cookie(result, member.id)
        result.del_cookie("rcpd_oauth_state", path="/")
        return result

    async def logout(self, request: web.Request) -> web.Response:
        response = web.json_response({"ok": True})
        response.del_cookie("rcpd_embed_session", path="/")
        return response

    async def me(self, request: web.Request) -> web.Response:
        member: discord.Member = request["member"]
        return web.json_response({
            "id": str(member.id), "name": member.display_name,
            "avatar": str(member.display_avatar.url),
        })

    async def channels(self, request: web.Request) -> web.Response:
        member: discord.Member = request["member"]
        guild: discord.Guild = request["guild"]
        bot_member = guild.me
        if bot_member is None:
            return web.json_response({"error": "The bot is not available in the RCPD server."}, status=503)
        groups: dict[str, list[dict[str, str]]] = {}
        for channel in guild.text_channels:
            user_perms = channel.permissions_for(member)
            bot_perms = channel.permissions_for(bot_member)
            if not user_perms.view_channel or not user_perms.send_messages:
                continue
            if not bot_perms.view_channel or not bot_perms.send_messages:
                continue
            category = channel.category.name if channel.category else "Other"
            groups.setdefault(category, []).append({"id": str(channel.id), "name": channel.name})
        ordered = [{"name": name, "channels": sorted(items, key=lambda x: x["name"].casefold())}
                   for name, items in sorted(groups.items(), key=lambda x: x[0].casefold())]
        try:
            from core import load_config
            default_channel = int(load_config().get("release_channel_id") or 0)
        except Exception:
            default_channel = 0
        return web.json_response({"groups": ordered, "default_channel": default_channel})

    @staticmethod
    def _valid_url(value: Any, label: str, *, optional: bool = True) -> str | None:
        text = str(value or "").strip()
        if not text and optional:
            return None
        if not re.match(r"^https?://", text, re.IGNORECASE):
            raise ValueError(f"{label} must be a valid HTTP(S) URL.")
        return text

    def _build_embeds(self, data: Any) -> list[discord.Embed]:
        if not isinstance(data, list) or len(data) > 10:
            raise ValueError("A message can contain up to 10 embeds.")
        embeds: list[discord.Embed] = []
        combined = 0
        for index, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                raise ValueError(f"Embed {index} is invalid.")
            title = str(item.get("title") or "")
            description = str(item.get("description") or "")
            if len(title) > 256 or len(description) > 4096:
                raise ValueError(f"Embed {index}: title max 256, description max 4,096 characters.")
            raw_color = item.get("color", 0xA51E2D)
            if isinstance(raw_color, str):
                raw_color = raw_color.strip().removeprefix("#")
                color = int(raw_color, 16)
            else:
                color = int(raw_color)
            if not 0 <= color <= 0xFFFFFF:
                raise ValueError(f"Embed {index}: invalid color.")
            # Ignore a completely untouched editor card instead of sending an empty embed.
            author = item.get("author") or {}
            footer = item.get("footer") or {}
            fields = item.get("fields") or []
            has_content = bool(
                title or description or item.get("url") or author.get("name")
                or footer.get("text") or footer.get("icon_url")
                or (item.get("thumbnail") or {}).get("url")
                or (item.get("image") or {}).get("url") or fields or item.get("timestamp")
            )
            if not has_content:
                continue
            embed = discord.Embed(title=title or None, url=self._valid_url(item.get("url"), "Embed URL"),
                                  description=description or None, color=discord.Color(color))
            if author.get("name"):
                if len(str(author["name"])) > 256:
                    raise ValueError(f"Embed {index}: author name max 256 characters.")
                embed.set_author(name=str(author["name"]),
                                 url=self._valid_url(author.get("url"), "Author URL"),
                                 icon_url=self._valid_url(author.get("icon_url"), "Author icon URL"))
            if footer.get("text") or footer.get("icon_url"):
                if len(str(footer.get("text") or "")) > 2048:
                    raise ValueError(f"Embed {index}: footer max 2,048 characters.")
                embed.set_footer(text=str(footer.get("text") or "") or None,
                                 icon_url=self._valid_url(footer.get("icon_url"), "Footer icon URL"))
            thumb = (item.get("thumbnail") or {}).get("url")
            image = (item.get("image") or {}).get("url")
            if thumb:
                embed.set_thumbnail(url=self._valid_url(thumb, "Thumbnail URL", optional=False))
            if image:
                embed.set_image(url=self._valid_url(image, "Image URL", optional=False))
            if not isinstance(fields, list) or len(fields) > 25:
                raise ValueError(f"Embed {index}: maximum 25 fields.")
            for field in fields:
                if not isinstance(field, dict):
                    raise ValueError(f"Embed {index}: invalid field.")
                name, value = str(field.get("name") or ""), str(field.get("value") or "")
                if not name.strip() or not value.strip():
                    raise ValueError(f"Embed {index}: each field needs a name and a value.")
                if len(name) > 256 or len(value) > 1024:
                    raise ValueError(f"Embed {index}: field names max 256 and values max 1,024 characters.")
                embed.add_field(name=name, value=value, inline=bool(field.get("inline", False)))
            timestamp = item.get("timestamp")
            if timestamp:
                try:
                    parsed = datetime.fromisoformat(str(timestamp).replace("Z", "+00:00"))
                    embed.timestamp = parsed
                except ValueError:
                    raise ValueError(f"Embed {index}: timestamp must be ISO 8601.")
            if len(embed) > 6000:
                raise ValueError(f"Embed {index} exceeds Discord's 6,000-character embed limit.")
            combined += len(embed)
            embeds.append(embed)
        if combined > 6000:
            raise ValueError("Combined text across all embeds must not exceed 6,000 characters.")
        return embeds

    def _build_view(self, data: Any) -> discord.ui.View | None:
        if data is None:
            return None
        if not isinstance(data, list) or len(data) > 25:
            raise ValueError("A message can have up to 25 link buttons.")
        if not data:
            return None
        view = discord.ui.View(timeout=None)
        row_counts: dict[int, int] = {}
        for button in data:
            if not isinstance(button, dict):
                raise ValueError("Invalid button definition.")
            label = str(button.get("label") or "").strip()
            url = self._valid_url(button.get("url"), "Button URL", optional=False)
            row = int(button.get("row", 0))
            if not label or len(label) > 80:
                raise ValueError("Every link button needs a label of 1–80 characters.")
            if not 0 <= row <= 4:
                raise ValueError("Button row must be between 1 and 5.")
            row_counts[row] = row_counts.get(row, 0) + 1
            if row_counts[row] > 5:
                raise ValueError("Each button row can contain at most 5 buttons.")
            view.add_item(discord.ui.Button(label=label, url=url, row=row))
        return view

    async def send_message(self, request: web.Request) -> web.Response:
        member: discord.Member = request["member"]
        guild: discord.Guild = request["guild"]
        try:
            payload = await request.json()
            if not isinstance(payload, dict):
                raise ValueError("Message payload must be a JSON object.")
            content = str(payload.get("content") or "")
            if len(content) > 2000:
                raise ValueError("Message content must be 2,000 characters or fewer.")
            channel_id = int(payload.get("channel_id") or 0)
            channel = guild.get_channel(channel_id)
            if not isinstance(channel, discord.TextChannel):
                raise ValueError("Choose a valid text channel in the RCPD server.")
            user_perms = channel.permissions_for(member)
            bot_member = guild.me
            bot_perms = channel.permissions_for(bot_member) if bot_member else None
            if not user_perms.view_channel or not user_perms.send_messages:
                raise ValueError("You do not have permission to post in that channel.")
            if not bot_perms or not bot_perms.view_channel or not bot_perms.send_messages:
                raise ValueError("The bot cannot post in that channel.")
            embeds = self._build_embeds(payload.get("embeds", []))
            view = self._build_view(payload.get("buttons", []))
            if not content.strip() and not embeds and view is None:
                raise ValueError("Add message content, an embed, or a link button.")
            sender_name = str(payload.get("sender_name") or "").strip()
            sender_avatar = self._valid_url(payload.get("sender_avatar"), "Webhook avatar URL")
            if len(sender_name) > 80:
                raise ValueError("Webhook display name must be 80 characters or fewer.")
            if sender_name or sender_avatar:
                if not bot_perms.manage_webhooks:
                    raise ValueError("The bot needs Manage Webhooks in this channel to use a custom sender name/avatar.")
                webhook = await channel.create_webhook(name="RCPD IA Message Studio",
                                                       reason=f"Message Studio send by {member} ({member.id})")
                try:
                    message = await webhook.send(
                        content=content or None, embeds=embeds, view=view, wait=True,
                        username=sender_name or (self.bot.user.name if self.bot.user else "RCPD"),
                        avatar_url=sender_avatar,
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                finally:
                    try:
                        await webhook.delete(reason="Temporary Message Studio webhook cleanup")
                    except discord.HTTPException:
                        log.warning("Could not delete temporary Message Studio webhook in channel %s", channel.id)
            else:
                message = await channel.send(
                    content=content or None, embeds=embeds, view=view,
                    allowed_mentions=discord.AllowedMentions.none(),
                )
        except (ValueError, TypeError, KeyError, json.JSONDecodeError, discord.HTTPException) as exc:
            log.exception("Message Studio send failed")
            return web.json_response({"error": str(exc)}, status=400 if isinstance(exc, (ValueError, TypeError, KeyError, json.JSONDecodeError)) else 502)
        log.info("Message Studio: user %s published message %s in channel %s", member.id, message.id, channel.id)
        return web.json_response({"ok": True, "message_id": str(message.id), "channel": channel.name,
                                  "url": message.jump_url})


async def start_embed_dashboard(bot: discord.Client) -> EmbedDashboard:
    dashboard = EmbedDashboard(bot)
    await dashboard.start()
    return dashboard
