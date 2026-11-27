// 增强版提取JS v2 - 补充分类规则 + 排除无关商家
// 完整复制执行，不要修改任何内容

var feed = document.querySelector('[role="feed"]');
var out = '';
var seen = new Set();
var count = 0;

// 排除关键词：遇到这些词的卡片直接跳过不采集（明显非EV/储能相关）
var EXCLUDE_WORDS = [
  'supermarket','grocery','bakery','restaurant','cafe','coffee','bar','pub',
  'furniture','clothing','apparel','shoes','jewelry','cosmetics','pharmacy','drug',
  'bookstore','library','school','university','college','hospital','clinic','dentist',
  'bank','atm','insurance','real estate','travel agency','hotel','motel','hostel',
  'gym','fitness','spa','salon','barber','tattoo','music','instrument','record',
  'toy','game','video','movie','cinema','theater','art','gallery','museum',
  'pet','vet','florist','garden','laundry','dry clean','tailor','shoe repair',
  'key','locksmith','notary','lawyer','accountant','consultant','engineer office',
  'church','mosque','temple','cemetery','parking','park','playground','stadium',
  'airport','train station','bus stop','taxi','gas station','car wash',
  'hardware','paint','plumbing','heating','roofing','flooring','carpet',
  'cleaning','moving','storage unit','self storage','warehouse rent',
  'digital','electronics store','computer','phone shop','mobile shop',
  'mall','plaza','centre','market','supermarket','hypermarket','department store'
];

// 相关关键词白名单：只有包含这些词的卡片才采集
var INCLUDE_WORDS = [
  'bike','bicycle','ebike','e-bike','electric bike','electric bicycle',
  'scooter','electric scooter','e-scooter','escooter',
  'motorcycle','electric motorcycle','e-motorcycle','emotorcycle',
  'moped','electric moped','atv','quad','go-kart','gokart',
  'vehicle','electric vehicle','ev ','ev charging','charging station','charger',
  'battery','battery store','battery manufacturer','battery dealer',
  'solar','solar panel','solar energy','solar power','photovoltaic','pv ',
  'energy storage','energiespeicher','inverter','lithium','lifepo4',
  'wholesale','distributor','importer','supplier','dealer','shop','store',
  'rental','repair','service','workshop','manufacturer','factory','brand',
  'ride','rent','hire','conversion','custom','retrofit',
  'fahrrad','velo','bicicleta','biciclette','cykel','polkupyörä','rower',
  'motorbike','moto','scooter elettrico','trottinette','trottinette electrique',
  'elektrofahrrad','elektromotorrad','elektroscooter','e-bike',
  'электросамокат','электровелосипед','электромотоцикл',
  '电动','电单车','电摩','电动自行车','电动摩托','电动滑板','充电','电池','储能','太阳能'
];

function hasAny(text, words) {
  for (var i = 0; i < words.length; i++) {
    if (text.indexOf(words[i]) >= 0) return true;
  }
  return false;
}

if (feed) {
  var items = feed.querySelectorAll('a[href*="/place/"]');
  for (var i = 0; i < items.length && count < 200; i++) {
    var a = items[i];
    var name = (a.getAttribute('aria-label') || a.innerText || '').trim();
    if (!name) continue;
    var key = name.substring(0, 40).toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);

    var card = a.closest('article') || a.parentElement || a;
    var text = (card.innerText || '').replace(/\n+/g, ' | ').trim();
    var lower = text.toLowerCase();

    // 排除规则：明显无关的商家直接跳过
    if (hasAny(lower, EXCLUDE_WORDS) && !hasAny(lower, ['bike','scooter','motorcycle','ev ','battery','solar','charging','electric vehicle','ebike','e-bike'])) {
      continue;
    }
    // 白名单过滤：必须包含至少一个相关词
    if (!hasAny(lower, INCLUDE_WORDS) && !hasAny(name.toLowerCase(), INCLUDE_WORDS)) {
      continue;
    }

    var phone = '';
    var pm = text.match(/(?:\+?\d[\d\s\.\-\(\)]{6,}\d)/);
    if (pm) {
      var pd = pm[0].replace(/[^\d+]/g,'');
      if (pd.length >= 7 && pd.length <= 15) phone = pm[0].trim();
    }

    // 增强分类规则
    var cat = '综合';
    if (lower.indexOf('battery') >= 0 || lower.indexOf('storage') >= 0 || lower.indexOf('solar') >= 0 ||
        lower.indexOf('lithium') >= 0 || lower.indexOf('photovoltaic') >= 0 || lower.indexOf('inverter') >= 0 ||
        lower.indexOf('charger') >= 0 || lower.indexOf('charging') >= 0 || lower.indexOf('能量') >= 0 ||
        lower.indexOf('电池') >= 0 || lower.indexOf('储能') >= 0 || lower.indexOf('太阳能') >= 0) {
      cat = '储能/太阳能';
    } else if (lower.indexOf('wholesale') >= 0 || lower.indexOf('distributor') >= 0 ||
               lower.indexOf('importer') >= 0 || lower.indexOf('supplier') >= 0 ||
               lower.indexOf('grosshandel') >= 0 || lower.indexOf('mayorista') >= 0 ||
               lower.indexOf('grossiste') >= 0 || lower.indexOf('批发') >= 0 || lower.indexOf('分销') >= 0) {
      cat = '批发/分销';
    } else if (lower.indexOf('scooter') >= 0 || lower.indexOf('escooter') >= 0 || lower.indexOf('e-scooter') >= 0) {
      cat = '电动滑板车';
    } else if (lower.indexOf('motorcycle') >= 0 || lower.indexOf('moto') >= 0 || lower.indexOf('motorbike') >= 0 ||
               lower.indexOf('moped') >= 0 || lower.indexOf('电动摩托') >= 0) {
      cat = '电动车/摩托';
    } else if (lower.indexOf('bike') >= 0 || lower.indexOf('bicycle') >= 0 || lower.indexOf('ebike') >= 0 ||
               lower.indexOf('e-bike') >= 0 || lower.indexOf('fahrrad') >= 0 || lower.indexOf('velo') >= 0 ||
               lower.indexOf('bicicleta') >= 0 || lower.indexOf('biciclette') >= 0 || lower.indexOf('电动自行车') >= 0 ||
               lower.indexOf('电单车') >= 0) {
      cat = '电动自行车';
    } else if (lower.indexOf('vehicle') >= 0 || lower.indexOf('electric vehicle') >= 0 || lower.indexOf('ev ') >= 0 ||
               lower.indexOf('auto') >= 0 || lower.indexOf('car') >= 0 || lower.indexOf('电动车') >= 0) {
      cat = '电动车';
    }

    var rating = '';
    var rm = text.match(/(\d\.\d)\s*\(?(\d+)\)?/);
    if (rm) rating = rm[1];
    var reviews = '';
    if (rm) reviews = rm[2];

    var addr = '';
    var lines = (card.innerText || '').split('\n').filter(function(l) { return l.trim(); });
    for (var li = 0; li < lines.length; li++) {
      var ll = lines[li].toLowerCase();
      if (ll.indexOf('·') >= 0 || ll.indexOf('ave') >= 0 || ll.indexOf('st ') >= 0 ||
          (/d/.test(ll) && ll.length > 8)) {
        if (lines[li].length < 120 && lines[li].length > 5) {
          addr = lines[li].trim();
          break;
        }
      }
    }

    name = name.replace(/\s*[\(（].*$/, '').trim().substring(0, 150);
    out += [name, phone, cat, addr, rating, reviews].join('|') + '\n';
    count++;
  }
}
return out;
