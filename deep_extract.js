// ============================================================
// Google Maps 深度滚动 + 提取脚本
// 用法: 在浏览器控制台分两步执行
//   1. DEEP_SCROLL_JS — 滚动加载更多结果
//   2. DEEP_EXTRACT_JS — 提取所有可见店铺卡片
// 返回: 每行 "公司名|电话|类别|地址|评分|评论数"
// ============================================================

// === 第一步: 深度滚动 (30次到底, 触发懒加载) ===
DEEP_SCROLL_JS = `
var f = document.querySelector('[role="feed"]') || document.querySelector('#searchbox');
if (f) {
  for (var i = 0; i < 30; i++) {
    f.scrollTop = f.scrollHeight;
  }
  return 'SCROLLED_30X height=' + f.scrollHeight;
} else {
  // 可能在 place 详情页, 直接返回
  return 'NO_FEED_ON_PLACE_PAGE';
}
`;

// === 第二步: 提取所有卡片 (无 60 条上限, 最多 200) ===
DEEP_EXTRACT_JS = `
var feed = document.querySelector('[role="feed"]');
var out = '';
var seen = new Set();
var count = 0;

if (feed) {
  // Maps 列表卡片: a[href*="/place/"] 或 article
  var items = feed.querySelectorAll('a[href*="/place/"]');
  for (var i = 0; i < items.length && count < 200; i++) {
    var a = items[i];
    var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
    if (!name) continue;
    // 去重键: 名字前40字符
    var key = name.substring(0, 40).toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);

    // 找父容器拿完整文本
    var card = a.closest('article') || a.parentElement || a;
    var text = (card.innerText || '').replace(/\\n+/g, ' | ').trim();

    // 电话提取 (多模式)
    var phone = '';
    var pm = text.match(/(?:\\+?\\d[\\d\\s\\.\\-\\(\\)]{6,}\\d)/);
    if (pm) {
      var pd = pm[0].replace(/[^\\d+]/g, '');
      if (pd.length >= 7 && pd.length <= 15) phone = pm[0].trim();
    }
    if (!phone) {
      pm = text.match(/0\\d{1,4}[\\s\\.\\-]?\\d{2,4}[\\s\\.\\-]?\\d{2,4}[\\s\\.\\-]?\\d{2,4}/);
      if (pm) phone = pm[0].trim();
    }

    // 类别: 从文本中匹配关键词
    var cat = '';
    var lower = text.toLowerCase();
    if (lower.indexOf('battery') >= 0 || lower.indexOf('储能') >= 0 || lower.indexOf('storage') >= 0 || lower.indexOf('solar') >= 0 || lower.indexOf('光伏') >= 0 || lower.indexOf('lithium') >= 0) cat = '储能/太阳能';
    else if (lower.indexOf('wholesale') >= 0 || lower.indexOf('distributor') >= 0 || lower.indexOf('importer') >= 0 || lower.indexOf('批发') >= 0 || lower.indexOf('grossiste') >= 0 || lower.indexOf('mayorista') >= 0) cat = '批发/分销';
    else if (lower.indexOf('motorcycle') >= 0 || lower.indexOf('moto') >= 0) cat = '电动车/摩托';
    else if (lower.indexOf('scooter') >= 0) cat = '电动滑板车';
    else if (lower.indexOf('bike') >= 0 || lower.indexOf('bicycle') >= 0 || lower.indexOf('ebike') >= 0) cat = '电动自行车';
    else if (lower.indexOf('vehicle') >= 0 || lower.indexOf('car') >= 0 || lower.indexOf('EV') >= 0) cat = '电动车';
    else cat = '综合';

    // 评分
    var rating = '';
    var rm = text.match(/(\\d\\.\\d)\\s*\\(?(\\d+)\\)?/);
    if (rm) { rating = rm[1]; }

    // 评论数
    var reviews = '';
    if (rm) { reviews = rm[2]; }

    // 地址: 取文本中第二行/包含街道信息
    var addr = '';
    var lines = (card.innerText || '').split('\\n').filter(function(l){ return l.trim(); });
    for (var li = 0; li < lines.length; li++) {
      var ll = lines[li].toLowerCase();
      if (ll.indexOf('·') >= 0 || ll.indexOf('street') >= 0 || ll.indexOf('ave') >= 0 || ll.indexOf('rd') >= 0 || ll.indexOf('blvd') >= 0 || /\\d/.test(ll) && ll.length > 8) {
        if (lines[li].length < 120 && lines[li].length > 5) { addr = lines[li].trim(); break; }
      }
    }

    // 清理公司名 (去掉括号补充和评分数字)
    name = name.replace(/\\s*[\\(（].*$/,'').trim().substring(0, 150);

    out += [name, phone, cat, addr, rating, reviews].join('|') + '\\n';
    count++;
  }
}
return out;
`;

// === Place 详情页提取 (备用: 单店信息) ===
PLACE_EXTRACT_JS = `
var out = '';
var name = '';
var phone = '';
var addr = '';
var website = '';
var rating = '';
var reviews = '';

// 名称
var h1 = document.querySelector('h1');
if (h1) name = h1.innerText.trim();

// 电话 / 地址 / 网站 从按钮 aria-label 抓
var btns = document.querySelectorAll('button');
for (var i = 0; i < btns.length; i++) {
  var al = btns[i].getAttribute('aria-label') || '';
  if (al.toLowerCase().indexOf('phone') >= 0 || al.indexOf('电话') >= 0) {
    var pm = al.match(/(?:\\+?\\d[\\d\\s\\.\\-\\(\\)]{6,}\\d)/);
    if (pm) phone = pm[0].trim();
  }
  if (al.toLowerCase().indexOf('website') >= 0 || al.indexOf('网站') >= 0) {
    website = al.replace(/website|网站/gi, '').trim();
  }
}

// 地址
var addrEl = document.querySelector('[data-item-id="address"]');
if (addrEl) addr = addrEl.innerText.trim();

// 评分
var ratingEl = document.querySelector('[role="img"][aria-label*="stars"]');
if (ratingEl) {
  var ral = ratingEl.getAttribute('aria-label') || '';
  var rm = ral.match(/(\\d\\.\\d)/);
  if (rm) rating = rm[1];
}

out = [name, phone, addr, website, rating, reviews].join('|');
return out;
`;
