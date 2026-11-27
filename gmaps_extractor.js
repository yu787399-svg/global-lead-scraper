// GMaps feed extractor — FULL phone number support (Russian +7 XXX XXX-XX-XX)
// Uses var (not let/const) for browser_use compatibility
(function () {
  var f = document.querySelector('[role="feed"]');
  if (!f) return JSON.stringify({ error: 'no feed' });
  var r = [], s = new Set();
  for (var i = 0; i < f.children.length; i++) {
    var el = f.children[i];
    var t = (el.innerText || '').trim();
    if (t.length < 30 || t.length > 2000) continue;
    var n = (t.split('\n')[0] || '').trim();
    if (n.length < 3 || n.length > 100) continue;
    var k = n.toLowerCase().substring(0, 40);
    if (s.has(k)) continue; s.add(k);
    // image
    var img = '';
    var imgs = el.querySelectorAll('img');
    for (var j = 0; j < imgs.length; j++) {
      var src = imgs[j].src || '';
      if (src && src.indexOf('http') === 0 && src.indexOf('googleusercontent.com/map') < 0 && src.length > 50) { img = src; break; }
    }
    // rating + reviews
    var rm = t.match(/(\d\.\d)[\s]*[\(（]\s*([\d,]+)\s*[\)）]/);
    var rate = '', rev = '';
    if (rm) { rate = rm[1]; rev = rm[2].replace(/,/g, ''); }
    // phone — Russian full format FIRST: +7 XXX XXX-XX-XX (11 digits)
    var ph = '';
    var pm = t.match(/[\+]?7[\s\.\-\(\)]*\d{3}[\s\.\-\(\)]*\d{3}[\s\.\-\(\)]*\d{2}[\s\.\-\(\)]*\d{2}/);
    if (pm) { var pd = pm[0].replace(/[^\d]/g, ''); if (pd.length >= 11) ph = pm[0].trim(); }
    if (!ph) {
      // fallback for other country formats (10+ digits)
      var pm2 = t.match(/[\+]?\d{1,3}[\s\.\-\)]?\(?\d{1,5}\)?[\s\.\-]?\d{1,5}[\s\.\-]?\d{1,9}/);
      if (pm2) { var pd2 = pm2[0].replace(/[^\d]/g, ''); if (pd2.length >= 10) ph = pm2[0].trim(); }
    }
    r.push({
      company: n.replace(/[\s]*[\(（].*$/, '').trim().substring(0, 120),
      phone: ph, image_url: img, rating: rate, reviews: rev
    });
  }
  return JSON.stringify({ count: r.length, results: r });
})()
