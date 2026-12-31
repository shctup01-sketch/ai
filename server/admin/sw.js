/* The control room on a phone's home screen: nothing is kept (every page and figure comes from the server each time). Only when the line is down a page of its own says so. */
const PAGE = `<!DOCTYPE html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>드라엔 운영실</title>
<body style="margin:0;min-height:100vh;display:grid;place-items:center;background:#1a1a19;color:#f2f2ef;font:17px/1.6 system-ui,sans-serif;word-break:keep-all"><div style="padding:24px;text-align:center"><h1 style="font-size:22px">연결되지 않았어요</h1><p>인터넷이 끊겼거나 서버가 다시 켜지는 중이에요.<br>잠시 뒤에 다시 열어 주세요.</p><p><a href="/admin/" style="display:inline-block;padding:12px 24px;border:2px solid #f2f2ef;border-radius:10px;color:inherit;text-decoration:none;font-weight:700">다시 열기</a></p></div></body></html>`;
addEventListener('install', () => skipWaiting());
addEventListener('activate', e => e.waitUntil(clients.claim()));
addEventListener('fetch', e => { if (e.request.mode !== 'navigate' || new URL(e.request.url).pathname !== '/admin/') return;
  e.respondWith(fetch(e.request).catch(() => new Response(PAGE, { headers: { 'content-type': 'text/html; charset=utf-8' } }))); });
