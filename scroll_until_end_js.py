"""Scroll UNTIL END JS + Deep Extract JS — 滚到底为止"""

# === 方案 A：先在 browser_use 里执行滚动（不用 JS，直接让 agent scroll 多次）===
# 这样可以等待每次 scroll 后的内容加载

# === 方案 B：用 JS 滚到底（检测 scrollTop 不再变化）===
SCROLL_UNTIL_END_JS = """
var f=document.querySelector('[role="feed"]');
if(f){
  var lastTop = -1;
  var stableCount = 0;
  for(var i=0;i<30;i++){
    f.scrollTop = f.scrollHeight;
    if(f.scrollTop === lastTop){
      stableCount++;
      if(stableCount >= 3) break;  // 连续 3 次到底 = 真到底了
    } else {
      stableCount = 0;
    }
    lastTop = f.scrollTop;
  }
}
return 'SCROLLED_TO_BOTTOM: ' + (f ? f.querySelectorAll('a[href*="/place/"]').length : 0) + ' items';
"""

# === Extract ALL entries（不限制数量）===
EXTRACT_ALL_JS = """
var feed=document.querySelector('[role="feed"]');
var out='';
var seen=new Set();
if(feed){
  var items=feed.querySelectorAll('a[href*="/place/"]');
  for(var i=0;i<items.length;i++){
    var a=items[i];
    var name=(a.getAttribute('aria-label')||a.innerText||'').trim();
    if(!name||name.length<2) continue;
    var key=name.substring(0,40);
    if(seen.has(key)) continue;
    seen.add(key);
    var parent=a.closest('article')||a.parentElement||a;
    var text=(parent.innerText||'').trim();
    var phone='';
    var pm=text.match(/[\\+]?\\d{1,3}[\\s\\.\\-\\(\\)]*\\d{1,4}[\\s\\.\\-\\(\\)]*\\d{2,4}[\\s\\.\\-\\(\\)]*\\d{2,4}[\\s\\.\\-\\(\\)]*\\d{2,4}/);
    if(!pm) pm=text.match(/\\+?82[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?81[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?66[\\s\\.\\-]?\\d{1,2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?44[\\s\\.\\-]?\\d{2,4}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?49[\\s\\.\\-]?\\d{2,4}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?33[\\s\\.\\-]?\\d[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{2}/);
    if(!pm) pm=text.match(/\\+?34[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3}[\\s\\.\\-]?\\d{3}/);
    if(!pm) pm=text.match(/\\+?39[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?48[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3}[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{2}/);
    if(!pm) pm=text.match(/\\+?1[\\s\\.\\-]?\\(?\\d{3}\\)?[\\s\\.\\-]?\\d{3}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?55[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{4,5}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?52[\\s\\.\\-]?\\d{2,3}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?971[\\s\\.\\-]?\\d[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?20[\\s\\.\\-]?\\d{1,2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?91[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{4,5}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?61[\\s\\.\\-]?\\d{1,2}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?27[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?84[\\s\\.\\-]?\\d{1,3}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?62[\\s\\.\\-]?\\d{2,3}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{3,4}/);
    if(!pm) pm=text.match(/\\+?7[\\s\\.\\-]?\\d{2,4}[\\s\\.\\-]?\\d{3,4}[\\s\\.\\-]?\\d{4}/);
    if(!pm) pm=text.match(/\\+?380[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{3}[\\s\\.\\-]?\\d{2}[\\s\\.\\-]?\\d{2}/);
    if(!pm) pm=text.match(/0\\d[\\s\\.\\-]*\\d{2,4}[\\s\\.\\-]*\\d{3,4}[\\s\\.\\-]*\\d{3,4}/);
    
    if(pm){
      var digits=pm[0].replace(/[^\\d+]/g,'');
      if(digits.length>=5 && digits.length<=15) phone=pm[0].trim();
    }
    
    var cat='electric_bike';
    var lname=name.toLowerCase();
    if(lname.indexOf('moto')>=0||lname.indexOf('motorcycle')>=0||lname.indexOf('dealer')>=0||lname.indexOf('bike')>=0||lname.indexOf('biker')>=0) cat='offroad_motorcycle';
    if(lname.indexOf('moto')>=0&&lname.indexOf('elect')>=0) cat='electric_motorcycle';
    if(lname.indexOf('electric')>=0&&lname.indexOf('bike')>=0) cat='electric_bike';
    if(lname.indexOf('scooter')>=0&&lname.indexOf('elect')>=0) cat='electric_motorcycle';
    
    out+=name.replace(/[\\s]*[\\(（].*$/,'').trim().substring(0,150)+'|'+phone+'|'+cat+'\\n';
  }
}
return 'COUNT:'+seen.size+'\\n'+out;
"""

print("SCROLL_UNTIL_END_JS:")
print(SCROLL_UNTIL_END_JS)
print("\nEXTRACT_ALL_JS (country-aware phone regex):")
print(EXTRACT_ALL_JS[:200] + "...")
print("\n改进要点:")
print("  1. 滚动 30 次，连续 3 次到底才停")
print("  2. Extract 所有可见条目（不限制数量）")
print("  3. 国家码感知的 phone regex（22 种格式）")
print("  4. Category 更精准的判定")
