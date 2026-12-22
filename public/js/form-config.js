/*
 * フォーム送信の設定
 * ------------------------------------------------------------
 * お問い合わせ・応募フォームの内容は、Cloudflare のメール送信機能（src/worker.js）で
 * daishinkogyo.warabi@gmail.com に届きます。外部のフォームサービスは使っていません。
 */
window.FORM_CONFIG = {
  endpoint: "/api/contact"
};
