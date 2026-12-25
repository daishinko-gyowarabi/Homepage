// ホームページの裏側の処理
// - /api/contact : お問い合わせフォームの内容を、Cloudflare のメール送信機能で daishinkogyo.warabi@gmail.com に届ける
// - それ以外      : public/ のページをそのまま返す
import { EmailMessage } from 'cloudflare:email';

const TO = 'daishinkogyo.warabi@gmail.com';
const FROM = 'form@daishinkogyo-warabi.com';

function b64(str) {
  const bytes = new TextEncoder().encode(str);
  let bin = '';
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}
const hdr = s => '=?UTF-8?B?' + b64(s) + '?=';
const clean = (v, max) => String(v ?? '').replace(/\r\n?/g, '\n').slice(0, max).trim();
const json = (obj, status = 200) => new Response(JSON.stringify(obj), { status, headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' } });

async function handleContact(request, env) {
  if (request.method !== 'POST') return json({ success: false, message: 'method' }, 405);
  let data;
  try { data = await request.json(); } catch { return json({ success: false, message: 'bad request' }, 400); }
  if (data.botcheck) return json({ success: true }); // ロボット対策（人には見えない欄に入力があれば送らない）
  const kind = data.kind === 'recruit' ? 'recruit' : 'contact';
  const rows = Array.isArray(data.fields) ? data.fields.slice(0, 30) : [];
  const lines = rows.map(r => [clean(r && r[0], 60).replace(/\n/g, ' '), clean(r && r[1], 5000)]).filter(r => r[0]);
  if (!lines.some(r => r[1])) return json({ success: false, message: 'empty' }, 400);
  const mail = (lines.find(r => /メール/.test(r[0])) || [])[1] || '';
  const replyTo = /^[^\s@<>"'\r\n]+@[^\s@<>"'\r\n]+\.[^\s@<>"'\r\n]+$/.test(mail) ? mail : '';
  const name = ((lines.find(r => /お名前/.test(r[0])) || [])[1] || '').replace(/\n/g, ' ');
  const subject = (kind === 'recruit' ? '【ホームページ】採用の応募がありました' : '【ホームページ】お問い合わせがありました') + (name ? `（${name.slice(0, 30)} 様）` : '');
  const now = new Date();
  const jst = new Date(now.getTime() + 9 * 3600e3).toISOString().replace('T', ' ').slice(0, 16);
  const body = [
    `ホームページのフォームから${kind === 'recruit' ? '応募' : 'お問い合わせ'}が届きました。`,
    replyTo ? 'このメールに「返信」すると、お客様のメールアドレス宛てに返信できます。' : '',
    '',
    ...lines.map(([k, v]) => `■ ${k}\n${v || '（未入力）'}\n`),
    `受付日時：${jst}（日本時間）`,
  ].join('\n');
  const raw = [
    `From: ${hdr('大伸工業 ホームページ')} <${FROM}>`,
    `To: <${TO}>`,
    replyTo ? `Reply-To: <${replyTo}>` : null,
    `Subject: ${hdr(subject)}`,
    `Date: ${now.toUTCString().replace('GMT', '+0000')}`,
    `Message-ID: <${crypto.randomUUID()}@daishinkogyo-warabi.com>`,
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: base64',
    '',
    b64(body).replace(/.{76}/g, '$&\r\n'),
  ].filter(l => l !== null).join('\r\n');
  try {
    await env.MAIL.send(new EmailMessage(FROM, TO, raw));
  } catch (e) {
    console.error('send failed', e && e.message);
    return json({ success: false, message: 'send failed' }, 502);
  }
  return json({ success: true });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    // www 付きで来たら、www なしのアドレスへ自動で案内する（Googleが同じページを2つと数えないように）
    if (url.hostname === 'www.daishinkogyo-warabi.com') {
      url.hostname = 'daishinkogyo-warabi.com';
      url.protocol = 'https:';
      return Response.redirect(url.toString(), 301);
    }
    if (url.pathname === '/api/contact') return handleContact(request, env);
    return env.ASSETS.fetch(request);
  },
};
