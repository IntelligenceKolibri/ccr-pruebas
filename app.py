import base64
import io
import random
import re
import string
import uuid
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import streamlit as st

from datos import clave, get_datos, normaliza_residentes

st.set_page_config(page_title="Intranet CCR", page_icon="🏡", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""<style>
#MainMenu,footer,header,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],.stDeployButton{display:none!important}
html,body,.stApp{background:#0a0f1c!important}
.block-container{padding:0!important;max-width:520px!important}
[data-testid="stAppViewContainer"]>section{padding:0!important}
.stApp [data-testid="stVerticalBlock"]{gap:0}
body,.stApp{-webkit-user-select:none;user-select:none}
</style>""", unsafe_allow_html=True)

# Diseño de la app (incluido aquí para no depender de carpetas)
UI_CSS = ':host{display:block}\n*{box-sizing:border-box;margin:0;-webkit-tap-highlight-color:transparent}\n.app{font-family:\'Outfit\',system-ui,-apple-system,sans-serif;color:#f1f5f9;min-height:calc(100vh - 4px);position:relative;background:#0a0f1c;\n padding:18px 18px 110px;max-width:520px;margin:0 auto;overflow:hidden}\n.bg{position:absolute;inset:0;pointer-events:none;background:radial-gradient(420px 320px at 0% 0%,rgba(16,185,129,.3),transparent 70%),\n radial-gradient(380px 320px at 100% 28%,rgba(56,189,248,.18),transparent 70%)}\n.in{position:relative}\nbutton{font:inherit;color:inherit;border:0;background:none;cursor:pointer}\na{color:inherit;text-decoration:none}\n.mu{color:#94a3b8}\nh1{font-size:30px;font-weight:800;letter-spacing:-.02em;line-height:1.1}\n.gl{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);border-radius:24px}\n.tag{display:inline-flex;gap:6px;align-items:center;padding:6px 12px;border-radius:999px;font-size:13px;font-weight:700}\n.ok{background:rgba(16,185,129,.15);color:#6ee7b7;border:1px solid rgba(16,185,129,.35)}\n.gray{background:rgba(255,255,255,.07);color:#cbd5e1}\n.av{width:50px;height:50px;border-radius:17px;background:linear-gradient(135deg,#10b981,#0ea5e9);display:grid;place-items:center;font-weight:800;font-size:18px;color:#04121a}\n.back{font-weight:600;color:#94a3b8;font-size:16px;padding:4px 0 6px}\n.sec{font-size:13px;font-weight:700;color:#94a3b8;letter-spacing:.1em;margin:24px 0 10px;display:flex;justify-content:space-between}\n/* pánico */\n.panic{margin-top:18px;border-radius:26px;padding:6px;background:linear-gradient(90deg,#dc2626,#f43f5e);box-shadow:0 14px 30px -10px rgba(244,63,94,.7);\n position:relative;height:74px;touch-action:none;overflow:hidden}\n.panic .fill{position:absolute;left:0;top:0;bottom:0;width:0;background:rgba(255,255,255,.2)}\n.panic .knob{position:absolute;left:6px;top:6px;width:62px;height:62px;border-radius:21px;background:#fff;display:grid;place-items:center;font-size:30px;\n box-shadow:0 4px 12px rgba(0,0,0,.3);z-index:2;animation:nudge 2.4s ease-in-out infinite}\n@keyframes nudge{0%,70%,100%{transform:translateX(0)}80%{transform:translateX(14px)}90%{transform:translateX(0)}}\n.panic.drag .knob{animation:none}\n.panic p{position:absolute;left:0;right:0;top:50%;transform:translateY(-50%);text-align:center;font-weight:800;letter-spacing:.06em;font-size:15px;padding-left:56px;pointer-events:none}\n.panic small{display:block;font-weight:500;letter-spacing:0;font-size:12px;opacity:.9}\n.panic.sent{background:linear-gradient(90deg,#16a34a,#10b981)}\n.qa{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:16px}\n.qa>*{padding:16px;height:118px;display:flex;flex-direction:column;justify-content:space-between;text-align:left;transition:transform .12s}\n.qa>*:active{transform:scale(.97)}\n.qa .i{width:44px;height:44px;border-radius:15px;display:grid;place-items:center;font-size:23px}\n.qa b{font-size:16px;display:block}.qa small{font-size:12.5px;color:#94a3b8;display:block;margin-top:1px}\n.qa .dot{position:absolute}\n.aviso{padding:16px;display:flex;gap:12px;border-left:4px solid #fbbf24;margin-bottom:10px}\n.aviso p{font-size:14.5px;line-height:1.4}\n.em{display:grid;grid-template-columns:repeat(4,1fr);gap:9px}\n.em a{text-align:center;padding:12px 2px;font-size:12px;font-weight:600}.em span{display:block;font-size:24px;margin-bottom:4px}\n.fin{display:flex;align-items:center;gap:14px;padding:16px;width:100%;text-align:left;margin-top:12px}\n.fin .i{width:48px;height:48px;border-radius:16px;background:linear-gradient(135deg,#6366f1,#0ea5e9);display:grid;place-items:center;font-size:24px}\n.priv{font-size:11px;color:rgba(255,255,255,.35);line-height:1.45;margin-top:26px;text-align:justify}\n.out{display:block;margin:16px auto 0;color:#94a3b8;font-weight:600;padding:8px 16px}\n/* tab bar */\n.tabbar{position:fixed;bottom:0;left:50%;transform:translateX(-50%);width:min(520px,100%);height:82px;background:rgba(10,15,28,.9);backdrop-filter:blur(20px);\n -webkit-backdrop-filter:blur(20px);border-top:1px solid rgba(255,255,255,.08);display:flex;justify-content:space-around;padding:10px 6px 0;z-index:40}\n.tabbar button{text-align:center;font-size:11.5px;color:#64748b;font-weight:600;flex:1;position:relative}\n.tabbar span{display:block;font-size:23px;margin-bottom:2px;filter:grayscale(1);opacity:.55}\n.tabbar .on{color:#6ee7b7}.tabbar .on span{filter:none;opacity:1}\n.tabbar i{position:absolute;top:-2px;left:58%;background:#f43f5e;color:#fff;font-style:normal;font-size:11px;font-weight:800;border-radius:999px;padding:1px 6px}\n/* formularios */\n.lbl{font-size:14px;font-weight:600;color:#94a3b8;margin:16px 0 8px}\n.inp{width:100%;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:16px;padding:16px;font:inherit;font-size:16px;color:#e2e8f0;outline:0}\n.inp:focus{border-color:#10b981}\n.btn{display:block;width:100%;margin-top:22px;border-radius:18px;padding:17px;text-align:center;font-weight:800;font-size:17px;\n background:linear-gradient(120deg,#10b981,#0ea5e9);color:#04121a;box-shadow:0 12px 24px -12px #10b981;transition:transform .12s}\n.btn:active{transform:scale(.97)}\n.btn.ghost{background:rgba(255,255,255,.08);color:#e2e8f0;border:1px solid rgba(255,255,255,.14);box-shadow:none}\n.btn.wa{background:#25d366;color:#052e16;box-shadow:0 12px 24px -12px #25d366}\n.seg{display:flex;background:rgba(255,255,255,.06);border-radius:16px;padding:4px}\n.seg button{flex:1;padding:11px 4px;border-radius:12px;font-size:14.5px;font-weight:700;color:#94a3b8}\n.seg .on{background:#fff;color:#0f172a}\n.chips{display:flex;flex-wrap:wrap;gap:8px}\n.chips button{padding:11px 14px;border-radius:14px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);font-size:15px;font-weight:600}\n.chips .on{background:rgba(16,185,129,.18);border-color:#10b981;color:#6ee7b7}\n.err{background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.5);color:#fecaca;border-radius:16px;padding:12px;margin-top:14px;font-weight:600;text-align:center;font-size:14px}\n/* ticket */\n.ticket{background:#f8fafc;color:#0f172a;border-radius:28px;overflow:hidden;margin-top:16px;box-shadow:0 30px 60px -20px rgba(16,185,129,.5);animation:rise .5s cubic-bezier(.2,1.3,.4,1)}\n@keyframes rise{from{transform:translateY(30px) scale(.95);opacity:0}}\n.ticket .h{background:linear-gradient(120deg,#10b981,#0ea5e9);padding:18px 20px;color:#04121a}\n.ticket .h small{font-size:12px;font-weight:800;letter-spacing:.12em;opacity:.8}.ticket .h b{font-size:22px;display:block}\n.ticket .q{display:grid;place-items:center;padding:16px 0 4px}.ticket .q img{width:210px;height:210px;image-rendering:pixelated}\n.code{text-align:center;font-weight:800;letter-spacing:.25em;font-size:14px;color:#64748b}\n.cut{height:22px;position:relative}.cut:before,.cut:after{content:"";position:absolute;top:0;width:22px;height:22px;border-radius:50%;background:#0a0f1c}\n.cut:before{left:-11px}.cut:after{right:-11px}.cut i{position:absolute;left:20px;right:20px;top:10px;border-top:2px dashed #cbd5e1}\n.kv{display:grid;grid-template-columns:1fr 1fr;gap:12px 10px;padding:0 20px 20px;font-size:12px;color:#64748b}.kv b{display:block;color:#0f172a;font-size:15.5px}\n/* listas */\n.pc{padding:16px;margin-bottom:12px}\n.pc .t{display:flex;justify-content:space-between;align-items:center;gap:8px}\n.pc b{font-size:17px}\n.st{display:flex;gap:12px;align-items:flex-start;padding:7px 0}\n.st .d{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-size:13px;flex:none;color:#04121a;font-weight:800}\n.st .d.y{background:#10b981}.st .d.n{background:rgba(255,255,255,.08);border:2px solid #fbbf24}.st .d.o{background:rgba(255,255,255,.06);border:2px solid rgba(255,255,255,.15)}\n.st b{font-size:14px;display:block}.st small{font-size:12px;color:#94a3b8}\n.photo{margin-top:10px;border-radius:18px;overflow:hidden;max-height:220px}.photo img{width:100%;display:block;object-fit:cover}\n.ks{display:flex;gap:10px;margin-top:14px}.ks>div{flex:1;padding:14px 6px;text-align:center}.ks b{font-size:26px;display:block}.ks small{font-size:12px;color:#94a3b8}\n.row{display:flex;gap:10px;margin-top:12px}.row .btn{margin-top:0;padding:13px;font-size:15px}\n.empty{text-align:center;color:#94a3b8;padding:30px 10px}\n/* moroso */\n.lock{margin-top:12vh;text-align:center;padding:28px 20px;border-radius:28px;background:rgba(239,68,68,.12);border:2px solid rgba(239,68,68,.5)}\n.lock .e{font-size:64px}\n.logo{width:88px;height:88px;border-radius:30px;background:linear-gradient(135deg,#10b981,#0ea5e9);display:grid;place-items:center;font-size:46px;\n box-shadow:0 20px 40px -10px rgba(16,185,129,.6)}\n.toast{position:fixed;left:50%;top:16px;transform:translateX(-50%);z-index:60;background:#0f172a;border:1px solid rgba(255,255,255,.2);max-width:92%;\n padding:12px 18px;border-radius:999px;font-weight:700;box-shadow:0 10px 30px rgba(0,0,0,.5);animation:tin .3s,tout .4s 3s forwards;text-align:center}\n@keyframes tin{from{opacity:0;transform:translate(-50%,-20px)}}@keyframes tout{to{opacity:0;transform:translate(-50%,-20px)}}\n.busy{position:fixed;inset:0;z-index:70;background:rgba(10,15,28,.55);display:none;place-items:center}\n.busy.on{display:grid}\n.spin{width:50px;height:50px;border-radius:50%;border:5px solid rgba(255,255,255,.2);border-top-color:#10b981;animation:sp 1s linear infinite;margin:0 auto}\n@keyframes sp{to{transform:rotate(360deg)}}\n.pbi{position:relative;width:100%;height:72vh;border-radius:20px;overflow:hidden;margin-top:12px;background:#0a0f1c}\n.pbi iframe{position:absolute;inset:0;width:100%;height:calc(100% + 36px);border:0}\n'
UI_JS = 'const esc = s => String(s ?? "").replace(/[&<>"\']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;","\'":"&#39;"}[c]));\nconst LS = "ccr_ios_mail";   // misma llave que usaba la app anterior\nconst fmtw = s => esc(s).replace(/\\*([^*\\n]+)\\*/g, "<b>$1</b>").replace(/_([^_\\n]+)_/g, "<i>$1</i>").replace(/\\n/g, "<br>");\nconst wa = (num, txt) => `https://wa.me/${num}?text=${encodeURIComponent(txt)}`;\n\nfunction font() {\n  if (!document.getElementById("outfit-font")) {\n    const l = document.createElement("link");\n    l.id = "outfit-font"; l.rel = "stylesheet";\n    l.href = "https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800;900&display=swap";\n    document.head.appendChild(l);\n  }\n}\n\nconst TABS = [["home", "🏠", "Inicio"], ["pases", "🎟️", "Pases"], ["paq", "📦", "Paquetes"], ["reporte", "📊", "Finanzas"]];\nconst tabbar = (D, cur) => `<nav class="tabbar">${TABS.filter(t => t[0] !== "reporte" || D.finanzas).map(t =>\n  `<button data-go="${t[0]}" class="${t[0] === cur ? "on" : ""}"><span>${t[1]}</span>${t[2]}${t[0] === "paq" && D.stats.caseta ? `<i>${D.stats.caseta}</i>` : ""}</button>`).join("")}</nav>`;\n\nconst ESTADO = {\n  "esperado": ["🔵 En camino", "background:rgba(56,189,248,.15);color:#7dd3fc"],\n  "en caseta": ["🟡 En caseta", "background:rgba(251,191,36,.15);color:#fcd34d"],\n  "entregado": ["✓ Entregado", "background:rgba(16,185,129,.15);color:#6ee7b7"],\n};\n\nconst S = {\n  boot: () => `<div class="in" style="padding-top:38vh;text-align:center"><div class="spin"></div><p class="mu" style="margin-top:14px">Abriendo…</p></div>`,\n\n  login: (D) => `<div class="in" style="padding-top:9vh">\n    <div class="logo">🏡</div><h1 style="margin-top:22px;font-size:36px">Bienvenido<br>a casa.</h1>\n    <p class="mu" style="margin-top:6px;font-size:16px">Calzada y Cerrada de la Romería</p>\n    <form id="lf"><div class="lbl">Tu teléfono (10 dígitos) o correo</div>\n     <input class="inp" id="lid" autocomplete="email" autocapitalize="none" autocorrect="off" spellcheck="false" placeholder="55 1234 5678">\n     <button class="btn" type="submit">Entrar</button></form>\n    ${D.error ? `<div class="err">${esc(D.error)}</div>` : ""}\n    <p class="mu" style="text-align:center;font-size:13px;margin-top:16px">🔒 Solo lo pedimos una vez en este teléfono</p></div>`,\n\n  moroso: (D) => `<div class="in"><div class="lock"><div class="e">🔒</div><h1 style="margin-top:10px">Acceso restringido</h1>\n    <p style="margin-top:12px;font-size:16px;line-height:1.5">Hola <b>${esc(D.user.primer)}</b> (${esc(D.user.casa)}), favor de contactar a la <b>coordinación</b> por adeudo.</p></div>\n    <a class="btn ghost" href="tel:${D.tel.caseta}">🏢 Llamar a caseta</a>\n    <button class="out" data-act="logout">Cerrar sesión</button></div>`,\n\n  home: (D) => `<div class="in">\n    <div style="display:flex;justify-content:space-between;align-items:center"><div><p class="mu" style="font-size:15px">${esc(D.saludo)}</p><h1>${esc(D.user.primer)} 👋</h1></div><div class="av">${esc(D.user.ini)}</div></div>\n    <div style="display:flex;gap:8px;margin-top:10px;flex-wrap:wrap"><span class="tag ok">✓ Al corriente</span><span class="tag gray">🏠 ${esc(D.user.casa)}</span><span class="tag gray">${esc(D.fecha)}</span></div>\n    <div class="panic" id="panic"><div class="fill"></div><div class="knob">🚨</div><p>DESLIZA PARA PEDIR AYUDA<small>Avisa a seguridad con tu ubicación</small></p></div>\n    <div class="qa">\n     <button class="gl" data-go="pase_new"><div class="i" style="background:rgba(16,185,129,.18)">🎟️</div><div><b>Pase de visita</b><small>QR en 10 segundos</small></div></button>\n     <button class="gl" data-go="paq"><div class="i" style="background:rgba(251,191,36,.18)">📦</div><div><b>Paquetes</b><small>${D.stats.caseta ? `${D.stats.caseta} en caseta 🟡` : D.stats.camino ? `${D.stats.camino} en camino` : "Avisa a caseta"}</small></div></button>\n     <a class="gl" href="tel:${D.tel.caseta}"><div class="i" style="background:rgba(56,189,248,.18)">🏢</div><div><b>Llamar caseta</b><small>Respuesta inmediata</small></div></a>\n     <a class="gl" href="${wa(D.tel.reporte, "Hola, quiero levantar un reporte")}" target="_blank"><div class="i" style="background:rgba(244,114,182,.18)">🛠️</div><div><b>Reportar</b><small>Fallas y mantenimiento</small></div></a>\n    </div>\n    <div class="sec"><span>AVISOS</span></div>\n    ${(D.avisos.length ? D.avisos : ["No hay avisos vigentes por el momento."]).slice(0, 3).map(a => `<div class="gl aviso"><span style="font-size:24px">📢</span><p>${fmtw(a)}</p></div>`).join("")}\n    <div class="sec"><span>EMERGENCIAS</span></div>\n    <div class="em"><a class="gl" href="tel:911"><span>📞</span>911</a><a class="gl" href="tel:${D.tel.pcivil}"><span>🛡️</span>Prot. Civil</a>\n     <a class="gl" href="${wa(D.tel.transito, "Quiero reportar un automóvil con tránsito.")}" target="_blank"><span>🚗</span>Tránsito</a>\n     <a class="gl" href="${wa(D.tel.animal, "Hola, quiero hacer un reporte")}" target="_blank"><span>🐾</span>Animal</a></div>\n    ${D.finanzas ? `<button class="gl fin" data-go="reporte"><div class="i">📊</div><div style="flex:1"><b style="font-size:16px">Ingresos y egresos</b><p class="mu" style="font-size:13px">Transparencia de la comunidad</p></div><span class="mu">›</span></button>` : ""}\n    <p class="priv"><b>Aviso de Privacidad:</b> La Coordinación de Calzada y Cerrada de la Romería (CCR) es responsable del tratamiento de los datos personales proporcionados por los residentes. Sus datos de identificación y contacto (correo electrónico y/o teléfono) serán utilizados única y exclusivamente para validar el acceso y garantizar la seguridad dentro de la aplicación. Sus datos no serán compartidos, transferidos ni utilizados para ningún otro fin ajeno a la operación de esta comunidad.</p>\n    <button class="out" data-act="logout">Cerrar sesión</button></div>${tabbar(D, "home")}`,\n\n  pase_new: (D) => `<div class="in"><button class="back" data-go="pases">← Pases</button><h1>Nuevo pase 🎟️</h1>\n    <p class="mu" style="margin-top:4px">Caseta lo escanea y la visita pasa directo</p>\n    <form id="pf"><div class="lbl">Nombre de la visita</div><input class="inp" id="vis" required placeholder="Ej. Juan Pérez · Repartidor Rappi">\n    <div class="lbl">Placas (opcional)</div><input class="inp" id="pla" autocapitalize="characters" placeholder="ABC-123-D">\n    <div class="lbl">Vehículo (opcional)</div><input class="inp" id="veh" placeholder="Ej. Mazda 3 gris · Moto">\n    <div class="lbl">¿Cuándo?</div><div class="seg" id="tipo"><button type="button" data-t="hoy" class="on">Hoy</button><button type="button" data-t="otro">Otro día</button><button type="button" data-t="perm">♾️ Siempre</button></div>\n    <input class="inp" id="fecha" type="date" min="${D.hoyiso}" value="${D.hoyiso}" style="display:none;margin-top:10px">\n    <p class="mu" id="tdesc" style="font-size:13px;margin-top:8px">Válido solo hoy hasta las 23:59</p>\n    <button class="btn" type="submit">Generar pase</button></form></div>`,\n\n  pase_ok: (D) => {\n    const p = D.pase;\n    return `<div class="in"><button class="back" data-go="pases">← Mis pases</button><h1>Pase listo ✨</h1>\n    <div class="ticket" id="ticket"><div class="h"><small>PASE DE VISITA · CCR</small><b>${esc(p.visita)}</b></div>\n     <div class="q"><img src="${p.qr}" alt="QR"></div><p class="code">${esc(p.id)}</p><div class="cut"><i></i></div>\n     <div class="kv"><div>Autoriza<b>${esc(p.casa)}</b></div><div>Placas<b>${esc(p.placas || "—")}</b></div>\n      <div>Vehículo<b>${esc(p.vehiculo || "—")}</b></div><div>Vigencia<b>${esc(p.vig)}</b></div></div></div>\n    <button class="btn wa" id="share">Compartir por WhatsApp</button>\n    <p class="mu" style="text-align:center;font-size:13px;margin-top:12px">Se envía como imagen · la caseta lo valida al escanear</p></div>`;\n  },\n\n  pases: (D) => `<div class="in"><h1>Mis pases 🎟️</h1><p class="mu" style="margin-top:4px">Pases activos de tu casa</p>\n    <button class="btn" data-go="pase_new">+ Nuevo pase</button><div style="height:16px"></div>\n    ${D.pases.length ? D.pases.map(p => `<div class="gl pc"><div class="t"><div style="min-width:0"><b>${esc(p.visita)}</b>\n      <p class="mu" style="font-size:13px">${esc([p.vehiculo, p.placas].filter(Boolean).join(" · ") || "Sin vehículo")}</p></div>\n      <span class="tag ${p.vig === "Permanente" ? "ok" : "gray"}">${p.vig === "Permanente" ? "♾️ Siempre" : esc(p.vig)}</span></div>\n      <div class="row"><button class="btn ghost" data-act="ver_pase" data-id="${esc(p.id)}">Ver QR</button><button class="btn ghost" data-act="pase_off" data-id="${esc(p.id)}" style="color:#fda4af">Desactivar</button></div></div>`).join("")\n      : `<div class="empty">🎟️<br>No tienes pases activos.<br>Crea uno para tu visita o repartidor.</div>`}</div>${tabbar(D, "pases")}`,\n\n  paq: (D) => `<div class="in"><h1>Paquetes 📦</h1><p class="mu" style="margin-top:4px">Avisa a caseta y sigue tu entrega</p>\n    <div class="ks"><div class="gl"><b style="color:#fcd34d">${D.stats.caseta}</b><small>en caseta</small></div><div class="gl"><b style="color:#7dd3fc">${D.stats.camino}</b><small>en camino</small></div><div class="gl"><b style="color:#6ee7b7">${D.paqs.filter(p => p.estado === "entregado").length}</b><small>entregados</small></div></div>\n    <button class="btn" data-go="paq_new">+ Avisar nuevo paquete</button>\n    <div style="height:16px"></div>\n    ${D.paqs.length ? D.paqs.map(p => {\n      const e = ESTADO[p.estado] || ["", ""];\n      const paso = (ok, t, s, cls) => `<div class="st"><div class="d ${cls}">${ok ? "✓" : ""}</div><div><b>${t}</b><small>${esc(s)}</small></div></div>`;\n      return `<div class="gl pc" style="${p.estado === "en caseta" ? "border-color:rgba(251,191,36,.45)" : ""}"><div class="t"><b>${p.icon} ${esc(p.paq)}</b><span class="tag" style="${e[1]}">${e[0]}</span></div>\n       <p class="mu" style="font-size:13px;margin-top:2px">${esc([p.nombre && "A nombre de " + p.nombre, p.nota].filter(Boolean).join(" · "))}</p>\n       ${p.estado !== "entregado" ? `<div style="margin-top:8px">${paso(true, "Avisaste a caseta", p.esperado ? "Llega: " + p.esperado : "", "y")}\n         ${paso(p.estado === "en caseta", "Llegó a caseta", p.llego || "Pendiente", p.estado === "en caseta" ? "y" : "n")}\n         ${paso(false, "Entregado", "Pendiente", "o")}</div>` : `<p class="mu" style="font-size:12.5px;margin-top:4px">Entregado ${esc(p.entregado)}</p>`}\n       ${p.foto ? `<div class="photo"><img src="${p.foto}"></div>` : ""}</div>`;\n    }).join("") : `<div class="empty">📦<br>Aún no tienes paquetes registrados.</div>`}\n    <button class="out" data-act="refresh">↻ Actualizar</button></div>${tabbar(D, "paq")}`,\n\n  paq_new: (D) => `<div class="in"><button class="back" data-go="paq">← Paquetes</button><h1>Avisar paquete 📦</h1>\n    <p class="mu" style="margin-top:4px">Caseta sabrá que lo esperas</p>\n    <div class="lbl">¿De qué paquetería?</div><div class="chips" id="chips">${["📦 Amazon", "🟡 Mercado Libre", "🟨 DHL", "🟪 FedEx", "🔵 Estafeta", "🛵 Comida", "➕ Otra"].map((c, i) => `<button type="button" class="${i ? "" : "on"}" data-c="${c}">${c}</button>`).join("")}</div>\n    <div class="lbl">¿A nombre de quién?</div><input class="inp" id="nom" value="${esc(D.user.nombre)}">\n    <div class="lbl">¿Cuándo llega?</div><div class="seg" id="cuando"><button type="button" class="on">Hoy</button><button type="button">Mañana</button><button type="button">Esta semana</button></div>\n    <div class="lbl">Nota para caseta (opcional)</div><input class="inp" id="nota" placeholder="Ej. es frágil, déjenlo en la puerta">\n    <button class="btn" id="save">Avisar a caseta</button></div>`,\n\n  reporte: (D) => `<div class="in"><h1>Finanzas 📊</h1><p class="mu" style="margin-top:4px">Reporte de ingresos y egresos</p>\n    <div class="pbi"><iframe src="${esc(D.pbi)}" allowfullscreen></iframe></div></div>${tabbar(D, "reporte")}`,\n};\n\n// imagen del pase para compartir\nasync function ticketPNG(p) {\n  const W = 900, H = 1380, c = document.createElement("canvas"); c.width = W; c.height = H;\n  const x = c.getContext("2d");\n  x.fillStyle = "#0a0f1c"; x.fillRect(0, 0, W, H);\n  const r = (X, Y, w, h, rad) => { x.beginPath(); if (x.roundRect) x.roundRect(X, Y, w, h, rad); else x.rect(X, Y, w, h); };\n  r(40, 40, W - 80, H - 80, 48); x.fillStyle = "#f8fafc"; x.fill();\n  const g = x.createLinearGradient(40, 0, W - 40, 0); g.addColorStop(0, "#10b981"); g.addColorStop(1, "#0ea5e9");\n  x.save(); r(40, 40, W - 80, 220, 48); x.clip(); x.fillStyle = g; x.fillRect(40, 40, W - 80, 260); x.restore();\n  x.fillStyle = "#04121a"; x.font = "800 30px system-ui,sans-serif"; x.fillText("PASE DE VISITA · CCR", 90, 120);\n  x.font = "800 54px system-ui,sans-serif"; x.fillText(p.visita.slice(0, 26), 90, 200);\n  const img = new Image(); img.src = p.qr; await img.decode();\n  x.imageSmoothingEnabled = false; x.drawImage(img, 210, 310, 480, 480);\n  x.fillStyle = "#64748b"; x.font = "800 34px system-ui,sans-serif"; x.textAlign = "center"; x.fillText(p.id.split("").join(" "), W / 2, 850);\n  x.setLineDash([14, 12]); x.strokeStyle = "#cbd5e1"; x.lineWidth = 4; x.beginPath(); x.moveTo(90, 910); x.lineTo(W - 90, 910); x.stroke(); x.setLineDash([]);\n  x.textAlign = "left";\n  const kv = [["Autoriza", p.casa, 90, 990], ["Placas", p.placas || "—", 480, 990], ["Vehículo", p.vehiculo || "—", 90, 1130], ["Vigencia", p.vig, 480, 1130]];\n  kv.forEach(([k, v, X, Y]) => { x.fillStyle = "#64748b"; x.font = "600 28px system-ui,sans-serif"; x.fillText(k, X, Y);\n    x.fillStyle = "#0f172a"; x.font = "800 38px system-ui,sans-serif"; x.fillText(String(v).slice(0, 18), X, Y + 50); });\n  x.fillStyle = "#94a3b8"; x.font = "600 26px system-ui,sans-serif"; x.textAlign = "center"; x.fillText("Presenta este código en caseta", W / 2, H - 90);\n  return new Promise(res => c.toBlob(res, "image/png"));\n}\n\nlet AC = new AbortController();\nexport default function (component) {\n  const {data, parentElement, setTriggerValue} = component;\n  AC.abort(); AC = new AbortController();\n  font();\n  if (!data) return;\n  const D = data;\n  let k = 0;\n  const send = (o) => { const b = app.querySelector(".busy"); if (b) b.classList.add("on"); setTriggerValue("action", {...o, n: Date.now() + "-" + (k++)}); };\n\n  try {\n    if (D.store && D.store.set) localStorage.setItem(LS, D.store.set);\n    if (D.store && D.store.clear) localStorage.removeItem(LS);\n  } catch (e) {}\n  if (D.screen === "boot") {\n    let id = ""; try { id = localStorage.getItem(LS) || ""; } catch (e) {}\n    setTimeout(() => setTriggerValue("action", {type: "boot", id, n: "boot-" + Date.now()}), 40);\n  }\n\n  const old = parentElement.querySelector(".app"); if (old) old.remove();\n  const app = document.createElement("div"); app.className = "app";\n  app.innerHTML = `<div class="bg"></div>${(S[D.screen] || S.home)(D)}<div class="busy"><div class="spin"></div></div>${D.toast ? `<div class="toast">${esc(D.toast)}</div>` : ""}`;\n  parentElement.appendChild(app);\n  const $ = s => app.querySelector(s);\n  window.scrollTo({top: 0});\n\n  app.querySelectorAll("[data-go]").forEach(b => b.addEventListener("click", () => send({type: "nav", to: b.dataset.go})));\n  app.querySelectorAll("[data-act]").forEach(b => b.addEventListener("click", () => send({type: b.dataset.act, id: b.dataset.id})));\n\n  if (D.screen === "login") $("#lf").addEventListener("submit", ev => { ev.preventDefault(); const v = $("#lid").value.trim(); if (v) send({type: "login", id: v}); });\n\n  // pánico deslizable\n  const pn = $("#panic");\n  if (pn) {\n    const kn = pn.querySelector(".knob"), fill = pn.querySelector(".fill");\n    let sx = null, max = 0, dx = 0;\n    const start = e => { sx = (e.touches ? e.touches[0] : e).clientX; max = pn.clientWidth - kn.clientWidth - 12; pn.classList.add("drag"); };\n    const move = e => { if (sx === null) return; dx = Math.max(0, Math.min(max, (e.touches ? e.touches[0] : e).clientX - sx));\n      kn.style.transform = `translateX(${dx}px)`; fill.style.width = (dx + 40) + "px"; if (e.cancelable) e.preventDefault(); };\n    const end = () => {\n      if (sx === null) return; sx = null;\n      if (dx >= max * .88) {\n        pn.classList.add("sent"); pn.querySelector("p").innerHTML = "ENVIANDO ALERTA…<small>Abriendo WhatsApp</small>";\n        if (navigator.vibrate) navigator.vibrate([200, 100, 200]);\n        const base = `🚨 EMERGENCIA: ${D.user.nombre} de Casa ${D.user.casa} NECESITA AYUDA`;\n        const go = (extra) => {\n          setTriggerValue("action", {type: "panic", loc: extra.replace(/.*https/, "https").trim(), n: "p-" + Date.now()});\n          setTimeout(() => { location.href = wa(D.tel.control, base + extra); }, 450);\n        };\n        let done = false;\n        const t = setTimeout(() => { if (!done) { done = true; go(""); } }, 3500);\n        if (navigator.geolocation) navigator.geolocation.getCurrentPosition(p => { if (done) return; done = true; clearTimeout(t);\n          go(`\\n📍 Ubicación: https://maps.google.com/?q=${p.coords.latitude},${p.coords.longitude}`); }, () => {}, {timeout: 3000, maximumAge: 60000});\n      } else { kn.style.transition = "transform .3s"; kn.style.transform = ""; fill.style.width = "0"; setTimeout(() => kn.style.transition = "", 300); pn.classList.remove("drag"); }\n      dx = 0;\n    };\n    const sig = AC.signal;\n    kn.addEventListener("touchstart", start, {passive: true, signal: sig}); kn.addEventListener("mousedown", start, {signal: sig});\n    window.addEventListener("touchmove", move, {passive: false, signal: sig}); window.addEventListener("mousemove", move, {signal: sig});\n    window.addEventListener("touchend", end, {signal: sig}); window.addEventListener("mouseup", end, {signal: sig});\n  }\n\n  // nuevo pase\n  if (D.screen === "pase_new") {\n    let tipo = "hoy";\n    const desc = {hoy: "Válido solo hoy hasta las 23:59", otro: "Válido solo el día que elijas", perm: "Para repartidores, personal o familia: sirve hasta que lo desactives"};\n    app.querySelectorAll("#tipo button").forEach(b => b.addEventListener("click", () => {\n      app.querySelectorAll("#tipo button").forEach(x => x.classList.remove("on")); b.classList.add("on"); tipo = b.dataset.t;\n      $("#fecha").style.display = tipo === "otro" ? "block" : "none"; $("#tdesc").textContent = desc[tipo];\n    }));\n    $("#pf").addEventListener("submit", ev => { ev.preventDefault();\n      const vis = $("#vis").value.trim(); if (!vis) return;\n      send({type: "pase_new", visita: vis, placas: $("#pla").value.trim(), vehiculo: $("#veh").value.trim(), tipo, fecha: tipo === "otro" ? $("#fecha").value : ""}); });\n  }\n\n  // compartir pase\n  if (D.screen === "pase_ok" && D.pase) {\n    $("#share").addEventListener("click", async () => {\n      const p = D.pase, txt = `🎟️ Tu pase para entrar a CCR (${p.casa}). Muéstralo en caseta. Código: ${p.id}`;\n      try {\n        const blob = await ticketPNG(p), file = new File([blob], `Pase_${p.visita.replace(/\\s+/g, "_")}.png`, {type: "image/png"});\n        if (navigator.canShare && navigator.canShare({files: [file]})) { await navigator.share({files: [file], text: txt}); return; }\n        const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = file.name; document.body.appendChild(a); a.click(); a.remove();\n        setTimeout(() => { location.href = `https://wa.me/?text=${encodeURIComponent(txt)}`; }, 600);\n      } catch (e) { if (e && e.name === "AbortError") return; location.href = `https://wa.me/?text=${encodeURIComponent(txt)}`; }\n    });\n  }\n\n  // nuevo paquete\n  if (D.screen === "paq_new") {\n    let chip = "📦 Amazon", cuando = "Hoy";\n    app.querySelectorAll("#chips button").forEach(b => b.addEventListener("click", () => { app.querySelectorAll("#chips button").forEach(x => x.classList.remove("on")); b.classList.add("on"); chip = b.dataset.c; }));\n    app.querySelectorAll("#cuando button").forEach(b => b.addEventListener("click", () => { app.querySelectorAll("#cuando button").forEach(x => x.classList.remove("on")); b.classList.add("on"); cuando = b.textContent; }));\n    $("#save").addEventListener("click", () => send({type: "paq_new", paq: chip, nombre: $("#nom").value.trim(), cuando, nota: $("#nota").value.trim()}));\n  }\n\n  return () => AC.abort();\n}\n'
RES_UI = st.components.v2.component("residentes_ui", html="<div></div>", css=UI_CSS, js=UI_JS)

# ───── configuración (puedes cambiarla en Secrets) ─────
TZ = ZoneInfo("America/Mexico_City")
try:
    SEC = st.secrets
    _ = len(SEC)
except Exception:
    SEC = {}
TEL_CONTROL = SEC.get("tel_control", "524461292988")       # WhatsApp de control (pánico y paquetes)
TEL_CASETA = SEC.get("tel_caseta", "5554234418")
WA_REPORTE = SEC.get("wa_reporte", "525619955000")
WA_ANIMAL = SEC.get("wa_animal", "525555335533")
WA_TRANSITO = SEC.get("wa_transito", "525543319636")
TEL_PCIVIL = SEC.get("tel_pcivil", "5555160561")
PBI_URL = SEC.get("powerbi_url", "https://app.powerbi.com/view?r=eyJrIjoiYzJiYWEyMzAtYjEyMC00YTQ1LTkzM2ItZTBlNjQ0YzQzMjYwIiwidCI6IjIxMzIxMTkyLWYzNmItNGVmZC05MGY3LWFlOTc2ODExNTNlYyIsImMiOjR9")
SIN_REPORTE = {"123", "123casetar"}  # usuarios que no ven el reporte financiero
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def now():
    return datetime.now(TZ)


def ftxt(d):
    return d.strftime("%d/%m/%Y %H:%M:%S")


@st.cache_resource
def _datos():
    return get_datos(SEC)


try:
    DATOS = _datos()
except Exception as e:
    st.markdown(f"<div style='margin:30px 16px;padding:20px;border-radius:20px;background:#3b0d0d;border:2px solid #ef4444;"
                f"color:#fff;font-family:sans-serif;font-size:16px'><b>⚠️ No se pudo conectar</b><br><br>{e}</div>",
                unsafe_allow_html=True)
    st.stop()


@st.cache_resource
def _ver():
    return {"v": 0}


VER = _ver()


@st.cache_data(ttl=60, show_spinner=False)
def _residentes(v):
    return normaliza_residentes(DATOS.residentes())


@st.cache_data(ttl=120, show_spinner=False)
def _avisos(v):
    return DATOS.avisos()


@st.cache_data(ttl=20, show_spinner=False)
def _tab(t, v):
    return DATOS.load(t)


def bump():
    VER["v"] += 1


def buscar(ident):
    k = clave(ident)
    if not k:
        return None
    r = _residentes(VER["v"])
    m = r[r["id"] == k]
    if m.empty:
        return None
    x = m.iloc[0]
    return dict(id=x["id"], nombre=x["nombre"] or "Vecino", casa=x["casa"], rol=x["rol"],
                pagado="pagado" in x["estatus"].lower() or "corriente" in x["estatus"].lower())


@st.cache_data(ttl=3600, show_spinner=False)
def foto_ver(path):
    url = SEC.get("fotos_script_url")
    if not path:
        return ""
    name = path.split("/")[-1]
    if not url:
        p = f"data/fotos/{name}"
        try:
            return "data:image/jpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()
        except Exception:
            return ""
    try:
        j = requests.post(url, json={"token": SEC.get("fotos_token", ""), "action": "get", "name": name}, timeout=20).json()
        return "data:image/jpeg;base64," + j["data"] if j.get("ok") else ""
    except Exception:
        return ""


def qr_png(texto):
    import qrcode
    img = qrcode.make(texto, box_size=12, border=2)
    b = io.BytesIO()
    img.save(b, format="PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def nuevo_codigo():
    al = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "CCR-" + "".join(random.choice(al) for _ in range(6))


S = st.session_state
S.setdefault("screen", "boot")

# compatibilidad con las ligas ya instaladas (?user=correo)
if "user" not in S and st.query_params.get("user"):
    u = buscar(st.query_params.get("user"))
    if u:
        S.user, S.screen, S.store_cmd = u, "home", {"set": u["id"]}


# ───────────────────────────── acciones ─────────────────────────────
def manejar(a):
    t = a.get("type")
    if t in ("boot", "login"):
        u = buscar(a.get("id"))
        if u:
            S.user, S.screen, S.store_cmd = u, "home", {"set": u["id"]}
            if t == "login":
                S.toast = f"¡Bienvenido, {u['nombre'].split()[0]}! 🏡"
        elif t == "boot":
            S.screen = "login"
        else:
            S.error = "No encontramos ese teléfono o correo. Verifícalo o contacta a la coordinación para habilitar tu acceso."
        return
    if not S.get("user"):
        S.screen = "login"
        return
    U = S.user
    if t == "logout":
        S.pop("user", None)
        S.screen, S.store_cmd = "login", {"clear": True}
        st.query_params.clear()
    elif t == "nav":
        S.screen = a.get("to", "home")
    elif t == "pase_new":
        tipo = a.get("tipo", "hoy")
        vig = "" if tipo == "perm" else (a.get("fecha") or now().date().isoformat())
        vig_d = date.fromisoformat(vig) if vig else None
        cod = nuevo_codigo()
        DATOS.append("Pases", {"Codigo": cod, "Casa": U["casa"], "Autoriza": U["nombre"], "Visita": a.get("visita", ""),
                               "Placas": a.get("placas", "").upper(), "Vehiculo": a.get("vehiculo", ""),
                               "Tipo": "Permanente" if tipo == "perm" else "Día",
                               "Vigencia": vig_d.strftime("%d/%m/%Y") if vig_d else "", "Estado": "Activo",
                               "Creado": ftxt(now())})
        bump()
        S.pase, S.screen = cod, "pase_ok"
    elif t == "ver_pase":
        S.pase, S.screen = a.get("id"), "pase_ok"
    elif t == "pase_off":
        DATOS.update("Pases", "Codigo", a.get("id"), {"Estado": "Desactivado"})
        bump()
        S.toast, S.screen = "Pase desactivado", "pases"
    elif t == "paq_new":
        DATOS.append("Paquetes", {"ID": uuid.uuid4().hex[:8], "Casa": U["casa"], "Residente": U["nombre"],
                                  "Paqueteria": a.get("paq", "📦 Paquete"), "A nombre de": a.get("nombre", ""),
                                  "Esperado": a.get("cuando", "Hoy"), "Nota": a.get("nota", ""), "Estado": "Esperado"})
        bump()
        S.screen, S.toast = "paq", "📦 Listo, caseta ya lo tiene en su lista"
    elif t == "panic":
        try:
            DATOS.alerta({"ID": uuid.uuid4().hex[:8], "Tipo de Alerta": "🚨 Pánico", "Quien Reporta": f"{U['nombre']} · {U['casa']}",
                          "Fecha y Hora": ftxt(now()), "Ubicación": a.get("loc", "")})
        except Exception as e:
            print("No se registró la alerta:", e)
    elif t == "refresh":
        bump()
        S.toast = "Actualizado ✓"


# revalidar: si cambió su estatus o ya no existe
if S.get("user"):
    u = buscar(S.user["id"])
    if not u:
        S.pop("user", None)
        S.screen, S.store_cmd = "login", {"clear": True}
    else:
        S.user = u

# ───────────────────────────── datos de pantalla ─────────────────────────────
n = now()
P = dict(screen=S.screen, store=S.pop("store_cmd", None), toast=S.pop("toast", None), error=S.pop("error", None),
         tel=dict(control=TEL_CONTROL, caseta=TEL_CASETA, reporte=WA_REPORTE, animal=WA_ANIMAL,
                  transito=WA_TRANSITO, pcivil=TEL_PCIVIL), modo=DATOS.nombre)
if S.get("user"):
    U = S.user
    if not U["pagado"]:
        P["screen"] = "moroso"
    saludo = "Buenos días" if n.hour < 12 else "Buenas tardes" if n.hour < 19 else "Buenas noches"
    try:
        pas = _tab("Pases", VER["v"])
        paq = _tab("Paquetes", VER["v"])
    except Exception as e:
        st.error(f"No pude leer la Bitácora: {e}")
        st.stop()
    hoy = n.date()

    def vigente(r):
        if str(r["Estado"]).strip().lower() != "activo":
            return False
        if str(r["Tipo"]).lower().startswith("perm"):
            return True
        v = pd.to_datetime(r["Vigencia"], dayfirst=True, errors="coerce")
        return pd.isna(v) or v.date() >= hoy

    mis = pas[(pas["Casa"].astype(str).str.strip() == U["casa"])]
    mis = mis[mis.apply(vigente, axis=1)] if not mis.empty else mis
    pases = [dict(id=r["Codigo"], visita=r["Visita"], placas=r["Placas"], vehiculo=r["Vehiculo"],
                  tipo=r["Tipo"], vig=("Permanente" if str(r["Tipo"]).lower().startswith("perm") else
                                       ("Hoy" if r["Vigencia"] == hoy.strftime("%d/%m/%Y") else f"Válido {r['Vigencia']}")))
             for _, r in mis.iloc[::-1].iterrows()]
    mp = paq[paq["Casa"].astype(str).str.strip() == U["casa"]].iloc[::-1]
    paqs = []
    for _, r in mp.iterrows():
        est = str(r["Estado"]).strip().lower()
        if est == "entregado" and len([p for p in paqs if p["estado"] == "entregado"]) >= 5:
            continue
        ic, nom = (r["Paqueteria"].split(" ", 1) if r["Paqueteria"] and not r["Paqueteria"][0].isalnum()
                   else ("📦", r["Paqueteria"] or "Paquete"))
        ll = pd.to_datetime(r["Llego"], dayfirst=True, errors="coerce")
        en = pd.to_datetime(r["Entregado"], dayfirst=True, errors="coerce")
        paqs.append(dict(id=r["ID"], paq=nom, icon=ic, estado=est, nombre=r["A nombre de"] or r["Residente"],
                         esperado=r["Esperado"], nota=r["Nota"],
                         llego=ll.strftime("%d/%m %H:%M") if pd.notna(ll) else "",
                         entregado=en.strftime("%d/%m %H:%M") if pd.notna(en) else "",
                         foto=foto_ver(r["Foto"]) if est == "en caseta" and r["Foto"] else ""))
    orden = {"en caseta": 0, "esperado": 1, "entregado": 2}
    paqs.sort(key=lambda p: orden.get(p["estado"], 3))
    pase_ok = None
    if S.screen == "pase_ok" and S.get("pase"):
        r = pas[pas["Codigo"] == S.pase]
        if not r.empty:
            r = r.iloc[-1]
            perm = str(r["Tipo"]).lower().startswith("perm")
            pase_ok = dict(id=r["Codigo"], visita=r["Visita"], placas=r["Placas"], vehiculo=r["Vehiculo"],
                           casa=r["Casa"], autoriza=r["Autoriza"], qr=qr_png(r["Codigo"]),
                           vig="Permanente" if perm else (f"Hoy · hasta 23:59" if r["Vigencia"] == hoy.strftime("%d/%m/%Y")
                                                          else f"{r['Vigencia']} · hasta 23:59"))
        else:
            P["screen"] = "pases"
    P.update(
        user=dict(nombre=U["nombre"], primer=U["nombre"].split()[0] if U["nombre"] else "Vecino", casa=U["casa"],
                  ini="".join(w[0] for w in U["nombre"].split()[:2]).upper() or "🏡", pagado=U["pagado"]),
        saludo=saludo, fecha=f"{DIAS[n.weekday()].capitalize()} {n.day} {MESES[n.month - 1]}",
        avisos=_avisos(VER["v"]), pases=pases, paqs=paqs, pase=pase_ok, hoyiso=hoy.isoformat(),
        stats=dict(caseta=sum(p["estado"] == "en caseta" for p in paqs), camino=sum(p["estado"] == "esperado" for p in paqs),
                   pases=len(pases)),
        finanzas=U["id"] not in SIN_REPORTE, pbi=PBI_URL,
    )

res = RES_UI(key="ui", data=P, on_action_change=lambda: None)
act = getattr(res, "action", None)
if act and act.get("n") != S.get("_last_n"):
    S._last_n = act.get("n")
    try:
        manejar(act)
    except Exception as e:
        import traceback
        traceback.print_exc()
        S.toast = f"⚠️ No se pudo guardar: {e}"[:160]
    st.rerun()
