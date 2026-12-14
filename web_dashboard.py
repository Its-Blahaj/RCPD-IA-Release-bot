"""Self-contained OAuth-protected RCPD IA message/embed builder.

The dashboard deliberately keeps its HTML/CSS/JS in this file so panel deployments
cannot accidentally omit a separate web/ asset directory.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import zipfile
import json
import logging
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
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
.preview-note{font-size:9px;color:var(--muted);line-height:1.5}.preview-markdown code{background:#1e1f22;padding:1px 4px;border-radius:3px;font-family:ui-monospace,monospace}.preview-markdown pre{background:#1e1f22;padding:8px;border-radius:5px;white-space:pre-wrap}.preview-markdown blockquote{border-left:3px solid #4e5058;margin:4px 0;padding-left:9px;color:#c7c9cc}.preview-markdown a{color:#00a8fc;text-decoration:underline}.preview-v2{background:#232428;border:1px solid #42454c;border-radius:8px;padding:12px;margin-top:8px}.v2-container{border:1px solid #4c5058;border-left:4px solid #a51e2d;border-radius:7px;padding:10px;margin:7px 0}.v2-separator{border:0;border-top:1px solid #4c5058;margin:10px 0}.v2-button{display:inline-block;background:#4e5058;color:#fff;padding:7px 10px;border-radius:5px;margin:4px 4px 0 0;font-size:10px}.v2-select{background:#383a40;border:1px solid #555861;color:#ddd;padding:8px;border-radius:5px;margin-top:7px;font-size:10px}.hidden{display:none!important}.login-wrap{min-height:calc(100vh - 68px);display:grid;place-items:center;padding:24px}.login-card{width:min(420px,100%);background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:34px;text-align:center}.login-card .brand-mark{margin:0 auto 20px}.login-card h1{font-size:25px;margin-bottom:9px}.muted{color:var(--muted);line-height:1.6;font-size:12px}
.json-panel textarea{font-family:ui-monospace,monospace;font-size:10px;min-height:240px}.hint{font-size:9px;color:var(--muted);line-height:1.5;margin:6px 0}
@media(max-width:1050px){.workspace{grid-template-columns:1fr}.preview-column{position:static;grid-row:1}.preview-column .discord-window{min-height:250px}}
@media(max-width:620px){.workspace{padding:15px 10px}.grid2{grid-template-columns:1fr}.full{grid-column:auto}.field-row{grid-template-columns:1fr 1fr}.button-row{grid-template-columns:1fr 1fr}.publish-row{align-items:flex-start;flex-direction:column}.publish-row .btn{width:100%}.user-label{display:none}.section-heading h1{font-size:20px}}
</style>
</head>
<body>
<header class="topbar"><div class="brand"><span class="brand-mark">IA</span><div><strong>RCPD INTERNAL AFFAIRS</strong><small>MESSAGE DESIGN STUDIO</small></div></div><div class="top-actions"><a class="btn secondary" href="/admin">Control Center</a><span id="user-label" class="user-label"></span><button id="logout" class="btn ghost hidden">Log out</button></div></header>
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
<div class="tabs"><button class="tab active" data-tab="embeds">Embeds</button><button class="tab" data-tab="buttons">Link buttons</button><button class="tab" data-tab="components">Components V2</button><button class="tab" data-tab="json">JSON</button></div>
<section id="tab-embeds">
<div class="panel-head"><strong>EMBEDS <span id="embed-count" class="hint">1 / 10</span></strong><button id="add-embed" class="btn secondary tiny">＋ Add embed</button></div>
<div id="embed-editors"></div>
</section>
<section id="tab-buttons" class="hidden">
<div class="panel"><div class="panel-head"><strong>LINK BUTTONS</strong><button id="add-button" class="btn secondary tiny">＋ Add button</button></div><p class="hint">Up to 25 link buttons in 5 rows. These open a URL; interactive role/action buttons are not enabled in this builder.</p><div id="button-editors"></div></div>
</section>
<section id="tab-components" class="hidden">
<div class="panel"><div class="panel-head"><strong>COMPONENTS V2 BUILDER</strong><span class="hint">Discord LayoutView · up to 40 components</span></div>
<p class="hint">Add layout/content elements and interactive components. Components V2 messages cannot contain traditional message content or embeds; add Text Display components instead. Interactive controls send the configured reply ephemerally.</p>
<div class="toolbar"><button class="btn secondary tiny" data-v2-add="text">＋ Text display</button><button class="btn secondary tiny" data-v2-add="container">＋ Container</button><button class="btn secondary tiny" data-v2-add="separator">＋ Separator</button><button class="btn secondary tiny" data-v2-add="section">＋ Section</button><button class="btn secondary tiny" data-v2-add="media_gallery">＋ Media gallery</button><button class="btn secondary tiny" data-v2-add="action_row">＋ Action row</button><button class="btn secondary tiny" data-v2-add="button">＋ Button</button><button class="btn secondary tiny" data-v2-add="string_select">＋ Dropdown</button><button class="btn secondary tiny" data-v2-add="user_select">＋ User select</button><button class="btn secondary tiny" data-v2-add="role_select">＋ Role select</button><button class="btn secondary tiny" data-v2-add="channel_select">＋ Channel select</button></div>
<div id="v2-editor" style="margin-top:12px"></div><div class="panel-head" style="margin-top:14px"><strong>COMPONENT TREE JSON</strong><button id="v2-format" class="btn secondary tiny">Format JSON</button></div><textarea id="v2-json" spellcheck="false" style="min-height:180px;font-family:ui-monospace,monospace;font-size:10px"></textarea>
</div></section>
<section id="tab-json" class="hidden">
<div class="panel json-panel"><div class="panel-head"><strong>MESSAGE JSON</strong><div><button id="export-json" class="btn secondary tiny">Refresh JSON</button><button id="import-json" class="btn primary tiny">Apply JSON</button></div></div><textarea id="json-editor" spellcheck="false"></textarea><p class="hint">Import/export the editable message payload. Channel selection and sender settings remain controlled by the controls above.</p></div>
</section>
<div class="publish-row"><div><strong id="target-label">Select a destination</strong><small>Only channels where you and the bot can post are listed</small></div><button id="publish" class="btn primary">Publish message ↗</button></div>
<p id="status" class="status" role="status"></p>
</section>
<aside class="preview-column"><div class="preview-head"><div><p class="eyebrow">DISCORD RENDERING</p><h2>Live message preview</h2></div><span class="live-pill">LIVE</span></div>
<div class="discord-window"><div class="channel-head"><span class="hash">#</span><strong id="preview-channel">select-channel</strong><span class="channel-meta">RCPD SERVER</span></div>
<div class="message-preview"><div class="bot-avatar" id="preview-avatar">IA</div><div class="message-body"><div class="message-author"><span id="preview-name">RCPD Internal Affairs</span><span class="bot-tag">BOT</span><time>Today</time></div><div id="preview-content" class="message-content"></div><div id="preview-embeds"></div><div id="preview-buttons" class="preview-buttons"></div><div id="preview-v2"></div></div></div></div>
<p class="preview-note">Preview approximates Discord's Markdown and component layout. Discord remains authoritative for final rendering and client-specific spacing.</p>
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
const state={content:'',embeds:[],buttons:[],sender_name:'',sender_avatar:'',v2_components:[]};
const blankEmbed=()=>({title:'',url:'',description:'',color:0xa51e2d,author:{name:'',url:'',icon_url:''},thumbnail:{url:''},image:{url:''},footer:{text:'',icon_url:''},fields:[],timestamp:''});
const validUrl=v=>{if(!v)return '';try{const u=new URL(v);return ['http:','https:'].includes(u.protocol)?u.href:''}catch{return ''}};
const hex=n=>'#'+Number(n||0).toString(16).padStart(6,'0').slice(-6);
const status=(m,k='')=>{const e=$('#status');e.textContent=m;e.className='status '+k};
const node=(t,c,txt)=>{const e=document.createElement(t);if(c)e.className=c;if(txt!==undefined)e.textContent=txt;return e};
function discordMarkdown(src){let x=String(src||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');x=x.replace(/```([\s\S]*?)```/g,(_,v)=>'<pre><code>'+v+'</code></pre>');x=x.replace(/`([^`]+)`/g,'<code>$1</code>');x=x.replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>').replace(/__(.+?)__/g,'<u>$1</u>').replace(/~~(.+?)~~/g,'<s>$1</s>').replace(/\*(.+?)\*/g,'<em>$1</em>').replace(/\[(.+?)\]\((https?:\/\/[^\s)]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');x=x.split('\n').map(line=>line.startsWith('&gt; ')?'<blockquote>'+line.slice(5)+'</blockquote>':line.startsWith('- ')?'• '+line.slice(2):line).join('<br>');return x}
function v2Default(type){const base={type};if(type==='text')base.content='**Text Display**\nWrite Markdown here.';if(type==='container'){base.accent_color='#a51e2d';base.children=[{type:'text',content:'**Container content**'}]}if(type==='separator')base.visible=true;if(type==='section'){base.content='Section text';base.thumbnail='https://cdn.discordapp.com/embed/avatars/0.png'}if(type==='media_gallery')base.items=['https://placehold.co/800x450/png'];if(type==='action_row')base.items=[{type:'button',label:'Click me',reply:'Button clicked.'}];if(type==='button'){base.label='Click me';base.style='primary';base.reply='Button clicked.'}if(type==='string_select'){base.placeholder='Choose an option';base.options=[{label:'Option 1',value:'option_1'},{label:'Option 2',value:'option_2'}];base.reply='Selection received.'}if(['user_select','role_select','channel_select','mentionable_select'].includes(type)){base.placeholder='Select '+type.replace('_select','');base.reply='Selection received.'}return base}
function renderV2Editor(){const root=$('#v2-editor');root.replaceChildren();state.v2_components.forEach((c,i)=>{const box=node('div','embed-card');const head=node('div','embed-head');head.append(node('strong','',`${i+1}. ${c.type.replace('_',' ').toUpperCase()}`));const rm=node('button','btn danger tiny','Remove');rm.type='button';rm.onclick=()=>{state.v2_components.splice(i,1);renderV2Editor();renderV2Preview()};head.append(rm);box.append(head);const area=node('textarea');area.value=JSON.stringify(c,null,2);area.style.minHeight='105px';area.style.fontFamily='ui-monospace,monospace';area.oninput=()=>{try{const next=JSON.parse(area.value);state.v2_components[i]=next;area.style.borderColor='';syncV2Json();renderV2Preview()}catch{area.style.borderColor='#d33c4d'}};box.append(area);root.append(box)});syncV2Json()}
function syncV2Json(){const el=$('#v2-json');if(el)el.value=JSON.stringify(state.v2_components,null,2)}
function renderV2Preview(){const root=$('#preview-v2');root.replaceChildren();if(!state.v2_components.length)return;const outer=node('div','preview-v2');outer.append(node('div','preview-note','COMPONENTS V2 MESSAGE'));function render(items,parent){items.forEach(c=>{if(c.type==='text') {const t=node('div','preview-markdown');t.innerHTML=discordMarkdown(c.content||'');parent.append(t)}else if(c.type==='separator'){parent.append(node('hr','v2-separator'))}else if(c.type==='container'){const box=node('div','v2-container');box.style.borderLeftColor=c.accent_color||'#a51e2d';render(c.children||[],box);parent.append(box)}else if(c.type==='section'){const box=node('div','v2-container');const t=node('div','preview-markdown');t.innerHTML=discordMarkdown(c.content||'');box.append(t);if(c.thumbnail){const im=safeImg(c.thumbnail,'preview-thumb');if(im)box.append(im)}parent.append(box)}else if(c.type==='media_gallery'){(c.items||[]).forEach(url=>{const im=safeImg(url,'preview-image');if(im)parent.append(im)})}else if(c.type==='action_row'){const row=node('div','preview-buttons');(c.items||[]).forEach(it=>{if(it.type==='button')row.append(node('span','v2-button',it.label||'Button'));else row.append(node('div','v2-select',it.placeholder||'Select…'))});parent.append(row)}else if(c.type==='button'){parent.append(node('span','v2-button',c.label||'Button'))}else if(c.type.endsWith('_select')){parent.append(node('div','v2-select',c.placeholder||'Select…'))}})}render(state.v2_components,outer);root.append(outer)}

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
 const v2Mode=state.v2_components.length>0;$('#preview-content').classList.toggle('hidden',v2Mode);$('#preview-embeds').classList.toggle('hidden',v2Mode);$('#preview-buttons').classList.toggle('hidden',v2Mode);$('#preview-content').innerHTML=discordMarkdown(state.content);$('#preview-content').classList.add('preview-markdown');
 $('#preview-name').textContent=state.sender_name||'RCPD Internal Affairs';
 const avatar=$('#preview-avatar');avatar.replaceChildren();
 const img=safeImg(state.sender_avatar,'');if(img)avatar.append(img);else avatar.textContent='IA';
 $('#preview-embeds').replaceChildren();
 state.embeds.forEach(e=>{
  const card=node('div','preview-embed');card.style.borderLeftColor=hex(e.color);
  if(e.author?.name){const a=node('div','preview-author');const im=safeImg(e.author.icon_url,'');if(im)a.append(im);const name=node('span','',e.author.name);a.append(name);card.append(a)}
  const thumb=safeImg(e.thumbnail?.url,'preview-thumb');if(thumb)card.append(thumb);
  if(e.title){const title=node('div','preview-title preview-markdown');title.innerHTML=discordMarkdown(e.title);const url=validUrl(e.url);if(url){const a=node('a','');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.append(title);card.append(a)}else card.append(title)}
  if(e.description){const d=node('div','preview-description preview-markdown');d.innerHTML=discordMarkdown(e.description);card.append(d)}
  if(e.fields?.length){const fs=node('div','preview-fields');fs.style.gridTemplateColumns=e.fields.some(f=>f.inline)?'repeat(3,minmax(0,1fr))':'1fr';e.fields.forEach(f=>{if(!f.name&&!f.value)return;const x=node('div','preview-field');const val=node('span','preview-markdown');val.innerHTML=discordMarkdown(f.value||'');x.append(node('strong','',f.name||' '),val);fs.append(x)});card.append(fs)}
  const im=safeImg(e.image?.url,'preview-image');if(im)card.append(im);
  if(e.footer?.text||e.footer?.icon_url){const f=node('div','preview-footer');const fi=safeImg(e.footer.icon_url,'');if(fi)f.append(fi);f.append(node('span','',e.footer.text||''));if(e.timestamp){const d=new Date(e.timestamp);f.append(node('span','',' · '+d.toLocaleString()))}card.append(f)}
  else if(e.timestamp)card.append(node('div','preview-footer',new Date(e.timestamp).toLocaleString()));
  $('#preview-embeds').append(card);
 });renderV2Preview();
 const buttons=$('#preview-buttons');buttons.replaceChildren();state.buttons.forEach(b=>{if(!b.label||!validUrl(b.url))return;const x=node('span','preview-button',b.label);x.style.order=String(b.row||0);buttons.append(x)});
}
function getPayload(){
 const buttons=state.buttons.map(b=>({...b,row:Number(b.row||0)}));
 const rows=[...new Set(buttons.map(b=>b.row))].sort((a,b)=>a-b).map(row=>({type:1,components:buttons.filter(b=>b.row===row).map(b=>({type:2,style:5,label:b.label,url:b.url}))}));
 return {content:state.v2_components.length?'':state.content,embeds:state.v2_components.length?[]:state.embeds.map(e=>({...e,color:Number(e.color),timestamp:e.timestamp||undefined,fields:(e.fields||[]).filter(f=>f.name?.trim()&&f.value?.trim())})),components:state.v2_components.length?[]:rows,buttons:state.v2_components.length?[]:buttons,v2_components:state.v2_components,sender_name:state.v2_components.length?'':state.sender_name,sender_avatar:state.v2_components.length?'':(validUrl(state.sender_avatar)||'')}
}
function applyPayload(p){
 if(!p||typeof p!=='object')throw new Error('JSON must be an object');
 state.content=String(p.content||'');state.sender_name=String(p.sender_name||'');state.sender_avatar=String(p.sender_avatar||'');
 state.embeds=Array.isArray(p.embeds)&&p.embeds.length?p.embeds.map(e=>({...blankEmbed(),...e,author:{...blankEmbed().author,...(e.author||{})},footer:{...blankEmbed().footer,...(e.footer||{})},thumbnail:{url:e.thumbnail?.url||''},image:{url:e.image?.url||''},fields:Array.isArray(e.fields)?e.fields:[]})):[blankEmbed()];
 if(Array.isArray(p.buttons))state.buttons=p.buttons;
 else if(Array.isArray(p.components))state.buttons=p.components.flatMap((row,rowIndex)=>(row.components||[]).filter(c=>c.type===2&&c.url).map(c=>({label:c.label||'Open link',url:c.url,row:rowIndex})));
 else state.buttons=[];state.v2_components=Array.isArray(p.v2_components)?p.v2_components:[];
 $('#message-content').value=state.content;$('#sender-name').value=state.sender_name;$('#sender-avatar').value=state.sender_avatar;renderEditors();renderButtonEditors();renderV2Editor();renderPreview();$('#json-editor').value=JSON.stringify(getPayload(),null,2);
}
async function api(url,opts={}){const r=await fetch(url,{credentials:'same-origin',...opts});const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d.error||d.message||`Request failed (${r.status})`);return d}
async function loadChannels(){
 const data=await api('/api/channels');const sel=$('#channel-select');sel.replaceChildren();
 for(const group of data.groups){const og=document.createElement('optgroup');og.label=group.name;group.channels.forEach(c=>{const o=document.createElement('option');o.value=c.id;o.textContent='# '+c.name;og.append(o)});sel.append(og)}
 if(data.default_channel)sel.value=String(data.default_channel);
 updateTarget();
}
function updateTarget(){const s=$('#channel-select');const opt=s.selectedOptions[0];$('#target-label').textContent=opt?`Destination: ${opt.textContent} · ${opt.parentElement.label}`:'No channel selected';$('#preview-channel').textContent=opt?opt.textContent.replace(/^# /,''):'select-channel'}
function setTab(tab){$$('.tab').forEach(b=>b.classList.toggle('active',b.dataset.tab===tab));['embeds','buttons','components','json'].forEach(t=>$('#tab-'+t).classList.toggle('hidden',t!==tab));if(tab==='json')$('#json-editor').value=JSON.stringify(getPayload(),null,2);if(tab==='components')syncV2Json()}
$('#message-content').addEventListener('input',()=>{state.content=$('#message-content').value;renderPreview()});
$('#sender-name').addEventListener('input',()=>{state.sender_name=$('#sender-name').value;renderPreview()});
$('#sender-avatar').addEventListener('input',()=>{state.sender_avatar=$('#sender-avatar').value;renderPreview()});
$('#channel-select').addEventListener('change',updateTarget);
$('#add-embed').addEventListener('click',()=>{if(state.embeds.length<10){state.embeds.push(blankEmbed());renderEditors();renderPreview()}});
$('#add-button').addEventListener('click',()=>{if(state.buttons.length<25){state.buttons.push({label:'',url:'',row:0});renderButtonEditors();renderPreview()}});
$$('[data-v2-add]').forEach(b=>b.addEventListener('click',()=>{if(state.v2_components.length>=40)return status('Discord allows up to 40 components.','error');state.v2_components.push(v2Default(b.dataset.v2Add));renderV2Editor();renderV2Preview()}));
$('#v2-format').addEventListener('click',()=>{try{state.v2_components=JSON.parse($('#v2-json').value);renderV2Editor();renderV2Preview()}catch(e){status('Invalid Components V2 JSON: '+e.message,'error')}});
$('#v2-json').addEventListener('change',()=>{try{state.v2_components=JSON.parse($('#v2-json').value);renderV2Editor();renderV2Preview()}catch(e){status('Invalid Components V2 JSON: '+e.message,'error')}});
$$('.tab').forEach(b=>b.addEventListener('click',()=>setTab(b.dataset.tab)));
$('#json-toggle').addEventListener('click',()=>setTab('json'));
$('#export-json').addEventListener('click',()=>$('#json-editor').value=JSON.stringify(getPayload(),null,2));
$('#import-json').addEventListener('click',()=>{try{applyPayload(JSON.parse($('#json-editor').value));status('JSON applied to the editor.','success')}catch(e){status('Invalid JSON: '+e.message,'error')}});
$('#new-message').addEventListener('click',()=>{if(confirm('Start a new message? Unsaved edits will be replaced.'))applyPayload({content:'',embeds:[blankEmbed()],buttons:[],v2_components:[]})});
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
 applyPayload({content:'',embeds:[blankEmbed()],buttons:[],v2_components:[]});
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
        app.router.add_get("/admin", self.admin_index)
        app.router.add_get("/api/admin/overview", self.admin_overview)
        app.router.add_get("/api/admin/logs", self.admin_logs)
        app.router.add_get("/api/admin/records/{kind}", self.admin_records)
        app.router.add_get("/api/admin/config", self.admin_get_config)
        app.router.add_put("/api/admin/config", self.admin_save_config)
        app.router.add_get("/api/admin/templates", self.admin_get_templates)
        app.router.add_put("/api/admin/templates", self.admin_save_templates)
        app.router.add_get("/api/admin/status", self.admin_get_status)
        app.router.add_put("/api/admin/status", self.admin_save_status)
        app.router.add_post("/api/admin/publish", self.admin_publish)
        app.router.add_get("/api/admin/backup", self.admin_backup)
        app.router.add_get("/api/admin/discord-resources", self.admin_discord_resources)
        app.router.add_get("/api/admin/modules", self.admin_get_modules)
        app.router.add_put("/api/admin/modules", self.admin_save_modules)
        app.router.add_get("/api/admin/ranks", self.admin_get_ranks)
        app.router.add_post("/api/admin/ranks", self.admin_add_rank)
        app.router.add_delete("/api/admin/ranks/{rank_id}", self.admin_delete_rank)
        app.router.add_get("/api/admin/template-versions/{key}", self.admin_template_versions)
        app.router.add_post("/api/admin/template-restore", self.admin_template_restore)
        app.router.add_post("/api/admin/cases", self.admin_case_create)
        app.router.add_put("/api/admin/cases/{case_id}", self.admin_case_update)
        app.router.add_post("/api/admin/cases/{case_id}/notes", self.admin_case_note)
        app.router.add_post("/api/admin/appeals/{appeal_id}/decide", self.admin_appeal_decide)
        app.router.add_post("/api/admin/approvals/{release_id}/decide", self.admin_approval_decide)
        app.router.add_post("/api/admin/release", self.admin_create_release)
        app.router.add_get("/api/admin/cases/{case_id}", self.admin_case_detail)
        app.router.add_get("/api/admin/officer-history", self.admin_officer_history)
        app.router.add_get("/api/admin/officer-profiles", self.admin_officer_profiles)
        app.router.add_get("/api/admin/officer-profile", self.admin_officer_profile_detail)
        app.router.add_get("/api/admin/violation-matrix", self.admin_violation_matrix)
        app.router.add_put("/api/admin/investigators/{user_id}", self.admin_investigator_update)
        app.router.add_post("/api/admin/investigators/sync", self.admin_investigator_sync)
        app.router.add_post("/api/admin/claims", self.admin_create_claim)
        app.router.add_get("/api/admin/stats", self.admin_stats)
        app.router.add_post("/api/admin/reload-config", self.admin_reload_config)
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


    async def admin_index(self, request: web.Request) -> web.Response:
        panel = Path(__file__).with_name("admin_panel.html")
        if not panel.exists():
            raise web.HTTPNotFound(text="Admin panel assets are missing.")
        return web.Response(text=panel.read_text(encoding="utf-8"), content_type="text/html")

    @staticmethod
    def _admin_audit(actor: int, action: str, entity: str, entity_id: str = "", details: dict[str, Any] | None = None) -> None:
        try:
            import core
            with core.db_connect() as conn:
                conn.execute(
                    "INSERT INTO audit_logs(actor_id,action,entity_type,entity_id,details_json,created_at) VALUES(?,?,?,?,?,?)",
                    (str(actor), action, entity, str(entity_id), json.dumps(details or {}, ensure_ascii=False), datetime.now(timezone.utc).isoformat(timespec="seconds"))
                )
        except Exception:
            log.exception("Could not write admin dashboard audit event")

    async def admin_overview(self, request: web.Request) -> web.Response:
        import core
        guild = request["guild"]
        with core.db_connect() as conn:
            metrics = {
                "releases": conn.execute("SELECT COUNT(*) FROM releases").fetchone()[0],
                "published releases": conn.execute("SELECT COUNT(*) FROM releases WHERE status='published'").fetchone()[0],
                "open cases": conn.execute("SELECT COUNT(*) FROM cases WHERE lower(status)='open'").fetchone()[0],
                "pending appeals": conn.execute("SELECT COUNT(*) FROM appeals WHERE lower(status)='pending'").fetchone()[0],
                "investigators": conn.execute("SELECT COUNT(*) FROM investigator_profiles").fetchone()[0],
                "pending approvals": conn.execute("SELECT COUNT(*) FROM approvals WHERE lower(status)='pending'").fetchone()[0],
            }
            recent_rows = conn.execute("SELECT actor_id,action,entity_type,entity_id,created_at FROM audit_logs ORDER BY id DESC LIMIT 8").fetchall()
        recent = [dict(x) for x in recent_rows]
        return web.json_response({"metrics": metrics, "recent": recent,
            "bot_user": str(self.bot.user) if self.bot.user else "Offline",
            "guild_name": guild.name, "member_count": guild.member_count,
            "database": "Connected"})

    async def admin_logs(self, request: web.Request) -> web.Response:
        import core
        with core.db_connect() as conn:
            rows = conn.execute("SELECT actor_id,action,entity_type,entity_id,details_json,created_at FROM audit_logs ORDER BY id DESC LIMIT 250").fetchall()
        items = []
        for r in rows:
            try: details = json.dumps(json.loads(r["details_json"] or "{}"), ensure_ascii=False)
            except Exception: details = str(r["details_json"])
            items.append({"actor_id":r["actor_id"],"action":r["action"],"entity_type":r["entity_type"],"entity_id":r["entity_id"],"details":details[:1200],"created_at":r["created_at"]})
        return web.json_response({"items":items})

    async def admin_records(self, request: web.Request) -> web.Response:
        import core
        kind = request.match_info["kind"]
        queries = {
            "releases": ("SELECT id,officer,template_key,status,requested_by,created_at FROM releases ORDER BY id DESC LIMIT 250", ["id","officer","template_key","status","requested_by","created_at"]),
            "cases": ("SELECT COALESCE(case_code,'#'||id),title,officer,status,COALESCE(assigned_to,''),updated_at FROM cases ORDER BY id DESC LIMIT 250", ["case","title","officer","status","assigned_to","updated_at"]),
            "appeals": ("SELECT id,release_reference,officer,reason,status,submitted_by,updated_at FROM appeals ORDER BY id DESC LIMIT 250", ["id","release","officer","reason","status","submitted_by","updated_at"]),
            "investigators": ("SELECT user_id,joined_ia_at,timezone,special_information,updated_at FROM investigator_profiles ORDER BY updated_at DESC LIMIT 250", ["user_id","joined_ia_at","timezone","special_information","updated_at"]),
        }
        if kind not in queries: raise web.HTTPNotFound(text="Unknown record type.")
        sql, cols = queries[kind]
        with core.db_connect() as conn: rows = conn.execute(sql).fetchall()
        return web.json_response({"items":[[str(row[c] if row[c] is not None else "")[:1200] for c in cols] for row in rows]})

    async def admin_get_config(self, request: web.Request) -> web.Response:
        from core import load_config
        return web.json_response(load_config())

    async def admin_save_config(self, request: web.Request) -> web.Response:
        import core
        member: discord.Member = request["member"]
        try:
            data = await request.json()
            if not isinstance(data, dict): raise ValueError("Configuration must be a JSON object.")
            old = core.load_config()
            # Preserve unknown keys but only accept known, supported settings.
            allowed = {"release_channel_id","approval_channel_id","authorized_role_ids","config_admin_role_ids","approval_role_ids","embed_color","embed_footer","max_release_length","allow_custom_reasons_and_punishments","validate_rank_role","investigator_settings"}
            clean = dict(old)
            for key in allowed:
                if key in data: clean[key] = data[key]
            for key in ("release_channel_id","approval_channel_id"):
                value = clean.get(key, 0)
                if not isinstance(value, int) or value < 0: raise ValueError(f"{key} must be a non-negative numeric ID.")
                if value and not isinstance(request["guild"].get_channel(value), discord.TextChannel): raise ValueError(f"{key} must refer to a text channel in this server.")
            for key in ("authorized_role_ids","config_admin_role_ids","approval_role_ids"):
                if not isinstance(clean.get(key), list) or any(not isinstance(x,int) or x <= 0 for x in clean[key]): raise ValueError(f"{key} must be an array of numeric role IDs.")
                if any(request["guild"].get_role(x) is None for x in clean[key]): raise ValueError(f"{key} contains a role that does not exist in this server.")
            if not isinstance(clean.get("investigator_settings"),dict): raise ValueError("investigator_settings must be an object.")
            for key in ("ia_role_ids","profile_moderator_role_ids"):
                values=clean["investigator_settings"].get(key,[])
                if not isinstance(values,list) or any(not isinstance(x,int) or x<=0 for x in values): raise ValueError(f"{key} must contain numeric role IDs.")
                if any(request["guild"].get_role(x) is None for x in values): raise ValueError(f"{key} contains a role that does not exist in this server.")
            color=str(clean.get("embed_color","#202225"))
            if not re.fullmatch(r"#?[0-9a-fA-F]{6}",color): raise ValueError("Embed color must be a six-digit hex color.")
            clean["embed_color"] = color if color.startswith("#") else "#"+color
            clean["max_release_length"] = max(1,min(6000,int(clean.get("max_release_length",4000))))
            core.save_json("config.json",clean)
            self._admin_audit(member.id,"updated_config","configuration","config.json",{"keys":sorted(k for k in allowed if k in data)})
            return web.json_response({"ok":True})
        except (ValueError,TypeError,KeyError,json.JSONDecodeError) as exc:
            return web.json_response({"error":str(exc)},status=400)

    async def admin_get_templates(self, request: web.Request) -> web.Response:
        from core import load_templates
        return web.json_response(load_templates())

    async def admin_save_templates(self, request: web.Request) -> web.Response:
        import core
        member: discord.Member = request["member"]
        try:
            data=await request.json()
            if not isinstance(data,dict) or not data: raise ValueError("Templates must be a non-empty JSON object.")
            for key,item in data.items():
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",str(key)) or not isinstance(item,dict): raise ValueError("Invalid template key or object.")
                if not isinstance(item.get("embed",{}),dict): raise ValueError(f"Template {key}: embed must be an object.")
            previous = core.load_templates()
            for template_key, template in data.items():
                if previous.get(template_key) != template:
                    core.record_template_version(template_key, template, member.id)
            core.save_json("templates.json",data)
            self._admin_audit(member.id,"updated_templates","templates","templates.json",{"count":len(data)})
            return web.json_response({"ok":True})
        except (ValueError,TypeError,json.JSONDecodeError) as exc:
            return web.json_response({"error":str(exc)},status=400)

    async def admin_get_status(self, request: web.Request) -> web.Response:
        from cogs.status_manager import load_status_settings
        return web.json_response(load_status_settings())

    async def admin_save_status(self, request: web.Request) -> web.Response:
        from cogs.status_manager import load_status_settings, save_status_settings
        member: discord.Member = request["member"]
        try:
            data=await request.json()
            if not isinstance(data,dict): raise ValueError("Status settings must be an object.")
            merged=load_status_settings()
            for key in ("rotation_interval_seconds","statuses","maintenance_mode","maintenance_text"):
                if key in data: merged[key]=data[key]
            interval=int(merged["rotation_interval_seconds"])
            if not 15<=interval<=3600: raise ValueError("Rotation interval must be between 15 and 3600 seconds.")
            if not isinstance(merged["statuses"],list) or len(merged["statuses"])>30: raise ValueError("Statuses must be a list with at most 30 entries.")
            for item in merged["statuses"]:
                if not isinstance(item,dict) or item.get("type","playing") not in {"playing","watching","listening","competing"}: raise ValueError("Invalid status entry.")
                if len(str(item.get("text",""))) > 128: raise ValueError("Activity text may not exceed 128 characters.")
            merged["maintenance_mode"]=bool(merged["maintenance_mode"])
            merged["maintenance_text"]=str(merged["maintenance_text"])[:128]
            save_status_settings(merged)
            self._admin_audit(member.id,"updated_status","status","status.json",{"maintenance_mode":merged["maintenance_mode"]})
            return web.json_response({"ok":True})
        except (ValueError,TypeError,json.JSONDecodeError) as exc:
            return web.json_response({"error":str(exc)},status=400)

    async def admin_publish(self, request: web.Request) -> web.Response:
        member: discord.Member = request["member"]
        try:
            payload=await request.json()
            channel_id=int(payload.get("channel_id") or 0)
            channel=request["guild"].get_channel(channel_id)
            if not isinstance(channel,discord.TextChannel): raise ValueError("Choose a valid text channel.")
            bot_member=request["guild"].me
            up=channel.permissions_for(member); bp=channel.permissions_for(bot_member) if bot_member else None
            if not up.view_channel or not up.send_messages or not bp or not bp.view_channel or not bp.send_messages: raise ValueError("Both you and the bot need View Channel and Send Messages.")
            content=str(payload.get("content") or "")
            if len(content)>2000: raise ValueError("Message content is too long.")
            embeds=self._build_embeds(payload.get("embeds",[]))
            view=self._build_view(payload.get("buttons", []))
            if not content.strip() and not embeds and view is None: raise ValueError("Add content, an embed, or a link button.")
            message=await channel.send(content=content or None,embeds=embeds,view=view,allowed_mentions=discord.AllowedMentions.none())
            self._admin_audit(member.id,"published_embed","message",str(message.id),{"channel_id":str(channel.id)})
            return web.json_response({"ok":True,"url":message.jump_url})
        except (ValueError,TypeError,KeyError,json.JSONDecodeError,discord.HTTPException) as exc:
            return web.json_response({"error":str(exc)},status=400)

    async def admin_discord_resources(self, request: web.Request) -> web.Response:
        guild = request["guild"]
        channels = []
        for channel in guild.text_channels:
            bot_member = guild.me
            if bot_member and not channel.permissions_for(bot_member).view_channel:
                continue
            channels.append({"id": str(channel.id), "name": channel.name,
                "category": channel.category.name if channel.category else "Other",
                "label": f"#{channel.name} · {channel.category.name if channel.category else 'No category'}"})
        roles = [{"id": str(r.id), "name": r.name, "position": r.position, "managed": r.managed}
                 for r in sorted(guild.roles, key=lambda x: x.position, reverse=True) if not r.is_default()]
        members = []
        try:
            from core import load_config
            ia_role_ids = {int(x) for x in load_config().get("investigator_settings", {}).get("ia_role_ids", [])}
        except Exception:
            ia_role_ids = set()
        investigator_members = []
        for m in guild.members:
            item = {"id": str(m.id), "name": m.display_name, "username": str(m),
                    "label": f"{m.display_name} (@{m.name}) · {m.id}"}
            members.append(item)
            if not ia_role_ids or any(role.id in ia_role_ids for role in m.roles):
                investigator_members.append(item)
        return web.json_response({"guild": {"id": str(guild.id), "name": guild.name},
            "channels": channels, "roles": roles, "members": members, "investigator_members": investigator_members})

    async def admin_get_modules(self, request: web.Request) -> web.Response:
        import core
        return web.json_response(core.db_setting("modules", {"cases": True, "appeals": True, "templates": True}))

    async def admin_save_modules(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]
        data = await request.json()
        if not isinstance(data, dict):
            return web.json_response({"error": "Expected a module settings object."}, status=400)
        modules = core.db_setting("modules", {"cases": True, "appeals": True, "templates": True})
        for key in ("cases", "appeals", "templates"):
            if key in data: modules[key] = bool(data[key])
        core.set_db_setting("modules", modules)
        self._admin_audit(member.id, "updated_modules", "modules", "modules", modules)
        return web.json_response(modules)

    async def admin_get_ranks(self, request: web.Request) -> web.Response:
        import core
        with core.db_connect() as conn:
            rows = conn.execute("SELECT id,name,discord_role_id,sort_order,enabled FROM ranks ORDER BY sort_order,name").fetchall()
        items = []
        for row in rows:
            role = request["guild"].get_role(int(row["discord_role_id"])) if row["discord_role_id"] else None
            items.append({"id": row["id"], "name": row["name"], "role_id": row["discord_role_id"],
                "role_name": role.name if role else "Not linked", "sort_order": row["sort_order"], "enabled": bool(row["enabled"])})
        return web.json_response({"items": items})

    async def admin_add_rank(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]
        data = await request.json()
        name = str(data.get("name", "")).strip()[:80]
        role_id = str(data.get("role_id") or "")
        if not name: return web.json_response({"error": "Rank name is required."}, status=400)
        if role_id and (not role_id.isdigit() or not request["guild"].get_role(int(role_id))):
            return web.json_response({"error": "Selected Discord role does not exist."}, status=400)
        try:
            with core.db_connect() as conn:
                conn.execute("INSERT INTO ranks(name,discord_role_id,sort_order,enabled,created_by,created_at) VALUES(?,?,?,?,?,?)",
                    (name, role_id or None, int(data.get("sort_order",100)), 1, str(member.id), datetime.now(timezone.utc).isoformat(timespec="seconds")))
        except Exception as exc:
            return web.json_response({"error": str(exc)}, status=400)
        self._admin_audit(member.id, "rank.created", "rank", name, {"role_id": role_id})
        return web.json_response({"ok": True})

    async def admin_delete_rank(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]
        with core.db_connect() as conn:
            conn.execute("DELETE FROM ranks WHERE id=?", (int(request.match_info["rank_id"]),))
        self._admin_audit(member.id, "rank.deleted", "rank", request.match_info["rank_id"])
        return web.json_response({"ok": True})

    async def admin_template_versions(self, request: web.Request) -> web.Response:
        import core
        key = request.match_info["key"]
        with core.db_connect() as conn:
            rows = conn.execute("SELECT version,name,actor_id,created_at,template_json FROM template_versions WHERE template_key=? ORDER BY version DESC LIMIT 50", (key,)).fetchall()
        return web.json_response({"items": [{"version": r["version"], "name": r["name"], "actor_id": r["actor_id"],
            "created_at": r["created_at"], "template": json.loads(r["template_json"])} for r in rows]})

    async def admin_template_restore(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]
        data = await request.json()
        key, version = str(data.get("key", "")), int(data.get("version", 0))
        with core.db_connect() as conn:
            row = conn.execute("SELECT template_json FROM template_versions WHERE template_key=? AND version=?", (key, version)).fetchone()
        if not row: return web.json_response({"error": "Template version not found."}, status=404)
        templates = core.load_templates(); restored = json.loads(row["template_json"]); templates[key] = restored
        core.record_template_version(key, restored, member.id); core.save_json("templates.json", templates)
        self._admin_audit(member.id, "template.restored", "template", key, {"source_version": version})
        return web.json_response({"ok": True})

    async def admin_case_create(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; data = await request.json()
        if not core.is_module_enabled("cases"): return web.json_response({"error": "Cases module is disabled."}, status=400)
        title, officer = str(data.get("title", "")).strip(), str(data.get("officer", "")).strip()
        if not title or not officer: return web.json_response({"error": "Title and officer are required."}, status=400)
        assigned = str(data.get("assigned_to") or "").strip() or None
        if assigned and (not assigned.isdigit() or request["guild"].get_member(int(assigned)) is None):
            return web.json_response({"error": "Selected investigator is not a valid cached server member."}, status=400)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            cur = conn.execute("INSERT INTO cases(title,officer,description,status,assigned_to,created_by,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (title[:160], officer[:120], str(data.get("description", ""))[:4000], "Open", assigned, str(member.id), now, now))
            case_id = cur.lastrowid; code = f"IA-{datetime.now(timezone.utc).year}-{case_id:04d}"
            conn.execute("UPDATE cases SET case_code=? WHERE id=?", (code, case_id))
        self._admin_audit(member.id, "case.created", "case", code, {"title": title, "officer": officer})
        return web.json_response({"ok": True, "id": case_id, "case_code": code})

    async def admin_case_update(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; data = await request.json(); case_ref = request.match_info["case_id"]
        if not core.is_module_enabled("cases"): return web.json_response({"error": "Cases module is disabled."}, status=400)
        status = str(data.get("status", "Open"))
        allowed = {"Open", "Under Investigation", "Pending Approval", "Closed", "Dismissed", "Reopened"}
        if status not in allowed: return web.json_response({"error": "Invalid case status."}, status=400)
        assigned = str(data.get("assigned_to") or "").strip() or None
        if assigned and not assigned.isdigit(): return web.json_response({"error": "Assigned investigator must be a Discord user ID."}, status=400)
        if assigned and request["guild"].get_member(int(assigned)) is None: return web.json_response({"error": "Selected investigator is not a cached member of this server."}, status=400)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            row = conn.execute("SELECT id,case_code FROM cases WHERE case_code=? OR CAST(id AS TEXT)=?", (case_ref, case_ref)).fetchone()
            if not row: return web.json_response({"error": "Case not found."}, status=404)
            case_id = row["id"]
            conn.execute("UPDATE cases SET status=?,assigned_to=?,updated_at=? WHERE id=?", (status, assigned, now, case_id))
        self._admin_audit(member.id, "case.updated", "case", row["case_code"] or case_id, {"status": status, "assigned_to": assigned})
        return web.json_response({"ok": True})

    async def admin_case_note(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; case_ref = request.match_info["case_id"]; data = await request.json()
        if not core.is_module_enabled("cases"): return web.json_response({"error": "Cases module is disabled."}, status=400)
        note = str(data.get("note", "")).strip()
        if not note: return web.json_response({"error": "Note cannot be empty."}, status=400)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            row = conn.execute("SELECT id,case_code FROM cases WHERE case_code=? OR CAST(id AS TEXT)=?", (case_ref, case_ref)).fetchone()
            if not row: return web.json_response({"error": "Case not found."}, status=404)
            case_id = row["id"]
            conn.execute("INSERT INTO case_notes(case_id,note,actor_id,created_at) VALUES(?,?,?,?)", (case_id, note[:4000], str(member.id), now))
            conn.execute("UPDATE cases SET updated_at=? WHERE id=?", (now, case_id))
        self._admin_audit(member.id, "case.note_added", "case", row["case_code"] or case_id)
        return web.json_response({"ok": True})

    async def admin_appeal_decide(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; appeal_id = int(request.match_info["appeal_id"]); data = await request.json()
        from core import is_module_enabled
        config = __import__("core").load_config(); allowed = {int(x) for x in config.get("approval_role_ids", [])}
        if not member.guild_permissions.administrator and not any(r.id in allowed for r in member.roles):
            return web.json_response({"error": "Only configured IA approvers can decide appeals."}, status=403)
        if not is_module_enabled("appeals"): return web.json_response({"error": "Appeals module is disabled."}, status=400)
        decision = str(data.get("decision", "")); note = str(data.get("note", ""))[:1000]
        if decision not in {"Uphold", "Granted", "Dismissed"}: return web.json_response({"error": "Invalid appeal decision."}, status=400)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            cur = conn.execute("UPDATE appeals SET status=?,reviewer_id=?,decision_note=?,updated_at=? WHERE id=? AND lower(status)='pending'", (decision, str(member.id), note, now, appeal_id))
            if not cur.rowcount: return web.json_response({"error": "Pending appeal not found."}, status=404)
        self._admin_audit(member.id, "appeal.decided", "appeal", appeal_id, {"decision": decision})
        return web.json_response({"ok": True})

    async def admin_approval_decide(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; guild = request["guild"]; release_id = int(request.match_info["release_id"]); data = await request.json()
        decision = str(data.get("decision", "")); note = str(data.get("note", "Approved"))[:1000]
        if decision == "reject" and not note.strip(): return web.json_response({"error": "A rejection reason is required."}, status=400)
        from core import load_config, explicit_user_mention_ids
        config = load_config(); allowed = {int(x) for x in config.get("approval_role_ids", [])}
        if not member.guild_permissions.administrator and not any(r.id in allowed for r in member.roles):
            return web.json_response({"error": "You are not configured as an IA approver."}, status=403)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            row = conn.execute("SELECT * FROM releases WHERE id=?", (release_id,)).fetchone()
            if not row or row["status"] != "pending_approval": return web.json_response({"error": "Release not found or no longer pending."}, status=404)
            if decision == "approve":
                channel = guild.get_channel(int(config.get("release_channel_id") or 0))
                if not isinstance(channel, (discord.TextChannel, discord.Thread)): return web.json_response({"error": "Release channel is not configured."}, status=400)
                payload = json.loads(row["payload_json"] or "{}")
                mentions = explicit_user_mention_ids(str(payload.get("officer", "")))
                try:
                    msg = await channel.send(content=" ".join(f"<@{x}>" for x in mentions) or None,
                        embed=discord.Embed.from_dict(json.loads(row["embed_json"])),
                        allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=x) for x in mentions], roles=False, everyone=False, replied_user=False))
                except discord.HTTPException as exc: return web.json_response({"error": f"Discord publish failed: {exc}"}, status=400)
                conn.execute("UPDATE releases SET status='published',message_id=?,updated_at=? WHERE id=?", (str(msg.id), now, release_id))
                conn.execute("UPDATE approvals SET status='approved',decided_by=?,decision_note=?,decided_at=? WHERE release_id=? AND status='pending'", (str(member.id), note, now, release_id))
                result = {"ok": True, "url": msg.jump_url}
            elif decision == "reject":
                conn.execute("UPDATE releases SET status='rejected',updated_at=? WHERE id=?", (now, release_id))
                conn.execute("UPDATE approvals SET status='rejected',decided_by=?,decision_note=?,decided_at=? WHERE release_id=? AND status='pending'", (str(member.id), note, now, release_id))
                result = {"ok": True}
            else: return web.json_response({"error": "Decision must be approve or reject."}, status=400)
        self._admin_audit(member.id, "approval.decided", "release", release_id, {"decision": decision, "note": note})
        return web.json_response(result)

    async def admin_create_release(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; guild = request["guild"]; data = await request.json()
        config = core.load_config()
        allowed = {int(x) for x in config.get("authorized_role_ids", [])}
        if not member.guild_permissions.administrator and not any(r.id in allowed for r in member.roles):
            return web.json_response({"error": "You are not authorized to create IA releases."}, status=403)
        template_key = str(data.get("template_key", ""))
        values = data.get("values", {})
        if not isinstance(values, dict): return web.json_response({"error": "Release values must be an object."}, status=400)
        values = {str(k): str(v)[:4000] for k, v in values.items()}
        officer_id = str(values.get("officer_id", "")).strip()
        if not officer_id.isdigit():
            return web.json_response({"error": "Select a Discord member for the officer field."}, status=400)
        officer_member = guild.get_member(int(officer_id))
        if officer_member is None:
            try:
                officer_member = await guild.fetch_member(int(officer_id))
            except discord.NotFound:
                return web.json_response({"error": "The selected Discord member is no longer in this server. Refresh the member list and try again."}, status=400)
            except discord.HTTPException as exc:
                return web.json_response({"error": f"Could not verify the selected Discord member: {exc}"}, status=400)
        # Keep a real Discord mention in the template payload. The separate display
        # name is used for the release table and history, while officer_id is retained
        # for auditing and reliable mention delivery on both direct and approved posts.
        values["officer_id"] = str(officer_member.id)
        values["officer_display"] = officer_member.display_name
        values["officer"] = officer_member.mention
        officer_display = officer_member.display_name
        try:
            embed = core.build_release_embed(template_key, values, config)
            if core.approval_required(template_key, values):
                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                with core.db_connect() as conn:
                    cur = conn.execute("INSERT INTO releases(template_key,officer,payload_json,embed_json,status,requested_by,channel_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)",
                        (template_key, officer_display, json.dumps(values, ensure_ascii=False), json.dumps(embed.to_dict(), ensure_ascii=False), "pending_approval", str(member.id), str(config.get("release_channel_id") or ""), now, now))
                    release_id = cur.lastrowid
                    conn.execute("INSERT INTO approvals(release_id,requested_by,created_at) VALUES(?,?,?)", (release_id, str(member.id), now))
                review = guild.get_channel(int(config.get("approval_channel_id") or 0))
                if isinstance(review, (discord.TextChannel, discord.Thread)):
                    try: await review.send(content=f"Release **#{release_id}** requires approval. Requested by <@{member.id}>.", embed=embed, allowed_mentions=discord.AllowedMentions.none())
                    except discord.HTTPException: log.exception("Could not send web-panel approval notification")
                self._admin_audit(member.id, "release.submitted_for_approval", "release", str(release_id), {"template": template_key})
                return web.json_response({"ok": True, "status": "pending_approval", "release_id": release_id})
            channel = guild.get_channel(int(config.get("release_channel_id") or 0))
            if not isinstance(channel, (discord.TextChannel, discord.Thread)):
                return web.json_response({"error": "Release channel is not configured."}, status=400)
            bot_member = guild.me
            if not bot_member or not channel.permissions_for(bot_member).send_messages or not channel.permissions_for(bot_member).embed_links:
                return web.json_response({"error": "The bot needs Send Messages and Embed Links in the release channel."}, status=400)
            mentions = core.explicit_user_mention_ids(values["officer"])
            msg = await channel.send(content=" ".join(f"<@{x}>" for x in mentions) or None, embed=embed,
                allowed_mentions=discord.AllowedMentions(users=[discord.Object(id=x) for x in mentions], roles=False, everyone=False, replied_user=False))
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with core.db_connect() as conn:
                cur = conn.execute("INSERT INTO releases(template_key,officer,payload_json,embed_json,status,requested_by,channel_id,message_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (template_key, officer_display, json.dumps(values, ensure_ascii=False), json.dumps(embed.to_dict(), ensure_ascii=False), "published", str(member.id), str(channel.id), str(msg.id), now, now))
                release_id = cur.lastrowid
            self._admin_audit(member.id, "release.published", "release", str(release_id), {"message_id": str(msg.id), "channel_id": str(channel.id)})
            return web.json_response({"ok": True, "status": "published", "release_id": release_id, "url": msg.jump_url})
        except (ValueError, TypeError, KeyError, discord.HTTPException) as exc:
            return web.json_response({"error": str(exc)}, status=400)

    async def admin_case_detail(self, request: web.Request) -> web.Response:
        import core
        ref = request.match_info["case_id"]
        with core.db_connect() as conn:
            row = conn.execute("SELECT * FROM cases WHERE case_code=? OR CAST(id AS TEXT)=?", (ref, ref)).fetchone()
            if not row: return web.json_response({"error": "Case not found."}, status=404)
            notes = conn.execute("SELECT note,actor_id,created_at FROM case_notes WHERE case_id=? ORDER BY id DESC", (row["id"],)).fetchall()
        return web.json_response({"case": dict(row), "notes": [dict(n) for n in notes]})

    async def admin_officer_history(self, request: web.Request) -> web.Response:
        import core
        officer = str(request.query.get("officer", "")).strip()
        if not officer: return web.json_response({"error": "Provide an officer name or ID."}, status=400)
        with core.db_connect() as conn:
            cases = conn.execute("SELECT case_code,title,status,assigned_to,updated_at FROM cases WHERE lower(officer)=lower(?) OR officer LIKE ? ORDER BY id DESC LIMIT 50", (officer, f"%{officer}%")).fetchall()
            releases = conn.execute("SELECT id,template_key,status,requested_by,created_at FROM releases WHERE lower(officer)=lower(?) OR officer LIKE ? ORDER BY id DESC LIMIT 50", (officer, f"%{officer}%")).fetchall()
            appeals = conn.execute("SELECT id,release_reference,status,submitted_by,updated_at FROM appeals WHERE lower(officer)=lower(?) OR officer LIKE ? ORDER BY id DESC LIMIT 50", (officer, f"%{officer}%")).fetchall()
        return web.json_response({"officer": officer, "cases": [dict(x) for x in cases], "releases": [dict(x) for x in releases], "appeals": [dict(x) for x in appeals]})


    async def admin_officer_profiles(self, request: web.Request) -> web.Response:
        """Return every subject with at least one IA record, not only investigator profiles."""
        import core
        query = str(request.query.get("q", "")).strip()
        pattern = f"%{query}%"
        with core.db_connect() as conn:
            rows = conn.execute(
                """
                WITH all_events AS (
                    SELECT officer, 'release' AS kind, created_at AS occurred_at
                    FROM releases
                    UNION ALL
                    SELECT officer, 'case' AS kind, updated_at AS occurred_at
                    FROM cases
                    UNION ALL
                    SELECT officer, 'appeal' AS kind, updated_at AS occurred_at
                    FROM appeals
                )
                SELECT officer,
                       SUM(CASE WHEN kind='release' THEN 1 ELSE 0 END) AS release_count,
                       SUM(CASE WHEN kind='case' THEN 1 ELSE 0 END) AS case_count,
                       SUM(CASE WHEN kind='appeal' THEN 1 ELSE 0 END) AS appeal_count,
                       MAX(occurred_at) AS last_activity
                FROM all_events
                WHERE (? = '' OR officer LIKE ?)
                GROUP BY officer
                ORDER BY last_activity DESC, officer COLLATE NOCASE
                """,
                (query, pattern),
            ).fetchall()
        items = []
        guild = request["guild"]
        for row in rows:
            item = dict(row)
            match = re.fullmatch(r"<@!?(\d+)>", str(item.get("officer") or ""))
            if match:
                item["user_id"] = match.group(1)
                member = guild.get_member(int(match.group(1)))
                item["display_name"] = member.display_name if member else f"Discord user {match.group(1)}"
            else:
                item["user_id"] = ""
                item["display_name"] = str(item.get("officer") or "Unknown")
            items.append(item)
        return web.json_response({"items": items, "total": len(items)})

    async def admin_officer_profile_detail(self, request: web.Request) -> web.Response:
        """Full disciplinary/case history for one officer identity."""
        import core
        officer = str(request.query.get("officer", "")).strip()
        if not officer:
            return web.json_response({"error": "Select an officer profile."}, status=400)
        with core.db_connect() as conn:
            releases = conn.execute(
                """SELECT r.*, a.status AS approval_status, a.requested_by AS approval_requested_by,
                          a.decided_by AS approval_decided_by, a.decision_note, a.decided_at
                   FROM releases r LEFT JOIN approvals a ON a.release_id=r.id
                   WHERE lower(r.officer)=lower(?) OR r.officer LIKE ?
                   ORDER BY r.id DESC""", (officer, f"%{officer}%")
            ).fetchall()
            cases = conn.execute(
                "SELECT * FROM cases WHERE lower(officer)=lower(?) OR officer LIKE ? ORDER BY id DESC",
                (officer, f"%{officer}%"),
            ).fetchall()
            appeals = conn.execute(
                "SELECT * FROM appeals WHERE lower(officer)=lower(?) OR officer LIKE ? ORDER BY id DESC",
                (officer, f"%{officer}%"),
            ).fetchall()
            case_ids = [row["id"] for row in cases]
            notes_by_case: dict[str, list[dict[str, Any]]] = {}
            if case_ids:
                placeholders = ",".join("?" for _ in case_ids)
                notes = conn.execute(
                    f"SELECT case_id,note,actor_id,created_at FROM case_notes WHERE case_id IN ({placeholders}) ORDER BY id DESC",
                    case_ids,
                ).fetchall()
                for note in notes:
                    notes_by_case.setdefault(str(note["case_id"]), []).append(dict(note))
        release_items = []
        for row in releases:
            item = dict(row)
            for field in ("payload_json", "embed_json"):
                try:
                    item[field.replace("_json", "")] = json.loads(item.get(field) or "{}")
                except (TypeError, json.JSONDecodeError):
                    item[field.replace("_json", "")] = {}
            release_items.append(item)
        case_items = []
        for row in cases:
            item = dict(row)
            item["notes"] = notes_by_case.get(str(item["id"]), [])
            case_items.append(item)
        match = re.fullmatch(r"<@!?(\d+)>", officer)
        subject = {"identity": officer, "user_id": "", "display_name": officer}
        if match:
            subject["user_id"] = match.group(1)
            member = request["guild"].get_member(int(match.group(1)))
            subject["display_name"] = member.display_name if member else f"Discord user {match.group(1)}"
        return web.json_response({
            "officer": officer,
            "subject": subject,
            "releases": release_items,
            "cases": case_items,
            "appeals": [dict(row) for row in appeals],
        })

    async def admin_violation_matrix(self, request: web.Request) -> web.Response:
        import core
        try:
            sheets = core.load_workbook_sheets()
        except (OSError, ValueError) as exc:
            return web.json_response({"error": str(exc)}, status=500)
        return web.json_response({
            "sheets": sheets,
            "total": sum(len(sheet["rows"]) for sheet in sheets),
            "workbook": "violations.xlsx",
        })

    async def admin_investigator_update(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; user_id = request.match_info["user_id"]; data = await request.json()
        timezone_name = str(data.get("timezone", "UTC"))[:80]
        try:
            from zoneinfo import ZoneInfo
            ZoneInfo(timezone_name)
        except Exception:
            return web.json_response({"error": "Use a valid IANA timezone, e.g. Europe/Berlin."}, status=400)
        special = str(data.get("special_information", ""))[:1000]
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with core.db_connect() as conn:
            conn.execute("UPDATE investigator_profiles SET timezone=?,special_information=?,updated_at=? WHERE user_id=?", (timezone_name, special, now, user_id))
        self._admin_audit(member.id, "investigator.profile_updated", "investigator", user_id)
        return web.json_response({"ok": True})

    async def admin_investigator_sync(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]; guild = request["guild"]
        from cogs.investigators import ensure_profile
        config = core.load_config(); role_ids = {int(x) for x in config.get("investigator_settings", {}).get("ia_role_ids", [])}
        count = 0
        for user in guild.members:
            if any(role.id in role_ids for role in user.roles):
                ensure_profile(user.id, user.joined_at.isoformat() if user.joined_at else None, "estimated")
                count += 1
        self._admin_audit(member.id, "investigators.synced", "investigators", "all", {"profiles_checked": count})
        return web.json_response({"ok": True, "count": count})

    async def admin_create_claim(self, request: web.Request) -> web.Response:
        import core
        from cogs.investigators import is_ia_member, is_profile_moderator, ensure_profile
        actor = request["member"]; guild = request["guild"]; data = await request.json()
        if not is_ia_member(actor): return web.json_response({"error": "Only configured IA personnel can create assignments."}, status=403)
        officer_id = str(data.get("officer_id", "")); target_id = str(data.get("investigator_id", "")); case_code = str(data.get("case_code", "")).strip().upper() or None
        officer = guild.get_member(int(officer_id)) if officer_id.isdigit() else None
        target = guild.get_member(int(target_id)) if target_id.isdigit() else None
        if not officer or not target: return web.json_response({"error": "Select valid server members for officer and investigator."}, status=400)
        if not is_ia_member(target): return web.json_response({"error": "The selected investigator does not have a configured IA role."}, status=400)
        if target.id != actor.id and not is_profile_moderator(actor): return web.json_response({"error": "Only IA profile moderators or administrators can assign another investigator."}, status=403)
        if target.id != actor.id and not case_code: return web.json_response({"error": "A case reference is required when assigning another investigator."}, status=400)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        ensure_profile(target.id)
        with core.db_connect() as conn:
            case_row = None
            if case_code:
                case_row = conn.execute("SELECT id FROM cases WHERE case_code=?", (case_code,)).fetchone()
                if not case_row: return web.json_response({"error": "Case reference was not found."}, status=404)
                conn.execute("UPDATE cases SET assigned_to=?,updated_at=? WHERE id=?", (str(target.id), now, case_row["id"]))
            conn.execute("INSERT INTO investigator_claims(investigator_id,officer_id,case_code,created_at) VALUES(?,?,?,?)", (str(target.id), str(officer.id), case_code, now))
        self._admin_audit(actor.id, "investigator.assignment_created", "investigator_claim", officer.id, {"case_code": case_code, "assigned_investigator_id": target.id})
        return web.json_response({"ok": True, "investigator": target.display_name, "officer": officer.display_name, "case_code": case_code})

    async def admin_stats(self, request: web.Request) -> web.Response:
        import core
        from cogs.investigators import is_ia_member
        from cogs.statistics import parse_period, configured_punishment_counts
        member = request["member"]
        if not is_ia_member(member): return web.json_response({"error": "Statistics are restricted to configured IA personnel."}, status=403)
        try:
            start_label, end_label, start_iso, end_iso = parse_period(request.query.get("start_date"), request.query.get("end_date"))
        except ValueError as exc:
            return web.json_response({"error": str(exc)}, status=400)
        investigator = request.query.get("investigator") or None
        with core.db_connect() as conn:
            where = "created_at >= ? AND created_at < ? AND status='published'"; params = [start_iso, end_iso]
            if investigator: where += " AND requested_by=?"; params.append(investigator)
            releases = conn.execute(f"SELECT payload_json,requested_by,created_at FROM releases WHERE {where} ORDER BY created_at", params).fetchall()
            case_where = "created_at >= ? AND created_at < ?"; case_params = [start_iso, end_iso]
            if investigator: case_where += " AND assigned_to=?"; case_params.append(investigator)
            cases_total = conn.execute(f"SELECT COUNT(*) FROM cases WHERE {case_where}", case_params).fetchone()[0]
            closed_where = "updated_at >= ? AND updated_at < ? AND status IN ('Closed','Dismissed','Resolved')"; closed_params = [start_iso, end_iso]
            if investigator: closed_where += " AND assigned_to=?"; closed_params.append(investigator)
            cases_closed = conn.execute(f"SELECT COUNT(*) FROM cases WHERE {closed_where}", closed_params).fetchone()[0]
            appeal_where = "updated_at >= ? AND updated_at < ? AND reviewer_id IS NOT NULL"; appeal_params = [start_iso, end_iso]
            if investigator: appeal_where += " AND reviewer_id=?"; appeal_params.append(investigator)
            appeals_reviewed = conn.execute(f"SELECT COUNT(*) FROM appeals WHERE {appeal_where}", appeal_params).fetchone()[0]
        counts, disciplinary = configured_punishment_counts(releases)
        return web.json_response({"start": start_label, "end": end_label, "published_disciplinary_releases": disciplinary,
            "total_actions": sum(counts.values()), "punishments": counts, "cases_opened": cases_total,
            "cases_closed": cases_closed, "appeals_reviewed": appeals_reviewed})

    async def admin_reload_config(self, request: web.Request) -> web.Response:
        import core
        member = request["member"]
        if not member.guild_permissions.administrator:
            return web.json_response({"error": "Only server administrators can reload and validate the bot configuration."}, status=403)
        try:
            core.load_config(); core.load_templates(); core.load_options("punishments.json")
            categories = core.load_violation_categories()
            count = sum(len(category["records"]) for category in categories)
        except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
            return web.json_response({"error": str(exc)}, status=400)
        self._admin_audit(member.id, "config.reloaded", "configuration", "all", {"categories": len(categories), "offenses": count})
        return web.json_response({"ok": True, "categories": len(categories), "offenses": count})

    async def admin_backup(self, request: web.Request) -> web.Response:
        import core
        member: discord.Member = request["member"]
        memory=io.BytesIO()
        with zipfile.ZipFile(memory,"w",zipfile.ZIP_DEFLATED) as archive:
            for rel in ("config/config.json","config/templates.json","config/punishments.json","config/status.json","data/ia.sqlite3","violations.xlsx"):
                file=Path(__file__).parent/rel
                if file.exists(): archive.write(file,arcname=rel)
        self._admin_audit(member.id,"created_backup","backup","configuration-and-database")
        return web.Response(body=memory.getvalue(),content_type="application/zip",headers={"Content-Disposition":'attachment; filename="rcpd-ia-backup.zip"'})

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

    def _build_v2_view(self, data: Any) -> discord.ui.LayoutView | None:
        if data is None or data == []:
            return None
        if not isinstance(data, list) or len(data) > 40:
            raise ValueError("Components V2 supports up to 40 top-level/components combined.")
        if not hasattr(discord.ui, "LayoutView"):
            raise ValueError("Components V2 requires discord.py 2.6.4 or newer. Update requirements and restart the bot.")
        view = discord.ui.LayoutView(timeout=None)
        count = 0

        async def acknowledge(interaction: discord.Interaction, message: str):
            text = message.strip()[:1900] or "This component was used."
            await interaction.response.send_message(text, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

        def make_item(item: dict[str, Any]):
            nonlocal count
            if not isinstance(item, dict):
                raise ValueError("Every Components V2 item must be an object.")
            count += 1
            if count > 40:
                raise ValueError("A Components V2 message cannot exceed 40 components.")
            kind = str(item.get("type") or "").lower()
            if kind == "text":
                content = str(item.get("content") or "")
                if not content or len(content) > 4000: raise ValueError("Text Display content must contain 1–4,000 characters.")
                return discord.ui.TextDisplay(content)
            if kind == "separator":
                spacing = discord.SeparatorSpacing.large if item.get("spacing") == "large" else discord.SeparatorSpacing.small
                return discord.ui.Separator(visible=bool(item.get("visible", True)), spacing=spacing)
            if kind == "thumbnail":
                url = self._valid_url(item.get("url"), "Thumbnail URL", optional=False)
                return discord.ui.Thumbnail(url, description=str(item.get("description") or "")[:1024] or None)
            if kind == "media_gallery":
                urls = item.get("items") or []
                if not isinstance(urls, list) or not 1 <= len(urls) <= 10: raise ValueError("Media Gallery needs 1–10 image URLs.")
                media = [discord.MediaGalleryItem(self._valid_url(u, "Gallery image URL", optional=False)) for u in urls]
                return discord.ui.MediaGallery(*media)
            if kind == "button":
                label = str(item.get("label") or "Button")[:80]
                style_map = {"primary": discord.ButtonStyle.primary, "secondary": discord.ButtonStyle.secondary, "success": discord.ButtonStyle.success, "danger": discord.ButtonStyle.danger}
                url = self._valid_url(item.get("url"), "Button URL")
                if url:
                    return discord.ui.Button(label=label, style=discord.ButtonStyle.link, url=url)
                custom_id = str(item.get("custom_id") or f"rcpd:v2:{count}")[:100]
                button = discord.ui.Button(label=label, style=style_map.get(str(item.get("style") or "primary").lower(), discord.ButtonStyle.primary), custom_id=custom_id)
                reply = str(item.get("reply") or "Button clicked.")
                async def button_callback(interaction: discord.Interaction): await acknowledge(interaction, reply)
                button.callback = button_callback
                return button
            if kind in {"string_select", "user_select", "role_select", "channel_select", "mentionable_select"}:
                common = {"placeholder": str(item.get("placeholder") or "Choose an option")[:150], "min_values": max(0, min(25, int(item.get("min_values", 1)))), "max_values": max(1, min(25, int(item.get("max_values", 1)))), "custom_id": str(item.get("custom_id") or f"rcpd:v2:select:{count}")[:100]}
                if kind == "string_select":
                    raw_options = item.get("options") or []
                    if not isinstance(raw_options, list) or not 1 <= len(raw_options) <= 25: raise ValueError("String dropdowns need 1–25 options.")
                    options = []
                    for option in raw_options:
                        if not isinstance(option, dict): raise ValueError("Dropdown options must be objects.")
                        options.append(discord.SelectOption(label=str(option.get("label") or option.get("value") or "Option")[:100], value=str(option.get("value") or "option")[:100], description=str(option.get("description") or "")[:100] or None, default=bool(option.get("default", False))))
                    select = discord.ui.Select(options=options, **common)
                elif kind == "user_select": select = discord.ui.UserSelect(**common)
                elif kind == "role_select": select = discord.ui.RoleSelect(**common)
                elif kind == "channel_select": select = discord.ui.ChannelSelect(**common)
                else: select = discord.ui.MentionableSelect(**common)
                reply = str(item.get("reply") or "Selection received.")
                async def select_callback(interaction: discord.Interaction):
                    chosen = getattr(select, "values", [])
                    await acknowledge(interaction, reply + ("\nSelected: " + ", ".join(str(x) for x in chosen) if chosen else ""))
                select.callback = select_callback
                return select
            if kind == "action_row":
                children = item.get("items") or []
                if not isinstance(children, list) or not 1 <= len(children) <= 5: raise ValueError("Action Row must contain 1–5 buttons/select menus.")
                return discord.ui.ActionRow(*(make_item(child) for child in children))
            if kind == "section":
                content = str(item.get("content") or "")
                if not content: raise ValueError("Section needs text content.")
                accessory_url = self._valid_url(item.get("thumbnail"), "Section thumbnail URL")
                accessory = discord.ui.Thumbnail(accessory_url) if accessory_url else discord.ui.Button(label=str(item.get("button_label") or "Open"), url=self._valid_url(item.get("url"), "Section button URL", optional=False))
                return discord.ui.Section(discord.ui.TextDisplay(content), accessory=accessory)
            if kind == "container":
                children = item.get("children") or []
                if not isinstance(children, list) or not children: raise ValueError("Container needs at least one child component.")
                allowed_children = {"text", "separator", "section", "media_gallery", "action_row"}
                if any(not isinstance(child, dict) or child.get("type") not in allowed_children for child in children):
                    raise ValueError("Container children must be Text Display, Separator, Section, Media Gallery, or Action Row components.")
                accent = str(item.get("accent_color") or "#a51e2d").lstrip("#")
                if not re.fullmatch(r"[0-9a-fA-F]{6}", accent): raise ValueError("Container accent color must be a six-digit hex color.")
                return discord.ui.Container(*(make_item(child) for child in children), accent_colour=discord.Color(int(accent, 16)))
            raise ValueError(f"Unsupported Components V2 type: {kind or 'missing'}")

        for component in data:
            built = make_item(component)
            if str(component.get("type") or "").lower() in {"button", "string_select", "user_select", "role_select", "channel_select", "mentionable_select"}:
                view.add_item(discord.ui.ActionRow(built))
            else:
                view.add_item(built)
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
            v2_components = payload.get("v2_components", [])
            if v2_components:
                if content.strip() or payload.get("embeds") or payload.get("buttons"):
                    raise ValueError("Components V2 messages cannot be mixed with traditional content, embeds, or legacy buttons. Use Text Display components for message text.")
                embeds = []
                view = self._build_v2_view(v2_components)
            else:
                embeds = self._build_embeds(payload.get("embeds", []))
                view = self._build_view(payload.get("buttons", []))
            if not content.strip() and not embeds and view is None:
                raise ValueError("Add message content, an embed, or components.")
            sender_name = str(payload.get("sender_name") or "").strip()
            sender_avatar = self._valid_url(payload.get("sender_avatar"), "Webhook avatar URL")
            if len(sender_name) > 80:
                raise ValueError("Webhook display name must be 80 characters or fewer.")
            if sender_name or sender_avatar:
                if payload.get("v2_components"):
                    raise ValueError("Custom webhook names/avatars are not available for Components V2 messages. Send using the bot identity.")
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
