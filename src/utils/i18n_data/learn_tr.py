"""VenvStudio — Learn, Turkish (Learn multi-language, phase 2).

An overlay on the English LEARN_CATEGORIES in src/gui/learn_content.py, not a
copy of it. Keys that are missing here fall back to English field by field,
so this file can grow a category at a time without the Learn page ever
showing a gap.

Conventions, so later languages match:
  * Inline code in backticks is NEVER translated. `pip install x` is a
    command the reader will type; a translated identifier is a broken one.
  * Package, library and tool names stay as they are (NumPy, pandas, uv).
  * Markdown (**bold**, *italic*, bullets, numbering) is preserved exactly.
  * Established Turkish computing terms are used where they exist
    (sanal ortam, bağımlılık, sözlük, demet), and the English term is given
    in brackets the first time a reader is likely to meet it in the wild.
  * `snippet`, `links`, `packages` and `diagram` are not translated at all --
    see the note above _LEARN_TRANSLATIONS in learn_content.py.
"""

LEARN_TEXT = {

# ══════════════════════════════════════════════════════════════════════════
# quickstart
# ══════════════════════════════════════════════════════════════════════════
"quickstart.title": "Hızlı Başlangıç",
"quickstart.desc": "VenvStudio ile dakikalar içinde çalışır hale gelin",

"quickstart.topic0.title": "Sanal Ortam Nedir?",
"quickstart.topic0.body": (
    "**Sanal ortam** (virtual environment), yalıtılmış bir Python "
    "kurulumudur. Her proje kendi paketlerine sahip olur — çatışma yok, "
    "karışıklık yok.\n"
    "\n"
    "Her proje için *ayrı bir oda* gibi düşünün:\n"
    "• A odasında eski bir proje için `numpy 1.x` var\n"
    "• B odasında yeni bir proje için `numpy 2.x` var\n"
    "İkisi de huzur içinde bir arada yaşar."
),
"quickstart.topic0.tip": (
    "**Her proje için bir sanal ortam** kullanın. Paketleri asla `sudo pip` "
    "ile sistem geneline kurmayın — bu, sistem Python'unu bozabilir."
),

"quickstart.topic1.title": "pip ve PyPI Temelleri",
"quickstart.topic1.body": (
    "**pip**, Python'un paket yöneticisidir. **PyPI** (Python Package Index) "
    "anında kurabileceğiniz **500.000'den fazla** paketi barındırır.\n"
    "\n"
    "Alışılmış akış:\n"
    "1. PyPI'da bir paket bulun (ya da aratın)\n"
    "2. `pip install packagename` çalıştırın\n"
    "3. Python kodunuzda `import packagename` yazın"
),
"quickstart.topic1.note": (
    "pip, Python 3.4 ve sonrasıyla **hazır gelir**. Ayrıca kurmanız gerekmez."
),

"quickstart.topic2.title": "requirements.txt ve Sürüm Sabitleme",
"quickstart.topic2.body": (
    "`requirements.txt` dosyası projenizin ihtiyaç duyduğu tüm paketleri "
    "listeler. **Takım arkadaşlarınızla paylaşın** ki herkeste aynı kurulum "
    "olsun.\n"
    "\n"
    "**Sürüm operatörleri** güncelleme esnekliğini denetlemenizi sağlar:"
),
"quickstart.topic2.warning": (
    "**Kirli bir ortamdan** (deneme amaçlı paketlerin kaldığı bir ortamdan) "
    "alınan `requirements.txt` dosyasını asla depoya işlemeyin. Doğru "
    "bağımlılık çözümlemesi yapılmış temiz kilit dosyaları için `pip-tools` "
    "ya da `uv pip compile` kullanın."
),

"quickstart.topic3.title": "Python Proje Düzeni",
"quickstart.topic3.body": (
    "Temiz bir klasör yapısı ileride başınızı ağrıtmaktan kurtarır. "
    "Aşağıdaki düzen, modern Python paketleri için fiili standarttır."
),

"quickstart.topic4.title": "Sanal Ortamlar — venv, uv ve conda",
"quickstart.topic4.body": (
    "Python'da sanal ortam oluşturmanın üç ana yolu vardır. venv Python ile "
    "birlikte gelir ve güvenilirdir. uv 10-100 kat daha hızlıdır ve "
    "paketleri de yönetir. conda ise Python dışı bağımlılıkları da (C "
    "kütüphaneleri, CUDA) yönetir. Çoğu proje için doğru seçim venv ya da "
    "uv'dir."
),
"quickstart.topic4.tip": (
    "Kısa karşılaştırma:\n"
    "  venv    yerleşik, kurulum gerektirmez\n"
    "          python -m venv .venv\n"
    "\n"
    "  uv      en hızlısı, modern, pip+venv yerine geçer\n"
    "          uv venv && uv pip install X\n"
    "\n"
    "  conda   C bağımlılığı olan bilimsel/ML işleri için\n"
    "          conda create -n myenv python=3.12"
),

"quickstart.topic5.title": "VenvStudio CLI — Ortamları Terminalden Yönetin",
"quickstart.topic5.body": (
    "VenvStudio yalnızca bir arayüz değildir — temel işlemler arayüzsüz da "
    "çalışır; SSH üzerinden, betiklerde ya da tek bir işi hızlıca halletmek "
    "istediğinizde işinize yarar. pip ile kurduğunuzda aynı araca iki ad "
    "verilir: yazması kolay **`vs`** ve okuması kolay **`venvstudio`** — "
    "hangisini isterseniz. Her alt komut **her ortam türünde** (venv, uv, "
    "poetry, conda, hatch, pdm, pixi) çalışır — VenvStudio ortamın gerçek "
    "türünü kendiliğinden algılar ve altta uygun arka üçü (`pip`, `uv pip` "
    "vb.) çalıştırır; yani hangi ortamın hangi aracı kullandığını hatırlamak "
    "zorunda kalmazsınız."
),
"quickstart.topic5.tip": (
    "`vs preset install <ad> <ortam>` tek komutla hazırlanmış bir paket "
    "demetinin tamamını kurar (uygulamadaki Presets bölümüne bakın) — her "
    "paketi tek tek yazmanıza gerek kalmaz. Preset adları slug olarak (küçük "
    "harf, tireli) ya da gerçek adın bir parçası olarak yazılabilir; `vs "
    "preset list` ikisini de gösterir."
),

"quickstart.topic6.title": "pyproject.toml — Modern Proje Yapılandırması",
"quickstart.topic6.body": (
    "pyproject.toml, modern Python projeleri için tek yapılandırma "
    "dosyasıdır. setup.py, setup.cfg ve requirements.txt dosyalarının yerini "
    "tek ve temiz bir dosyada alır. Proje adını, sürümü, bağımlılıkları, "
    "derleme sistemini ve araç ayarlarını (ruff, mypy, pytest) tanımlar."
),

"quickstart.topic7.title": "Python'da Hata Ayıklama — pdb ve breakpoint()",
"quickstart.topic7.body": (
    "Python'un yerleşik bir hata ayıklayıcısı vardır. Kodunuzun herhangi bir "
    "yerine `breakpoint()` ekleyin — çalışma orada durur ve etkileşimli bir "
    "konsol açılır. Değişkenleri inceleyin, kodda satır satır ilerleyin, "
    "hataları hızla bulun. IDE gerekmez."
),
"quickstart.topic7.tip": (
    "pdb komutları:\n"
    "  n        sonraki satır\n"
    "  s        fonksiyonun içine gir\n"
    "  c        sonraki kesme noktasına devam et\n"
    "  p x      x değişkenini yazdır\n"
    "  pp x     x'i düzenli yazdır\n"
    "  l        çevredeki kodu listele\n"
    "  q        hata ayıklayıcıdan çık\n"
    "\n"
    "Python 3.7+ ile: herhangi bir yere breakpoint() eklemek yeter"
),

"quickstart.topic8.title": "Python Projeleri için Git Temelleri",
"quickstart.topic8.body": (
    "Her Python projesi Git ile sürüm kontrolünde tutulmalıdır. İyi bir "
    ".gitignore __pycache__, .venv ve .env dosyalarını deponuzun dışında "
    "tutar. Sık sık ve açık mesajlarla işlem yapın — git geçmişi sizin geri "
    "al düğmenizdir."
),
"quickstart.topic8.tip": (
    "Olmazsa olmaz .gitignore satırları:\n"
    "  __pycache__/\n"
    "  *.pyc\n"
    "  .venv/\n"
    "  .env\n"
    "  *.egg-info/\n"
    "  dist/\n"
    "  .pytest_cache/\n"
    "\n"
    "İşe yarar git komutları:\n"
    "  git init && git add . && git commit -m 'init'\n"
    "  git log --oneline\n"
    "  git diff HEAD~1"
),

# ══════════════════════════════════════════════════════════════════════════
# python_basics
# ══════════════════════════════════════════════════════════════════════════
"python_basics.title": "Python Temelleri",
"python_basics.desc": (
    "Değişkenler, türler, akış denetimi, fonksiyonlar, sınıflar — temeller"
),

"python_basics.topic0.title": "Değişkenler ve Veri Türleri",
"python_basics.topic0.body": (
    "Python'da **dinamik tür** vardır: bir değişkenin türü çalışma anında "
    "belirlenir. Tür bildirmezsiniz — sadece atarsınız.\n"
    "\n"
    "Her yerleşik tür ya **değiştirilebilir** (yerinde değişir) ya da "
    "**değiştirilemez** (değişince yeni nesne oluşur) niteliktedir. Bu ayrım "
    "hem başarım hem doğruluk açısından önemlidir."
),
"python_basics.topic0.tip": (
    "Tüm metin biçimlendirmesinde **f-string** kullanın — `%` ya da "
    "`.format()` yöntemlerinden hem daha hızlı hem daha okunaklı."
),
"python_basics.topic0.warning": (
    "Değiştirilebilir bir nesneyi (liste, sözlük) bir fonksiyona "
    "verdiğinizde, fonksiyon **aslını değiştirebilir**. Bunu istemiyorsanız "
    "`list(x)` ya da `dict(x)` ile bir kopya gönderin."
),

"python_basics.topic1.title": "Akış Denetimi: if / for / while",
"python_basics.topic1.body": (
    "Python blokları ayırmak için süslü parantez yerine **girinti** kullanır "
    "(gelenek olarak 4 boşluk). Satır sonlarında noktalı virgül gerekmez."
),
"python_basics.topic1.tip": (
    "Python döngüleri, döngü `break` olmadan tamamlandığında çalışan "
    "**alışılmadık bir `else` bölümüne** sahiptir. Arama kalıpları için "
    "biçilmiş kaftan: `for x in items: if match: break; else: print('not "
    "found')`."
),
"python_basics.topic1.note": (
    "C tarzı `for i in range(len(items))` yerine `for item in iterable:` "
    "kullanın. Hem deyimsel hem de bir-eksik/bir-fazla hatalarını önler."
),

"python_basics.topic2.title": "Fonksiyonlar ve Argümanlar",
"python_basics.topic2.body": (
    "Fonksiyonlar **birinci sınıf nesnelerdir** — onları gezdirebilir, "
    "döndürebilir, değişkenlerde tutabilirsiniz. Argümanlar **varsayılan "
    "değer**, `*args` ve `**kwargs` destekler."
),
"python_basics.topic2.note": (
    "Fonksiyonlar **iç içe** tanımlanabilir (kapanışlar dış değişkenleri "
    "yakalar) ve değer olarak döndürülebilir — dekoratörlerin, geri "
    "çağrıların ve işlevsel kalıpların temeli budur."
),
"python_basics.topic2.warning": (
    "**Değiştirilebilir varsayılan argüman kullanmayın**, örneğin `def "
    "foo(items=[])`. Varsayılan değer bir KEZ oluşturulur ve tüm çağrılar "
    "arasında paylaşılır. Onun yerine `None` verin ve içeride `items = []` "
    "yazın."
),

"python_basics.topic3.title": "Sınıflar ve Nesneler (OOP)",
"python_basics.topic3.body": (
    "Python, sınıflarla **nesne yönelimli programlamayı** destekler. `self` "
    "örneği, `cls` ise sınıfın kendisini gösterir. Kurucu metot `__init__` "
    "adını taşır."
),
"python_basics.topic3.tip": (
    "Veri ağırlıklı sınıflar için `@dataclass` kullanın — `__init__`, "
    "`__repr__` ve `__eq__` sizin için üretilir. Bir sonraki konuya bakın."
),

"python_basics.topic4.title": "Dataclass'lar",
"python_basics.topic4.body": (
    "`@dataclass` dekoratörü, **veri taşıyıcı** sınıflar için tekrarlayan "
    "kodu kendiliğinden üretir. `__init__`, `__repr__` ve `__eq__` "
    "metotlarını elle yazmaktan çok daha temizdir.\n"
    "\n"
    "Python 3.7'den beri mevcuttur (`dataclasses` modülü) — dış bağımlılık "
    "gerektirmez."
),
"python_basics.topic4.tip": (
    "**Doğrulama** ve serileştirme için bunun yerine **Pydantic** kullanın — "
    "daha sıkı tür denetimi, JSON/sözlük dönüşümü ve FastAPI tümleşmesi "
    "sunar. Dataclass'lar basit durumlar için standart kütüphanede kalır."
),
"python_basics.topic4.warning": (
    "Değiştirilebilir varsayılan değerler (`list`, `dict`, `set`) için `= "
    "[]` **değil**, `field(default_factory=list)` kullanın. Doğrudan "
    "değiştirilebilir varsayılanlar dataclass'larda ValueError fırlatır."
),

"python_basics.topic5.title": "Hata Yönetimi",
"python_basics.topic5.body": (
    "Hataları düzgünce ele almak için `try`/`except`/`else`/`finally` "
    "kullanın. Python'un zengin bir hata hiyerarşisi vardır — geniş değil, "
    "**özel olarak yakalayın**."
),
"python_basics.topic5.tip": (
    "Tam hata izlerini yakalamak için `except ... as e:` ve "
    "`logging.exception(e)` kullanın — üretim kodunda hataları asla sessizce "
    "yutmayın."
),
"python_basics.topic5.warning": (
    "**Çıplak `except:` asla kullanmayın** — `KeyboardInterrupt` ve "
    "`SystemExit` hatalarını da yakalar ve gerçek hataları gizler. Her zaman "
    "hata türünü belirtin ya da Ctrl+C'yi çalışır bırakan bir genel yakalama "
    "için `except Exception:` yazın."
),

"python_basics.topic6.title": "Liste / Sözlük / Küme Üreteçleri",
"python_basics.topic6.body": (
    "Üreteçler (comprehension) koleksiyonları dönüştürmenin **kısa ve "
    "okunaklı** yoludur. Eşdeğer `for` döngülerinden çok daha hızlıdır "
    "(içerde C hızında çalışır)."
),
"python_basics.topic6.tip": (
    "Yalnızca bir kez dolaşacaksanız liste üreteci yerine **üretec ifadesi** "
    "`(x for x in ...)` tercih edin — büyük verilerde bellek kazandırır."
),
"python_basics.topic6.warning": (
    "**İkiden fazla üreteci iç içe koymayın** — okunabilirlik hızla düşer. "
    "Onun yerine açık adlandırılmış değişkenlerle sade bir `for` döngüsü "
    "yazın."
),

"python_basics.topic7.title": "Dekoratörler",
"python_basics.topic7.body": (
    "Dekoratörler, bir fonksiyonun kodunu değiştirmeden davranış eklemek "
    "için onu **sarmalar**. `func = decorator(func)` yazımının şekerlenmiş "
    "halidir.\n"
    "\n"
    "Yaygın kullanımlar: **günlükleme, süre ölçme, önbellekleme, kimlik "
    "doğrulama, yeniden deneme, hız sınırlama.**"
),
"python_basics.topic7.tip": (
    "Sarmalayıcınızın içinde her zaman `@functools.wraps(func)` kullanın — "
    "özgün fonksiyonun adını, açıklamasını ve imzasını korur (hata ayıklama "
    "ve IDE'ler için kritik)."
),

"python_basics.topic8.title": "Üreteçler ve Yineleyiciler",
"python_basics.topic8.body": (
    "Üreteçler `yield` ile değerleri **tembel** üretir. Bir üretec üzerinde "
    "dolaşmak tüm değerleri belleğe yüklemez — **devasa veri kümeleri, "
    "sonsuz diziler ve akış hatları** için biçilmiş kaftandır."
),
"python_basics.topic8.tip": (
    "**Veri hatları** için üreteçleri zincirleyin: `squared = (x*x for x in "
    "read_log())` — her adım akarak çalışır, ara liste oluşmaz."
),
"python_basics.topic8.warning": (
    "Üreteçler **tek kullanımlıktır** — tükendiklerinde boş kalırlar. Yeni "
    "bir yineleyici için üretec fonksiyonunu yeniden çağırın ya da "
    "`itertools.tee()` kullanın."
),

"python_basics.topic9.title": "Tür İpuçları ve typing",
"python_basics.topic9.body": (
    "Tür ipuçları kodu **kendini belgeler** hale getirir ve **mypy** gibi "
    "statik denetleyicilerin hataları çalışma aninden önce yakalamasını "
    "sağlar. İpuçlarının **çalışma anına maliyeti yoktur** — yalnızca birer "
    "açıklamadır."
),
"python_basics.topic9.tip": (
    "Eski Python dosyalarının başına `from __future__ import annotations` "
    "ekleyin — Python sürümünden bağımsız olarak her yerde modern "
    "`list[int]` / `int | None` yazımını kullanabilirsiniz."
),
"python_basics.topic9.note": (
    "`mypy`, `pyright` ve `ruff` tür ipuçlarını denetler. Yeni kodda **sıkı "
    "kipi** kullanın ve güven kazandıkça sıkılaştırın. IDE'ler (VS Code, "
    "PyCharm) bunları otomatik tamamlama için kullanır."
),

"python_basics.topic10.title": "Modüller ve Paketler",
"python_basics.topic10.body": (
    "**Modül** bir `.py` dosyasıdır. **Paket** ise `__init__.py` içeren bir "
    "dizindir (ya da PEP 420 ad alanı). İçe aktarmalar kodu dosyalar "
    "arasında yeniden kullanmanızı sağlar."
),
"python_basics.topic10.note": (
    "`if __name__ == \"__main__\":` kalıbı bir dosyanın hem **bağımsız betik** "
    "hem de **içe aktarılabilir modül** olarak çalışmasını sağlar. Kütüphane "
    "kodu için şarttır."
),
"python_basics.topic10.warning": (
    "Üretim kodunda **`from x import *` asla kullanmayın** — ad alanınızı "
    "kirletir, IDE otomatik tamamlamasını bozar ve kullanımı `grep` ile "
    "bulmayı imkansızlaştırır."
),

"python_basics.topic11.title": "async / await (asyncio)",
"python_basics.topic11.body": (
    "`async`/`await`, iş parçacıkları olmadan **eşzamanlı G/C** sağlar. Ağ "
    "istekleri, web sunucuları, veritabanı sorguları — **çokça bekleyen her "
    "şey** için biçilmiş kaftandır.\n"
    "\n"
    "Async, paralellik değil **eşzamanlılık** demektir: tek bir olay döngüsü "
    "birçok yordamı idare eder ve biri beklemeye geçtiğinde diğerine geçer."
),
"python_basics.topic11.tip": (
    "Yordamları **eşzamanlı** çalıştırmak için `asyncio.gather()` kullanın. "
    "Tek tek beklemek sıralı çalıştırır — amacı boşa çıkarır."
),
"python_basics.topic11.warning": (
    "Async kodun içinde **engelleyici çağrıları** (`requests.get`, "
    "`time.sleep`) **asla karıştırmayın** — olay döngüsünü döndürürler. "
    "`aiohttp`/`httpx`, `asyncio.sleep` vb. kullanın."
),

# ══════════════════════════════════════════════════════════════════════════
# stats_math
# ══════════════════════════════════════════════════════════════════════════
"stats_math.title": "İstatistik ve Matematik",
"stats_math.desc": (
    "Olasılık, dağılımlar, doğrusal cebir, analiz — veri biliminin temelleri"
),

"stats_math.topic0.title": "Betimsel İstatistik",
"stats_math.topic0.body": (
    "Veriyi **merkezi eğilim** (ortalama, ortanca, mod) ve **yayılım** "
    "(varyans, standart sapma, çeyrekler açıklığı) ile özetleyin. Bunlar her "
    "veri çözümlemesinin yapı taşlarıdır."
),

"stats_math.topic1.title": "Olasılık Dağılımları",
"stats_math.topic1.body": (
    "Dağılımlar verinin nasıl yayıldığını modeller. **Normal** (Gauss), "
    "**Poisson**, **Binom** ve **Üstel** dağılımlar gerçek dünyadaki "
    "durumların çoğunu kapsar. `scipy.stats` kullanın."
),

"stats_math.topic2.title": "Hipotez Testi",
"stats_math.topic2.body": (
    "Hipotez testleri şu soruyu yanıtlar: **\"bu etki gerçek mi, yoksa "
    "rastlantı mı?\"** Standart akış:\n"
    "1. Sıfır hipotezi `H₀` (etki yok)\n"
    "2. Alternatif `H₁` (etki var)\n"
    "3. Test istatistiğini hesapla\n"
    "4. p değerini al — `p < α` ise (genelde 0,05) `H₀` reddedilir"
),
"stats_math.topic2.warning": (
    "`p < 0,05` bir sonucun pratikte önemli olduğu anlamına **gelmez**. Çok "
    "büyük örneklemlerde önemsiz etkiler bile minik p değerleri verir. p "
    "değerinin yanında her zaman **etki büyüklüğünü** (Cohen d, η²) bildirin."
),

"stats_math.topic3.title": "NumPy ile Doğrusal Cebir",
"stats_math.topic3.body": (
    "Makine öğrenmesi, grafikler, benzetimler — hepsi matris ve vektörler "
    "üzerine kuruludur. `numpy.linalg` size gerekli olan her şeyi verir."
),
"stats_math.topic3.tip": (
    "NumPy skalerleri ve uyumlu biçimleri yayar (broadcast) — açık döngüye "
    "gerek kalmaz. **NumPy dizileri üzerinde Python for döngüsünden "
    "kaçının** — 100 kat daha yavaştır."
),

"stats_math.topic4.title": "SymPy ile Analiz",
"stats_math.topic4.body": (
    "**SymPy** sembolik matematik yapar — tam türevler, integraller, "
    "limitler. NumPy'nin aksine (sayısal), SymPy formül döndürür."
),

"stats_math.topic5.title": "Bayes Teoremi ve Bayesçi Düşünme",
"stats_math.topic5.body": (
    "Bayes teoremi inançları kanıtla günceller:\n"
    "\n"
    "**P(A|B) = P(B|A) × P(A) / P(B)**\n"
    "\n"
    "Şöyle okunur: *sonsal ∝ olabilirlik × önsel*. İstenmeyen posta "
    "süzgeçleri, tıbbi tanı, A/B testleri ve Bayesçi makine öğrenmesinin "
    "çekirdeğidir."
),
"stats_math.topic5.note": (
    "'Hastalık testi paradoksu': %95 doğrulukta bir testte bile, ender bir "
    "hastalık için pozitif çıkmak çoğu zaman o hastalığa sahip OLMADIĞINIZ "
    "anlamına gelir. Önsel olasılığı her zaman hesaba katın."
),

"stats_math.topic6.title": "Doğrusal Regresyon (EKK)",
"stats_math.topic6.body": (
    "**Doğrusal regresyon** veriye `y = β₀ + β₁x + ε` modelini uydurur. "
    "Öngörü modellemesinin ve ekonometrinin temelidir. Python'da üç yolu "
    "vardır:"
),
"stats_math.topic6.tip": (
    "p değerleri, güven aralıkları ve tanı ölçütleri gerekiyorsa "
    "**statsmodels** kullanın. Bir makine öğrenmesi hattında öngörü "
    "gerekiyorsa **sklearn** kullanın."
),

"stats_math.topic7.title": "PCA — Temel Bileşenler Analizi",
"stats_math.topic7.body": (
    "PCA, yüksek boyutlu veriyi varyansın çoğunu taşıyan birkaç bileşene "
    "indirger. **Görselleştirme, sıkıştırma ve gürültü temizleme** için "
    "kullanılır."
),
"stats_math.topic7.warning": (
    "Özniteliklerin birimleri farklıysa (yıl cinsinden yaş ile para "
    "cinsinden gelir gibi) PCA'dan önce **mutlaka standartlaştırın**. Önce "
    "`StandardScaler` uygulayın."
),

"stats_math.topic8.title": "Monte Carlo Benzetimi",
"stats_math.topic8.body": (
    "**Monte Carlo**, sonuçları rastgele örneklemeyle kestirir. İntegraller, "
    "risk çözümlemesi, fizik benzetimleri, opsiyon fiyatlama ve oyun yapay "
    "zekası için güçlüdür."
),
"stats_math.topic8.tip": (
    "Monte Carlo hatası `1/√N` ile azalır. Hatayı yarıya indirmek için **4 "
    "kat** daha fazla örnek gerekir. Daha hızlı yakınsama için **varyans "
    "azaltma** (karşıt değişkenler, kontrol değişkenleri) kullanın."
),

"stats_math.topic9.title": "Eniyileme (scipy.optimize)",
"stats_math.topic9.body": (
    "Bir fonksiyonun en küçük/en büyük değerini bulun — makine öğrenmesi "
    "(yitim), mühendislik (tasarım) ve işletme (maliyet) için kritiktir."
),

# ══════════════════════════════════════════════════════════════════════════
# scientific
# ══════════════════════════════════════════════════════════════════════════
"scientific.title": "Bilimsel Hesaplama",
"scientific.desc": "NumPy, SciPy, SymPy — Python biliminin temeli",

"scientific.topic0.title": "NumPy — Hızlı N Boyutlu Diziler",
"scientific.topic0.body": (
    "NumPy, bilimsel Python'un temel taşıdır. Vektörleştirilmiş işlemler C "
    "hızında çalışır — Python döngüsüne gerek yoktur."
),

"scientific.topic1.title": "SciPy — Bilimsel Algoritmalar",
"scientific.topic1.body": (
    "SciPy, NumPy'nin üzerine eniyileme, integrasyon, aradeğer bulma, sinyal "
    "işleme, seyrek matrisler ve çok daha fazlasını ekler."
),

"scientific.topic2.title": "SymPy — Sembolik Matematik",
"scientific.topic2.body": (
    "Mathematica gibi cebir ve analizi sembolik yapın. Fizik türetmeleri, "
    "denklem çözümü ve kod üretimi için çok elverişlidir."
),

"scientific.topic3.title": "JAX — Otomatik Türev + GPU/TPU",
"scientific.topic3.body": (
    "NumPy uyumlu arayüze ek olarak otomatik türev ve GPU/TPU'ya JIT derleme "
    "sunar. Modern makine öğrenmesi araştırmalarının gözdesidir."
),

"scientific.topic4.title": "Numba — Python için JIT Derleme",
"scientific.topic4.body": (
    "Numba, Python fonksiyonlarını çalışma anında LLVM ile makine koduna "
    "derler. `@jit` dekoratörünü ekleyin, yavaş döngüler C kadar hızlansın. "
    "C eklentisi yazmanız gerekmez. NumPy dizilerini doğrudan destekler."
),
"scientific.topic4.tip": (
    "@nb.jit(nopython=True)   yerel koda derle\n"
    "@nb.jit(parallel=True)   döngüleri kendiliğinden paralelleştir\n"
    "@nb.cuda.jit             GPU üzerinde çalıştır\n"
    "\n"
    "İdeal: sayısal döngüler, dizi matematiği\n"
    "Uygun değil: metin işleme, G/C, pandas"
),

"scientific.topic5.title": "Xarray — Etiketli N Boyutlu Diziler",
"scientific.topic5.body": (
    "Xarray, NumPy dizilerine etiket (koordinat ve boyut) ekler. arr[0, 3, "
    ":] yerine arr.sel(time='2020-01', lat=45.0) yazarsınız. İklim verileri, "
    "uydu görüntüleri ve çok boyutlu her bilimsel veri kümesi için "
    "vazgeçilmezdir."
),
"scientific.topic5.tip": (
    "Xarray ile NumPy:\n"
    "  NumPy:  temp[0, 3, :]          anlaşılmaz indişler\n"
    "  Xarray: ds.temp.sel(time='2020-01', lat=45)  açık!\n"
    "\n"
    "Temel işlemler:\n"
    "  ds.sel(lat=slice(30, 60))   aralık seçimi\n"
    "  ds.mean(dim='time')         eksen boyunca indirgeme\n"
    "  ds.resample(time='1Y')      zaman yeniden örneklemesi\n"
    "  ds.to_dataframe()           pandas'a çevir"
),

"scientific.topic6.title": "NetworkX — Çizge ve Ağ Çözümlemesi",
"scientific.topic6.body": (
    "NetworkX çizgeler oluşturur ve çözümler: sosyal ağlar, bağımlılık "
    "ağaçları, yol haritaları, molekül yapıları. En kısa yolları, "
    "merkeziliği, kümelenmeyi ve topluluk tespitini hesaplar. matplotlib ile "
    "görselleştirin."
),

"scientific.topic7.title": "Dask — Ölçekte Paralel Hesaplama",
"scientific.topic7.body": (
    "Dask, Python hesaplamalarını tek makinenin belleği ötesine "
    "ölçeklendirir. pandas ve NumPy arayüzlerini yansıtır, bu yüzden mevcut "
    "kodunuz çok az değişiklikle çalışır. Dask büyük veri kümelerini "
    "parçalara böler ve paralel işler."
),
"scientific.topic7.tip": (
    "Dask ile pandas:\n"
    "  import pandas as pd        ->  import dask.dataframe as dd\n"
    "  df = pd.read_csv(file)     ->  df = dd.read_csv('data/*.csv')\n"
    "  df.groupby('x').mean()     ->  aynı! (tembel)\n"
    "  # sadece .compute() ekle       df.groupby('x').mean().compute()\n"
    "\n"
    "Dask ne zaman kullanılır:\n"
    "  - DataFrame belleğe sığmıyorsa\n"
    "  - Çok sayıda dosya paralel işlenecekse\n"
    "  - NumPy kümelere ölçeklenecekse"
),

# ══════════════════════════════════════════════════════════════════════════
# physics
# ══════════════════════════════════════════════════════════════════════════
"physics.title": "Fizik ve Benzetimler",
"physics.desc": "N cisim, osilatörler, akışkanlar dinamiği ve dahası",

"physics.topic0.title": "Hava Sürtünmeli Eğik Atış",
"physics.topic0.body": (
    "Klasik mekaniğin gerçekçi bir hali. Sürtünme kuvveti yörüngeyi "
    "parabolik olmaktan çıkarır — SciPy ile sayısal olarak çözün."
),

"physics.topic1.title": "N Cisim Kütleçekim Benzetimi",
"physics.topic1.body": (
    "Newton'un kütleçekim yasasının çok sayıda cisme uygulanması. Doğrudan "
    "algoritma O(N²) karmaşıklığındadır — büyük N için Barnes-Hut kullanın "
    "(DarkFlow tarzında)."
),

"physics.topic2.title": "Sönümlü Harmonik Osilatör",
"physics.topic2.body": (
    "Yay-kütle-sönümleyici: d²x/dt² + 2ζω₀·dx/dt + ω₀²·x = 0\n"
    "\n"
    "ζ < 1 → az sönümlü (salınır)\n"
    "ζ = 1 → kritik sönümlü (dengeye en hızlı dönüş)\n"
    "ζ > 1 → aşırı sönümlü (yavaş yaklaşır, salınım yok)"
),

"physics.topic3.title": "Köşegen Kafes Teoremi",
"physics.topic3.body": (
    "Tam sayı ızgarasında (0,0) noktasından (m,n) noktasına çizilen bir "
    "doğrunun geçtiği farklı hücre sayısı f(m,n) = m + n − ebob(m,n) "
    "formülüyle verilir.\n"
    "\n"
    "Geometri ile sayılar kuramı arasında zarif bir köprüdür."
),

"physics.topic4.title": "Monte Carlo İntegrasyonu",
"physics.topic4.body": (
    "İntegralleri rastgele örneklemeyle kestirin. Boyuttan bağımsız olarak "
    "O(1/√N) hızıyla yakınsar — boyut laneti ortadan kalkar."
),

"physics.topic5.title": "SciPy ile Adi Diferansiyel Denklemler",
"physics.topic5.body": (
    "Fiziksel sistemlerin çoğu adi diferansiyel denklemlerle anlatılır: "
    "yaylar, sarkaçlar, nüfus dinamikleri, kimyasal tepkimeler. "
    "scipy.integrate.solve_ivp bunları sayısal olarak çözer."
),

"physics.topic6.title": "Monte Carlo Yöntemleri",
"physics.topic6.body": (
    "Monte Carlo, ilke olarak belirlenimci olan problemleri rastgele "
    "örnekleme ile çözer. Pi sayısını kestirin, integral hesaplayın, "
    "finansal opsiyon fiyatlayın, fiziksel sistemleri benzetin. Örnek sayısı "
    "arttıkça kestirim iyileşir."
),

"physics.topic7.title": "Fourier Dönüşümü ve Sinyal Çözümlemesi",
"physics.topic7.body": (
    "Fourier dönüşümü herhangi bir sinyali frekans bileşenlerine ayırır. Ses "
    "işleme, görüntü süzme, titreşim çözümlemesi ve haberleşme için "
    "vazgeçilmezdir. NumPy'nin FFT'si hem hızlı hem kullanımı kolaydır."
),

# ══════════════════════════════════════════════════════════════════════════
# ml
# ══════════════════════════════════════════════════════════════════════════
"ml.title": "Makine Öğrenmesi / Derin Öğrenme",
"ml.desc": "Makine öğrenmesi, yapay sinir ağları ve yapay zeka araçları",

"ml.topic0.title": "scikit-learn — Klasik Makine Öğrenmesi",
"ml.topic0.body": (
    "Sınıflandırma, regresyon, kümeleme ve dahası — hepsi tutarlı tek bir "
    "arayüzle. Tablo verileri için varsayılan seçim."
),

"ml.topic1.title": "PyTorch — Derin Öğrenme",
"ml.topic1.body": (
    "En yaygın derin öğrenme çerçevesi. Dinamik çizgeler, anlık çalıştırma "
    "ve kutudan çıkar çıkmaz GPU hızlandırması."
),

"ml.topic2.title": "Hugging Face Transformers",
"ml.topic2.body": (
    "Doğal dil işlemede ve ötesinde en ileri düzey. Duygu çözümlemesi, "
    "çeviri, özetleme, görüntü sınıflandırma için önceden eğitilmiş "
    "modelleri kullanın — hepsi 3 satır kodla."
),

"ml.topic3.title": "LangChain + LLM Uygulamaları",
"ml.topic3.body": (
    "Büyük dil modelleriyle çalışan uygulamalar kurun. İstemleri "
    "zincirleyin, belge getirin, veritabanı sorgulayın — hepsi bildirimsel "
    "biçimde."
),

"ml.topic4.title": "Scikit-learn — Klasik Makine Öğrenmesi",
"ml.topic4.body": (
    "scikit-learn, klasik makine öğrenmesi için ilk başvurulan kütüphanedir. "
    "Tutarlı arayüz: her model için fit/predict/score. Karar ağaçları, "
    "SVM'ler, rastgele ormanlar, k-ortalamalar ve dahası."
),

"ml.topic5.title": "Sıfırdan Yapay Sinir Ağları",
"ml.topic5.body": (
    "Yalnızca NumPy ile 2 katmanlı bir sinir ağı kurun. İleri geçiş, geri "
    "yayılım, gradyan inişi — bu temelleri anlamak çerçeve belgelerini "
    "birden anlaşılır kılar."
),

"ml.topic6.title": "PyTorch — Tensörler ve Autograd",
"ml.topic6.body": (
    "PyTorch, araştırmada en yaygın derin öğrenme çerçevesidir. Dinamik "
    "hesaplama çizgeleri, sezgisel hata ayıklama ve zengin bir ekosistem "
    "sunar. Autograd gradyanları kendiliğinden hesaplar."
),

"ml.topic7.title": "Veri Ön İşleme Hattı",
"ml.topic7.body": (
    "Ham veri dağınıktır. sklearn'un Pipeline yapısı ön işleme adımlarını ve "
    "modeli tek bir nesnede zincirler — veri sızıntısını önler ve çapraz "
    "doğrulamayı kolaylaştırır."
),

"ml.topic8.title": "Model Değerlendirme ve Hiperparametre Ayarı",
"ml.topic8.body": (
    "Tek bir eğitim/test ayrımına asla güvenmeyin. k-kat çapraz doğrulama ve "
    "GridSearchCV/RandomizedSearchCV, test kümesine aşırı uydurmadan en iyi "
    "hiperparametreleri bulur."
),

"ml.topic9.title": "Model Serileştirme ve Yayına Alma",
"ml.topic9.body": (
    "Eğitilmiş modeller kaydedilmeli ve sunulmalıdır. sklearn modelleri için "
    "joblib, PyTorch için torch.save, çerçevelerarası dışa aktarım için "
    "ONNX. FastAPI ile basit bir çıkarım sunucusu kurulur."
),

"ml.topic10.title": "Doğrusal ve Lojistik Regresyon",
"ml.topic10.body": (
    "Doğrusal regresyon, sürekli bir çıktıyı girdilerin ağırlıklı toplamı "
    "olarak öngörür. Lojistik regresyon bunu sigmoid fonksiyonuyla ikili "
    "sınıflandırmaya genişletir. İkisi de gradyan inisiyle eğitilir. Bunlar "
    "tüm yapay sinir ağlarının matematiksel temelidir — derin bir ağ, "
    "aralarına doğrusal olmayan katmanlar konmuş üst üste yığınlanmış "
    "lojistik regresyon birimlerinden başka bir şey değildir."
),
"ml.topic10.tip": (
    "Düzenlileştirme:\n"
    "  L2 (Ridge):  loss += lambda * sum(w^2)   -> ağırlıkları küçültürür\n"
    "  L1 (Lasso):  loss += lambda * sum(|w|)   -> seyrek ağırlıklar\n"
    "  ElasticNet:  L1 + L2 birlikte\n"
    "\n"
    "sklearn parametreleri:\n"
    "  penalty='l2'      C=1.0 (düzenlileştirme gücünün tersi)\n"
    "  solver='lbfgs'    çok sınıflı için\n"
    "  max_iter=1000     yakınsamazsa arttırın"
),

"ml.topic11.title": "SVM — Destek Vektör Makineleri",
"ml.topic11.body": (
    "SVM, sınıflar arasındaki pay (margin) genişliğini en büyük yapan "
    "hiperdüzlemi bulur. Hiperdüzlemi yalnızca sınıra en yakın noktalar — "
    "destek vektörleri — belirler. Çekirdek hilesi veriyi örtük olarak daha "
    "yüksek (hatta sonsuz) boyuta taşır ve SVM'lerin yüksek boyutta hiç "
    "hesap yapmadan doğrusal olmayan sınırlar öğrenmesini sağlar. SVM'ler "
    "küçük veri kümelerinde ve yüksek boyutlu seyrek verilerde (metin, "
    "genomik) üstündür."
),
"ml.topic11.tip": (
    "SVM ayarı:\n"
    "  Önce mutlaka StandardScaler — SVM ölçeğe duyarlıdır\n"
    "  Izgara araması: C için [0.01, 0.1, 1, 10, 100]\n"
    "                 gamma için ['scale', 'auto', 0.001, 0.01]\n"
    "\n"
    "SVM ne zaman kullanılır:\n"
    "  + Küçük/orta veri kümesi (< 100k örnek)\n"
    "  + Yüksek boyut: metin, gen ifadesi\n"
    "  + Net bir ayrım payı bekleniyorsa\n"
    "  - Büyük veride yavaştır (O(n^2) - O(n^3))\n"
    "  - Olasılık kalibrasyonu gerekiyorsa (CalibratedClassifierCV kullanın)"
),

"ml.topic12.title": "Karar Ağacı ve Rastgele Orman",
"ml.topic12.body": (
    "Karar ağacı, öznitelik uzayını eksene hizalı bölmelerle ayırır ve her "
    "düğümde bilgi kazancını en büyük (ya da Gini safsızlığını en küçük) "
    "yapan bölmeyi seçer. Rastgele orman, önyükleme örnekleriyle eğitilmiş "
    "ve her biri rastgele bir öznitelik alt kümesine bakan çok sayıda "
    "ilişkisizleştirilmiş ağacın topluluğudur — öngörülerinin ortalaması "
    "varyansı çarpıcı biçimde düşürür."
),
"ml.topic12.tip": (
    "Rastgele orman hiperparametreleri:\n"
    "  n_estimators:   100-500 (fazlası daha iyi, getirisi azalarak)\n"
    "  max_depth:      None (tam büyüme) ya da 10-30\n"
    "  max_features:   sınıflandırmada 'sqrt', regresyonda 'log2' ya da 1/3\n"
    "  min_samples_leaf: 1-5 (yüksek değer = daha pürüzsüz, daha az aşırı "
    "uyum)\n"
    "\n"
    "Öznitelik önemi:\n"
    "  rf.feature_importances_  (safsızlıktaki ortalama düşüş)\n"
    "  Daha güvenilir kestirim için permutation_importance kullanın\n"
    "\n"
    "Gradyan artırma (XGBoost/LightGBM) genelde RF'i geride bırakır\n"
    "ama RF'in ayarı daha hızlı ve daha dayanıklıdır."
),

"ml.topic13.title": "Geri Yayılım — Zincir Kuralına Yakından Bakış",
"ml.topic13.body": (
    "Geri yayılım, zincir kuralını çıktıdan girdiye doğru katman katman "
    "uygulayarak yitimin her ağırlığa göre gradyanını hesaplar. İleri geçiş: "
    "etkinleştirmeleri hesapla ve sakla. Geri geçiş: 'hata sinyalini' "
    "(delta) geriye taşı ve her adımda yerel gradyanla çarp. Eniyileyici "
    "sonra bu gradyanlarla ağırlıkları günceller."
),

"ml.topic14.title": "CNN — Evrişimli Sinir Ağları",
"ml.topic14.body": (
    "CNN'ler parametre paylaşımı ve yerel bağlantı sayesinde uzamsal yapıdan "
    "yararlanır. Bir evrişim katmanı öğrenilmiş süzgeçleri girdi boyunca "
    "gezdirir; kenarları, dokuları ve derin katmanlarda giderek "
    "karmaşıklaşan örüntüleri yakalar. BatchNorm eğitimi kararlı kılar, "
    "MaxPool uzamsal boyutu küçültürür, atlama bağlantıları (ResNet) 100'den "
    "fazla katmanlı ağların eğitilmesini mümkün kılar. CNN'ler görüntü "
    "sınıflandırma, nesne tespiti ve bölütlemede baskındır."
),
"ml.topic14.tip": (
    "Mimarı kopya kağıdı:\n"
    "  LeNet-5:    5 katman, MNIST (1998)\n"
    "  AlexNet:    8 katman, 2012 ImageNet birincisi\n"
    "  VGG-16:     16 katman, yalnızca 3x3 evrişimler\n"
    "  ResNet-50:  50 katman, atlama bağlantıları\n"
    "  EfficientNet: bileşik ölçekleme, en iyi doğruluk/FLOP\n"
    "\n"
    "Öğrenme aktarımı:\n"
    "  Önceden eğitilmiş ağırlıkları (ImageNet) başlangıç noktası yapın\n"
    "  İlk katmanları dondurun, son birkaç katmanı ince ayarlayın\n"
    "  Alanınız ImageNet'ten farklı olsa bile işe yarar"
),

"ml.topic15.title": "RNN — Yinelemeli Sinir Ağları",
"ml.topic15.body": (
    "RNN'ler, her zaman adımında hem o anki girdiyi x_t hem de önceki gizli "
    "durumu h_{t-1} kullanarak güncellenen bir gizli durum h_t tutarak "
    "sıralı veriyi işler. Bu, ağa bir tür bellek kazandırır. Kritik "
    "zayıflığı uzun dizilerde kaybolan gradyanlardır — gradyan sinyali "
    "zamanda geriye yayılırken üstel olarak küçülür ve uzun erimli "
    "bağımlılıkları öğrenmek zorlaşır. LSTM ve GRU bunu çözer."
),

"ml.topic16.title": "LSTM — Uzun Kısa Süreli Bellek",
"ml.topic16.body": (
    "LSTM (Hochreiter ve Schmidhuber, 1997), ayrı bir Hücre Durumu C_t "
    "tanımlayarak kaybolan gradyan sorununu çözer — bu, bilgiyi yalnızca "
    "küçük çarpımsal etkileşimlerle birçok adım boyunca taşıyan bir "
    "'taşıyıcı bant'tir. Öğrenilmiş üç kapı hücre durumuna neyin gireceğini, "
    "neyin çıkacağını ve neyin kalacağını denetler. Unutma kapısı neyin "
    "silineceğine, girdi kapısı hangi yeni bilginin saklanacağına, çıktı "
    "kapısı ise gizli durum olarak neyin gösterileceğine karar verir."
),
"ml.topic16.tip": (
    "LSTM ile GRU:\n"
    "  LSTM: 4 kapı, 4*(h^2+ih) parametre — daha anlatımlı\n"
    "  GRU:  2 kapı, 3*(h^2+ih) parametre — %25 daha az, daha hızlı\n"
    "  Pratikte: GRU ile başlayın, kalite önemliyse LSTM'e geçin\n"
    "\n"
    "Temel hiperparametreler:\n"
    "  hidden_size:     tipik 64–512\n"
    "  num_layers:      1–3 (üst üste LSTM)\n"
    "  bidirectional:   True parametreyi ikiye katlar, iki yönü de okur\n"
    "  dropout:         katmanlar arasında 0.2–0.5 (sonuncuda değil)\n"
    "\n"
    "Gradyan kırpma — patlayan gradyanları önler:\n"
    "  torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)"
),

"ml.topic17.title": "GRU — Kapılı Yinelemeli Birim",
"ml.topic17.body": (
    "GRU (Cho ve ark., 2014), hücre durumu ile gizli durumu tek bir h_t "
    "içinde birleştirerek ve kapı sayısını ikiye indirerek LSTM'i "
    "sadeleştirir: Sıfırlama Kapısı (aday hesaplanırken geçmişin ne "
    "kadarının unutulacağı) ve Güncelleme Kapısı (eski gizli durum ile yeni "
    "aday arasındaki aradeğer). GRU, LSTM'den yaklaşık %25 daha az "
    "parametreye sahiptir ve çoğu zaman aynı başarımı gösterir."
),

"ml.topic18.title": "Transformer — Dikkat Her Şeydir",
"ml.topic18.body": (
    "Transformer (Vaswani ve ark., 2017) yinelemeyi bütünüyle bıraktı. "
    "Öz-dikkat, her simgenin diğer tüm simgelere paralel olarak bakmasını "
    "sağlar ve hem yerel hem küresel bağımlılıkları tek bir işlemde yakalar. "
    "Çok başlı dikkat, her biri farklı ilişki türlerini öğrenen H adet "
    "dikkat fonksiyonunu aynı anda çalıştırır. Sıralı bir yapı kalmadığı "
    "için konum kodlaması sıra bilgisini enjekte eder. Transformer; BERT, "
    "GPT, T5, LLaMA ve tüm modern büyük dil modellerinin temeli oldu."
),

"ml.topic19.title": "BERT — Çift Yönlü Kodlayıcı Temsilleri",
"ml.topic19.body": (
    "BERT (Devlin ve ark., 2018) yalnızca Transformer Kodlayıcı yığıtını "
    "kullanır ve çift yönlü ön eğitilir — her simge hem solundan HEM de "
    "sağından bağlam görür. Ön eğitim görevleri: Maskeli Dil Modellemesi "
    "(rastgele maskelenen simgelerin %15'ini tahmin etme) ve Sonraki Cümle "
    "Tahmini. İnce ayarda [CLS] simgesinin gömülmesi üzerine göreve özgü bir "
    "baş eklenir. BERT, yayımlandığında 11 doğal dil işleme ölçütünde aynı "
    "anda en iyi sonucu verdi."
),

"ml.topic20.title": "GPT — Üretici Ön Eğitimli Transformer",
"ml.topic20.body": (
    "GPT yalnızca Transformer Kod Çözücü yığıtını kullanır (maskeli/nedensel "
    "öz-dikkat). Ön eğitim amacı: önceki tüm simgeler verildiğinde bir "
    "sonraki simgeyi tahmin etmek. Buna nedensel ya da özbağlanımlı dil "
    "modellemesi denir. GPT-3'un gösterdiği temel bulgu: yeterli parametre "
    "ve veriyle bağlam içi öğrenme ortaya çıkar — model, ağırlıkları hiç "
    "güncellenmeden, yalnızca istemdeki birkaç örnekten yeni görevleri "
    "yerine getirebilir (sıfır atışlı / az atışlı)."
),

# ══════════════════════════════════════════════════════════════════════════
# datascience
# ══════════════════════════════════════════════════════════════════════════
"datascience.title": "Veri Bilimi",
"datascience.desc": "Pandas, grafikler, Jupyter — veriyi etkileşimli keşfedin",

"datascience.topic0.title": "Pandas — Python için DataFrame",
"datascience.topic0.body": (
    "Python'un Excel'i. Tablo verilerini anlatımlı ve zincirlenebilir bir "
    "arayüzle yükleyin, temizleyin, dönüştürün ve çözümleyin."
),

"datascience.topic1.title": "Matplotlib + Seaborn — Görselleştirme",
"datascience.topic1.body": (
    "Tam denetim için Matplotlib, güzel istatistiksel grafikler için "
    "Seaborn. İkisi birlikte grafik ihtiyacının %99'unu karşılar."
),

"datascience.topic2.title": "Plotly — Etkileşimli Grafikler",
"datascience.topic2.body": (
    "Jupyter'de, web uygulamalarında ve durağan HTML'de çalışan güzel "
    "etkileşimli grafikler. Kaydırma, yakınlaştırma, imleç balonları — hepsi "
    "hazır gelir."
),

"datascience.topic3.title": "Jupyter Not Defterleri",
"datascience.topic3.body": (
    "Veri keşfi ve öğretim için fiili standart. Kodu, markdown'ı, "
    "denklemleri (LaTeX) ve zengin çıktıları tek bir belgede harmanlayın.\n"
    "\n"
    "JupyterLab modern IDE'dir; klasik Notebook hala hoş ve hafiftir."
),

"datascience.topic4.title": "Polars — Çok Hızlı DataFrame",
"datascience.topic4.body": (
    "Rust ile yazılmış DataFrame kütüphanesi. Çoğu zaman Pandas'tan 5–30 kat "
    "hızlıdır ve daha temiz, ifade tabanlı bir arayüzü vardır. Bellekten "
    "büyük veriler için çok elverişlidir."
),

"datascience.topic5.title": "Keşifsel Veri Analizi (EDA)",
"datascience.topic5.body": (
    "EDA her veri projesinin ilk adımıdır: modellemeden önce veriyi anlayın. "
    "Dağılımlara bakın, eksik değerleri bulun, aykırı değerleri saptayın ve "
    "korelasyonları keşfedin. pandas-profiling ya da sweetviz tam EDA "
    "raporlarını kendiliğinden üretir."
),

"datascience.topic6.title": "Öznitelik Mühendisliği",
"datascience.topic6.body": (
    "Öznitelik mühendisliği, ham veriyi makine öğrenmesi modellerinin daha "
    "iyi anladığı girdilere dönüştürür. Çoğu zaman algoritma seçmekten daha "
    "etkilidir. Kategorik değişkenleri kodlamayı, sayısalları ölçeklemeyi, "
    "etkileşim öznitelikleri oluşturmayı ve tarihleri işlemeyi kapsar."
),

"datascience.topic7.title": "Pandas GroupBy ve Toplulaştırma",
"datascience.topic7.body": (
    "GroupBy veriyi gruplara böler, bir fonksiyon uygular ve sonuçları "
    "birleştirir. SQL'deki GROUP BY'in pandas karşılığıdır. Bunu iyi "
    "öğrenirseniz iş sorularının çoğunu bir iki satırda yanıtlarsınız."
),

# ══════════════════════════════════════════════════════════════════════════
# astronomy
# ══════════════════════════════════════════════════════════════════════════
"astronomy.title": "Astronomi",
"astronomy.desc": "astropy, skyfield, yıldız fiziği",

"astronomy.topic0.title": "astropy — Birimler, Koordinatlar, Zaman",
"astronomy.topic0.body": (
    "Astronominin standart kütüphanesi. Birimleri (km, parsek, Jy) işleyin, "
    "koordinat çerçeveleri arasında dönüşüm yapın (ICRS, Galaktık) ve "
    "astronomik zaman ölçekleriyle çalışın."
),

"astronomy.topic1.title": "Skyfield — Gezegen Konumları",
"astronomy.topic1.body": (
    "Gezegenlerin, uyduların, yıldızların ve yapay uyduların duyarlı "
    "konumları. Yay saniyesinin altında doğruluk için JPL efemeridlerini "
    "kullanır."
),

"astronomy.topic2.title": "Yıldız Evrimi — Anakol",
"astronomy.topic2.body": (
    "Basit kütle-ışınım gücü ve kütle-yarıçap bağıntıları. Gerçek yıldız "
    "evrimi için MESA (Modules for Experiments in Stellar Astrophysics) "
    "kullanılır."
),

"astronomy.topic3.title": "FITS Dosyaları — Astronomik Veri Biçimi",
"astronomy.topic3.body": (
    "FITS (Flexible Image Transport System), astronomik verilerin standart "
    "dosya biçimidir. astropy.io.fits, dünyanın dört bir yanındaki "
    "teleskoplardan gelen görüntüleri, tayfları ve tabloları okur."
),

"astronomy.topic4.title": "Tayf Ölçüm — Yıldız Tayflarını Çözümleme",
"astronomy.topic4.body": (
    "Tayfölçerler yıldız ışığını dalga boylarına ayırır. Soğurma/salma "
    "çizgilerini çözümleyerek sıcaklığı, kimyasal bileşimi ve dikine hızı "
    "belirleriz."
),

"astronomy.topic5.title": "N Cisim Kütleçekim Benzetimi",
"astronomy.topic5.body": (
    "N cisim arasındaki kütleçekim etkileşimlerini benzetin — gezegenler, "
    "yıldızlar ya da karanlık madde parçacıkları. Enerjinin korunması için "
    "Leapfrog integrasyonu kullanılır."
),

"astronomy.topic6.title": "Radyo Astronomi — Sinyal İşleme",
"astronomy.topic6.body": (
    "Radyo teleskoplar çok zayıf sinyalleri algılar ve yoğun sayısal sinyal "
    "işleme gerektirir. FFT tabanlı tayf çözümlemesi, pulsar sinyallerinin "
    "katlanması ve radyo frekansı girişiminin (RFI) temizlenmesi."
),

"astronomy.topic7.title": "Ötegezegen Geçişi Tespiti",
"astronomy.topic7.body": (
    "Bir gezegen yıldızının önünden geçtiğinde parlaklık hafifçe düşer. Bu "
    "geçiş fotometrisi yöntemiyle binlerce ötegezegen keşfedildi. lightkurve "
    "ile geçişleri benzetin ve saptayın."
),

# ══════════════════════════════════════════════════════════════════════════
# gamedev
# ══════════════════════════════════════════════════════════════════════════
"gamedev.title": "Oyun Geliştirme",
"gamedev.desc": "Pygame, Pyglet ve 2B/3B oyun temelleri",

"gamedev.topic0.title": "Pygame — İlk Oyununuz",
"gamedev.topic0.body": (
    "30 satırda zıplayan bir top. Pygame, Python'da 2B oyun yapmaya "
    "başlamanın en kolay yoludur — oyun döngüleri, olaylar ve görüntüleme "
    "öğrenmek için idealdir."
),

"gamedev.topic1.title": "Pyglet — Modern OpenGL Oyunları",
"gamedev.topic1.body": (
    "Pyglet, donanım hızlandırması için yerel OpenGL kullanır. Pygame'den "
    "daha temiz bir arayüzü vardır, büyük oyunlar için daha uygundur, 3B "
    "görüntüleme ve gölgelendiricileri destekler."
),

"gamedev.topic2.title": "Arcade — Dost Canlısı Oyun Çerçevesi",
"gamedev.topic2.body": (
    "Pyglet üzerine kurulu Arcade'in arayüzü Pygame'den daha yalın ve daha "
    "Python'çadır. Fizik, grafik öğesi sistemleri ve döşemeli harita "
    "yükleyicileriyle birlikte gelir."
),

"gamedev.topic3.title": "Çarpışma Algılama ve Fizik",
"gamedev.topic3.body": (
    "Çarpışma algılama her oyunun bel kemiğidir. Pygame dikdörtgen tabanlı "
    "AABB çarpışması sunar. Daha gerçekçi fizik için pymunk kullanın (2B "
    "Chipmunk bağlayıcısı)."
),

"gamedev.topic4.title": "Grafik Sayfaları ve Canlandırma",
"gamedev.topic4.body": (
    "Grafik sayfaları (sprite sheet) birçok canlandırma karesini tek bir "
    "görüntüde toplar. Bir kez yükleyin, her karede farklı bölgeyi çizdirin "
    "— ayrı dosyalar yüklemekten hızlıdır."
),

"gamedev.topic5.title": "Döşemeli Harita ve Tiled Tümleştirmesi",
"gamedev.topic5.body": (
    "Döşemeli haritalar dünyaları yeniden kullanılabilir döşemelerden kurar. "
    "Bölümleri Tiled düzenleyicisinde (ücretsiz) tasarlayın, TMX olarak dışa "
    "aktarın ve pytiled-parser ya da arcade'in yerleşik yükleyicisiyle "
    "yükleyin."
),

"gamedev.topic6.title": "Pygame ile Ses ve Müzik",
"gamedev.topic6.body": (
    "pygame.mixer ses efektlerini ve arka plan müziğini yönetir. Ses "
    "efektleri için OGG/WAV, müzik için MP3/OGG dosyaları yükleyin. Ses "
    "düzeyini, kanalları ve döngü sayısını denetleyin."
),

"gamedev.topic7.title": "Oyun Durum Makinesi",
"gamedev.topic7.body": (
    "Durum makinesi (FSM) Menü, Oynanıyor, Duraklatıldı ve Oyun Bitti "
    "durumlarını temiz biçimde ayırır. Her durum kendi olaylarını, "
    "güncellemelerini ve görüntülemesini yönetir — iç içe geçmiş if/else "
    "zincirleri olmaz."
),

# ══════════════════════════════════════════════════════════════════════════
# gui
# ══════════════════════════════════════════════════════════════════════════
"gui.title": "Arayüz / Masaüstü Uygulamaları",
"gui.desc": "PySide6, Tkinter, Textual — yerel uygulamalar geliştirin",

"gui.topic0.title": "PySide6 — Profesyonel Qt Arayüzleri",
"gui.topic0.body": (
    "VenvStudio'nun da kullandığı çerçeve! Endüstriyel sağlamlıkta "
    "bileşenler, Linux/macOS/Windows üzerinde yerel görünüm ve kapsamlı bir "
    "olay sistemi."
),

"gui.topic1.title": "Tkinter — Yerleşik ve Basit",
"gui.topic1.body": (
    "Her Python kurulumuyla gelir. Varsayılan görünümü çirkindir ama hızlı "
    "araçlar ve tek dosyalık betikler için eşi yoktur. Modern bir görünüm "
    "için ttk ile birlikte kullanın."
),

"gui.topic2.title": "Textual — Uygulama Gibi Görünen Terminal Arayüzleri",
"gui.topic2.body": (
    "CSS benzeri biçimlendirmeyle zengin terminal uygulamaları geliştirin. "
    "Tepkisel, eşzamansız ve çapraz platform. Terminaliniz sonunda güzel "
    "görünüyor."
),

"gui.topic3.title": "Yerleşimler ve Uyarlanır Arayüz",
"gui.topic3.body": (
    "PySide6 yerleşimleri pencere büyüdükçe bileşenleri kendiliğinden "
    "yeniden boyutlandırır. QHBoxLayout, QVBoxLayout, QGridLayout ve "
    "QFormLayout dört temel taştır. Karmaşık arayüzleri bunları "
    "birleştirerek kurun."
),

"gui.topic4.title": "Sinyaller ve Yuvalar — Olay Sistemi",
"gui.topic4.body": (
    "Qt'nin sinyal/yuva düzeneği olayları işleyicilere sıkı bağlantı olmadan "
    "bağlar. Yerleşik sinyalleri (clicked, textchanged) kullanın ya da "
    "Signal() ile kendi sinyalinizi tanımlayın."
),

"gui.topic5.title": "İş Parçacıkları — Arayüzü Tepkili Tutun",
"gui.topic5.body": (
    "Uzun süren işleri asla ana iş parçacığında çalıştırmayın — arayüz "
    "donar. QThread ya da concurrent.futures kullanın. Sonuçları sinyallerle "
    "geri iletin."
),

"gui.topic6.title": "Sistem Tepsisi ve Bildirimler",
"gui.topic6.body": (
    "QSystemTrayIcon uygulamanızın sistem tepsisinde yaşamasını sağlar. "
    "Bildirim gösterin, bağlam menüsü şunun ve tepsi simgesine tıklandığında "
    "ana pencereyi gizleyip gösterin."
),

"gui.topic7.title": "Tkinter — Yerleşik Arayüz",
"gui.topic7.body": (
    "Tkinter Python ile birlikte gelir — kurulum gerekmez. Basit araçlar ve "
    "betikler için çok uygundur. Modern bir görünüm için ttk temalı "
    "bileşenleri destekler."
),

"gui.topic8.title": "Dosya İletişim Kutuları ve Ayarların Saklanması",
"gui.topic8.body": (
    "QFileDialog yerel dosya seçicilerini açar. QSettings kullanıcı "
    "tercihlerini işletim sisteminin kendi konumunda saklar (Windows'ta "
    "Kayıt Defteri, Linux'ta ~/.config, macOS'ta plist)."
),

# ══════════════════════════════════════════════════════════════════════════
# web
# ══════════════════════════════════════════════════════════════════════════
"web.title": "Web Geliştirme",
"web.desc": (
    "FastAPI, Flask, Django — web API'leri ve uygulamaları geliştirin"
),

"web.topic0.title": "FastAPI — Modern Eşzamansız API'ler",
"web.topic0.body": (
    "Kendiliğinden OpenAPI belgeleri, tür ipucu doğrulaması, kutudan çıkar "
    "çıkmaz async/await. 2026'da yeni Python web API'leri için ilk seçenek."
),

"web.topic1.title": "Flask — Yalın ve Klasik",
"web.topic1.body": (
    "Klasik mikro çerçeve. Küçük bir çekirdek, devasa bir ekosistem. Yığınız "
    "üzerinde tam denetim istediğinizde biçilmiş kaftandır."
),

"web.topic2.title": "Streamlit — Dakikalar İçinde Veri Uygulamaları",
"web.topic2.body": (
    "Bir Python betiğini HTML ya da JS yazmadan web uygulamasına çevirin. "
    "Makine öğrenmesi tanıtımları, gösterge panoları ve şirket içi araçlar "
    "için mükemmeldir."
),

"web.topic3.title": "httpx — Modern HTTP İstemcisi",
"web.topic3.body": (
    "requests'in halefi. Aynı dost canlısı arayüz, üstüne eşzamansız destek "
    "ve HTTP/2. Betikler, kazıyıcılar ve API istemcileri için kullanın."
),

"web.topic4.title": "Django — Tam Yığın Web Çerçevesi",
"web.topic4.body": (
    "Django, Python'un her şey dahil web çerçevesidir. ORM, yönetim paneli, "
    "kimlik doğrulama, formlar ve şablon motoru hazır gelir. İçerik "
    "siteleri, gösterge panoları ve veritabanı destekli bir web uygulamasına "
    "hızlıca ihtiyaç duyan her proje için mükemmeldir."
),
"web.topic4.tip": (
    "Django proje yapısı:\n"
    "  myproject/\n"
    "    manage.py\n"
    "    myproject/settings.py\n"
    "    myapp/models.py     <- veritabanı tabloları\n"
    "    myapp/views.py      <- istek işleyiciler\n"
    "    myapp/urls.py       <- URL yönlendirme\n"
    "    myapp/templates/    <- HTML şablonları\n"
    "\n"
    "Temel komutlar:\n"
    "  django-admin startproject mysite\n"
    "  python manage.py startapp blog\n"
    "  python manage.py makemigrations\n"
    "  python manage.py migrate\n"
    "  python manage.py runserver"
),

"web.topic5.title": "WebSocket ve Gerçek Zamanlı Uygulamalar",
"web.topic5.body": (
    "WebSocket, tarayıcı ile sunucu arasında kalıcı ve çift yönlü bir "
    "bağlantı sağlar. Canlı gösterge panoları, sohbet uygulamaları, ortak "
    "çalışma araçları ve akan makine öğrenmesi sonuçları için kullanın. "
    "FastAPI WebSocket'i doğrudan destekler. Ölçeklendirme için websockets "
    "ya da socket.io kullanın."
),

"web.topic6.title": "REST API Tasarımında İyi Uygulamalar",
"web.topic6.body": (
    "İyi tasarlanmış bir REST API, HTTP yöntemlerini doğru kullanır, tutarlı "
    "JSON döndürür ve doğru durum kodlarıyla hata mesajları içerir. Bu "
    "kalıplar API'nizi öngörülebilir ve kullanımı kolay kılar."
),
"web.topic6.tip": (
    "HTTP yöntemleri:\n"
    "  GET    /items          tüm öğeleri listele\n"
    "  GET    /items/{id}     tek öğe getir\n"
    "  POST   /items          yeni öğe oluştur\n"
    "  PUT    /items/{id}     öğeyi değiştir\n"
    "  PATCH  /items/{id}     alanları güncelle\n"
    "  DELETE /items/{id}     öğeyi sil\n"
    "\n"
    "Durum kodları:\n"
    "  200 OK        201 Oluşturuldu    204 İçerik Yok\n"
    "  400 Hatalı İstek  401 Yetkisiz  404 Bulunamadı\n"
    "  422 Doğrulama Hatası  500 Sunucu Hatası"
),

"web.topic7.title": "Celery — Arka Plan Görevleri ve İş Kuyrukları",
"web.topic7.body": (
    "Celery, Python görevlerini arka planda eşzamansız çalıştırır. E-posta "
    "göndermek, görüntü işlemek, makine öğrenmesi çıkarımı yapmak, yavaş "
    "API'leri çağırmak — bunları Celery işçilerine devredin ki web sunucunuz "
    "tepkili kalsın. Mesaj aracı olarak Redis ya da RabbitMQ kullanır."
),
"web.topic7.tip": (
    "Celery iş akışı:\n"
    "  1. Görevi @celery.task dekoratörüyle tanımlayın\n"
    "  2. Web görünümünüzden task.delay(args) çağırın\n"
    "  3. Celery işçisi görevi alır ve çalıştırır\n"
    "  4. Sonuç arka uçta saklanır (Redis/VT)\n"
    "\n"
    "İşçiyi başlatın:\n"
    "  celery -A myapp worker --loglevel=info\n"
    "\n"
    "Görevleri izleyin:\n"
    "  celery -A myapp flower  (web panosu)"
),

# ══════════════════════════════════════════════════════════════════════════
# testing
# ══════════════════════════════════════════════════════════════════════════
"testing.title": "Test ve Kod Kalitesi",
"testing.desc": "pytest, mypy, ruff, pre-commit — güvenle yayınlayın",

"testing.topic0.title": "pytest — Test Standardı",
"testing.topic0.body": (
    "unittest'ten daha yalın; güçlü fixture'ları ve eklentileri vardır. Her "
    "Python projesinde beklenen test aracıdır."
),

"testing.topic1.title": "ruff — Yıldırım Hızında Linter",
"testing.topic1.body": (
    "Rust ile yazılmıştır, flake8/pylint'ten 10-100 kat hızlıdır. "
    "Biçimlendirmeyi de yapar (Black yerine doğrudan geçer) ve sorunların "
    "çoğunu kendiliğinden düzeltir."
),

"testing.topic2.title": "mypy — Statik Tür Denetimi",
"testing.topic2.body": (
    "Tür hatalarını çalıştırmadan önce yakalar. Python'un tür ipuçları dış "
    "kazanır — None çözümlemelerini, yanlış argüman türlerini ve dahasını "
    "derleme anında bulun."
),

"testing.topic3.title": "pre-commit — Otomatik Git Kancaları",
"testing.topic3.body": (
    "Her git commit öncesinde ruff, mypy ve diğer denetimleri kendiliğinden "
    "çalıştırın. Bir daha yanlışlıkla biçimlenmemiş kod göndermeyin."
),

"testing.topic4.title": "pytest — Fixture ve Parametrize",
"testing.topic4.body": (
    "pytest fixture'ları hazırlık kodunu testler arasında paylaşır. "
    "@pytest.mark.parametrize aynı testi birçok girdiyle kendiliğinden "
    "çalıştırır. İkisi birlikte test tekrarını ortadan kaldırır ve test "
    "takımınızı yalın tutar."
),

"testing.topic5.title": "Hypothesis — Özellik Tabanlı Test",
"testing.topic5.body": (
    "Belirli test durumları yazmak yerine Hypothesis yüzlerce rastgele girdi "
    "üretir ve aklınızdan bile geçmeyen üçdurumları bulur. Özellikle "
    "bir-eksik hatalarını, taşma hatalarını ve kodlama sorunlarını bulmakta "
    "çok güçlüdür."
),

"testing.topic6.title": "GitHub Actions ile CI/CD",
"testing.topic6.body": (
    "GitHub Actions testlerinizi her gönderimde ve her çekme isteğinde "
    "kendiliğinden çalıştırır. .github/workflows/ içinde bir iş akışı YAML "
    "dosyası tanımlayın; GitHub bunu kendi sunucularında ücretsiz "
    "çalıştırır. Hataları main'e ulaşmadan yakalayın."
),

"testing.topic7.title": "Kod Kapsamı — Neyi Ölçmeli",
"testing.topic7.body": (
    "Kapsam, testler sırasında kodunuzun hangi satırlarının çalıştığını "
    "ölçer. Yüksek kapsam hatasız kod güvencesi vermez ama hangi bölümlerin "
    "test edilmediğini gösterir. Kritik iş mantığında %80 ve üstünü "
    "hedefleyin; her şeyde %100 kapsam genelde gereğinden fazladır."
),
"testing.topic7.tip": (
    "pytest-cov komutları:\n"
    "  pytest --cov=src                  temel rapor\n"
    "  pytest --cov=src --cov-report=html  HTML rapor\n"
    "  pytest --cov=src --cov-fail-under=80  %80 altında başarısız say\n"
    "\n"
    "Nereye odaklanmalı:\n"
    "  - Çekirdek iş mantığı: %90+ hedefleyin\n"
    "  - Hata yönetimi yolları: çoğu zaman test edilmez\n"
    "  - Yardımcı fonksiyonlar: %100'e ulaşmak kolaydır\n"
    "  - Arayüz kodu: test etmesi zor, önceliği düşük"
),

# ══════════════════════════════════════════════════════════════════════════
# automation
# ══════════════════════════════════════════════════════════════════════════
"automation.title": "Otomasyon ve DevOps",
"automation.desc": "Betikler, görevler, zamanlama, yayına alma",

"automation.topic0.title": "pathlib — Modern Dosya Yolları",
"automation.topic0.body": (
    "os.path.join'i unutun! pathlib, dosya ve dizinlerle çalışmanın modern, "
    "nesne yönelimli yoludur — varsayılan olarak çapraz platformdur."
),

"automation.topic1.title": "Click — Güzel Komut Satırı Araçları",
"automation.topic1.body": (
    "Komut satırı araçlarını dekoratörlerle geliştirin. Kendiliğinden yardım "
    "ekranları, argüman çözümleme, iç içe komutlar — hepsi okunaklı kalarak."
),

"automation.topic2.title": "Rich — Güzel Terminal Çıktısı",
"automation.topic2.body": (
    "İlerleme çubukları, tablolar, söz dizimi renklendirilmiş kod, markdown, "
    "hata izleri — hepsi terminalinizde göz alıcı. Betikleriniz bu kadar "
    "güzel görünmeyi hak ediyor."
),

"automation.topic3.title": "Selenium / Playwright — Tarayıcı Otomasyonu",
"automation.topic3.body": (
    "Kazıyma, test ya da botlar için web tarayıcılarını otomatikleştirin. "
    "Playwright modern seçimdir — Selenium'dan hem daha hızlı hem daha "
    "güvenilir."
),

"automation.topic4.title": "subprocess — Sistem Komutlarını Çalıştırma",
"automation.topic4.body": (
    "subprocess, Python'dan kabuk komutları çalıştırır ve çıktılarını "
    "yakalar. Dış araçları çağırmak, betik çalıştırmak, dosyaları komut "
    "satırı araçlarıyla işlemek ya da sistem yönetimi görevlerini "
    "otomatikleştirmek için kullanın."
),

"automation.topic5.title": "Docker + Python — Uygulamaları Kapsayıcılaştırma",
"automation.topic5.body": (
    "Docker, Python uygulamanızı ve tüm bağımlılıklarını her yerde aynı "
    "çalışan bir kapsayıcıya paketler. Artık 'benim makinemde çalışıyor' "
    "yok. Bir Dockerfile yazın, imge oluşturun ve istediğiniz yere dağıtın."
),
"automation.topic5.tip": (
    "Docker ipuçları:\n"
    "  python:3.12-slim    python:3.12'den daha küçük imge\n"
    "  .dockerignore       .venv, __pycache__, .git'i dışla\n"
    "  --no-cache-dir      daha küçük imge (pip önbelleği yok)\n"
    "  docker compose up   çok kapsayıcılı uygulamaları çalıştır"
),

"automation.topic6.title": "schedule ve APScheduler — Görev Zamanlama",
"automation.topic6.body": (
    "Python fonksiyonlarını zamanlanmış çalıştırın: her dakika, her gün "
    "09:00'da, her Pazartesi. schedule basit ve eşsüremlidir. APScheduler "
    "ise cron ifadeleri ve kalıcı iş deposuyla daha güçlüdür."
),

"automation.topic7.title": "Fabric ve Paramiko — Uzaktan Otomasyon",
"automation.topic7.body": (
    "Fabric, Python kodunu ve kabuk komutlarını SSH üzerinden uzak "
    "sunucularda çalıştırır. Tek bir Python betiğinden yayına almaları "
    "otomatikleştirin, veritabanı göçleri çalıştırın, servisleri yeniden "
    "başlatın ve sunucuları yönetin — Ansible ya da Bash gerekmez."
),

# ══════════════════════════════════════════════════════════════════════════
# rust
# ══════════════════════════════════════════════════════════════════════════
"rust.title": "Rust ↔ Python",
"rust.desc": "PyO3, maturin — Python'u Rust ile hızlandırın",

"rust.topic0.title": "PyO3 — Python için Rust Eklentileri",
"rust.topic0.body": (
    "Yerel Python eklentilerini Rust ile yazın. 10-100 kat hızlanma, GIL "
    "kısıtı yok, tam Python API erişimi. polars, pydantic v2 ve ruff "
    "tarafından kullanılır."
),

"rust.topic1.title": "maturin — Rust Wheel'leri Derleyin ve Yayınlayın",
"rust.topic1.body": (
    "PyO3 eklentilerini derlemek için resmi araç. Tek komutla manylinux, "
    "macOS ve Windows wheel'leri oluşturur. PyPI'ya yayınlamayı da üstlenir."
),

"rust.topic2.title": "uv — Rust Destekli Paket Yöneticisi",
"rust.topic2.body": (
    "Astral'dan (ruff, PyOxidizer ekibi). pip'ten 10-100 kat hızlı. "
    "Bağımlılıkları dakikalar yerine milisaniyeler içinde çözen, doğrudan "
    "yerine geçen bir araç."
),

"rust.topic3.title": "Maturin — Rust Eklentilerini Derleyin ve Yayınlayın",
"rust.topic3.body": (
    "Maturin, PyO3 projelerini derler ve PyPI'ya yayınlar. Tek komut Linux, "
    "macOS ve Windows için wheel'ler oluşturur. Rust kodundan `pip "
    "install`'a giden en kısa yol."
),

"rust.topic4.title": "cffi ve ctypes — Python'dan C/C++ Çağırma",
"rust.topic4.body": (
    "Her şey Rust gerektirmez. ctypes standart kütüphanededir, cffi daha "
    "kullanışlıdır. İkisi de derlenmiş C kütüphanelerini sarmalayıcı "
    "yazmadan çağırmanızı sağlar — eski kod tabanları için çok elverişlidir."
),

"rust.topic5.title": "Polars — Rust Destekli DataFrame",
"rust.topic5.body": (
    "Polars, Rust ile yazılmış bir DataFrame kütüphanesidir — büyük veri "
    "kümelerinde genellikle pandas'tan 5–50 kat hızlıdır. Tembel "
    "değerlendirme bir sorgu planı kurar ve çalıştırmadan önce eniyiler."
),

"rust.topic6.title": "Ruff — Rust Destekli Python Linter",
"rust.topic6.body": (
    "Ruff; flake8, isort, pyupgrade ve diğerlerinin yerine geçer — Rust ile "
    "yazıldığı için 10–100 kat hızlıdır. pyproject.toml içinde "
    "yapılandırılır, CI dostudur ve düzenleyicilerle tümlesiktir."
),

# ══════════════════════════════════════════════════════════════════════════
# tools
# ══════════════════════════════════════════════════════════════════════════
"tools.title": "Geliştirme Araçları",
"tools.desc": (
    "Biçimlendiriciler, linterlar, hata ayıklayıcılar, profilleyiciler"
),

"tools.topic0.title": "black — Ödün Vermeyen Biçimlendirici",
"tools.topic0.body": (
    "Kodunuzu sıfır yapılandırmayla biçimlendirin. Python topluluğunun "
    "standardı — ruff-format'in uyumlu olduğu araç."
),

"tools.topic1.title": "icecream — print()'ten İyisi",
"tools.topic1.body": (
    "`print(f'x={x}')` yerine `ic(x)` yazın. Değişken adlarını kendiliğinden "
    "algılar, renk ekler, dosya ve satır bilgisini gösterir. Hata ayıklama "
    "akışınız size teşekkür edecek."
),

"tools.topic2.title": "py-spy — Çalışan Python'u Profilleyin",
"tools.topic2.body": (
    "Herhangi bir Python sürecine bağlanabilen örneklemeli profilleyici — "
    "kod değişikliği gerektirmez. Üretimde çalışır, darboğazları saniyeler "
    "içinde bulur."
),

"tools.topic3.title": "Poetry ve uv — Modern Bağımlılık Yönetimi",
"tools.topic3.body": (
    "pip'in ötesinde: bu araçlar kilit dosyalarını, sanal ortamları ve "
    "yayınlamayı tek elden yönetir. Poetry olgun, uv ise hızlı yeni gelen."
),

"tools.topic4.title": "rich — Güzel Terminal Çıktısı",
"tools.topic4.body": (
    "rich; renkler, tablolar, ilerleme çubukları ve söz dizimi "
    "renklendirmesiyle terminal çıktısını güzelleştirir."
),

"tools.topic5.title": "Loguru — Daha İyi Günlükleme",
"tools.topic5.body": (
    "Loguru, Python'un logging modülünün yerine daha yalın bir arayüz koyar. "
    "Renkli çıktı, dosya döndürme ve kendiliğinden hata izleri."
),

"tools.topic6.title": "Typer — Tür İpuçlarından Komut Satırı",
"tools.topic6.body": (
    "Typer, Python tür ipuçlarından komut satırı araçları kurar. "
    "Türlendirilmiş bir fonksiyon yazın; Typer --help ekranını ve argüman "
    "çözümlemesini üretsin."
),

"tools.topic7.title": "dotenv — Sırları Güvenle Yönetin",
"tools.topic7.body": (
    "API anahtarlarını asla koda gömüleyin. Onları bir .env dosyasında "
    "saklayın, python-dotenv ile yükleyin ve .env'i .gitignore'a ekleyin."
),

# ══════════════════════════════════════════════════════════════════════════
# core_libs
# ══════════════════════════════════════════════════════════════════════════
"core_libs.title": "Temel Kütüphaneler",
"core_libs.desc": "NumPy, Pandas, Matplotlib, Seaborn, Plotly, Requests, Pillow",

"core_libs.topic0.title": "NumPy — Diziler ve Vektörleştirilmiş Matematik",
"core_libs.topic0.body": (
    "NumPy, bilimsel Python'un temelidir. ndarray size saf Python söz "
    "diziminde C hızında dizi işlemleri verir. Yayma (broadcasting), farklı "
    "biçimdeki diziler üzerinde döngüye gerek kalmadan işlem yapmanızı "
    "sağlar."
),

"core_libs.topic1.title": "Pandas — DataFrame ve Veri Düzenleme",
"core_libs.topic1.body": (
    "Pandas, Python'un Excel'idir — ama programlanabilir. DataFrame, "
    "etiketli satır ve sütunları olan bir tablodur. Tablo verilerini "
    "dakikalar içinde yükleyin, temizleyin, dönüştürün, birleştirin ve "
    "çözümleyin."
),

"core_libs.topic2.title": "Matplotlib — Grafik Temelleri",
"core_libs.topic2.body": (
    "Matplotlib, Python görselleştirmesinin temel taşıdır. Her piksel "
    "üzerinde tam denetim — eksenler, işaretler, renkler, açıklamalar. "
    "pyplot, hızlı grafikler için MATLAB benzeri bir arayüz sunar."
),

"core_libs.topic3.title": "Seaborn — İstatistiksel Görselleştirme",
"core_libs.topic3.body": (
    "Seaborn, Matplotlib üzerine güzel varsayılanlar ve istatistiksel "
    "grafikler için üst düzey fonksiyonlar ekler. Isı haritaları, keman "
    "grafikleri, çift grafikleri — her biri tek satır."
),

"core_libs.topic4.title": "Plotly — Etkileşimli Grafikler",
"core_libs.topic4.body": (
    "Plotly, yakınlaştırılabilen, kaydırılabilen ve imlecle bilgi gösteren "
    "etkileşimli grafikler oluşturur. plotly.express üst düzey arayüzdür — "
    "çoğu grafik türü için tek satır yeter. Jupyter'de, tarayıcılarda ve "
    "Dash uygulamalarında çalışır."
),

"core_libs.topic5.title": "Requests — İnsanlar için HTTP",
"core_libs.topic5.body": (
    "En çok indirilen Python paketi. GET, POST, kimlik doğrulama, oturumlar, "
    "zaman aşımları — hepsi temiz bir arayüzle. Eşzamansız HTTP için httpx "
    "kullanın."
),

"core_libs.topic6.title": "Pillow — Görüntü İşleme",
"core_libs.topic6.body": (
    "Pillow (PIL çatallanması) görüntüleri açar, düzenler ve kaydeder. "
    "Yeniden boyutlandırma, kırpma, döndürme, süzme, metin yazma — hepsi "
    "ImageMagick olmadan."
),

"core_libs.topic7.title": "rich — Güzel Terminal Çıktısı",
"core_libs.topic7.body": (
    "rich; renkler, tablolar, ilerleme çubukları, söz dizimi renklendirilmiş "
    "kod ve markdown gösterimiyle terminal çıktısını güzelleştirir. Çirkin "
    "print() çağrılarını rich.print() ile değiştirin, anında fark görün."
),

"core_libs.topic8.title": "Loguru — Daha İyi Günlükleme",
"core_libs.topic8.body": (
    "Loguru, Python'un standart logging modülünün yerine çok daha yalın bir "
    "arayüz koyar. Renkli çıktı, dosya döndürme, yapılandırılmış günlükler "
    "ve hata izleri — hepsi tek satırlık kurulumla."
),

"core_libs.topic9.title": "Typer — Tür İpuçlarıyla Komut Satırı Uygulamaları",
"core_libs.topic9.body": (
    "Typer, Python tür ipuçlarından komut satırı arayüzleri kurar. "
    "Türlendirilmiş parametreleri olan bir fonksiyon yazın — Typer --help "
    "ekranını, argüman çözümlemesini ve sekme tamamlamayı kendiliğinden "
    "üretir. Click üzerine kuruludur."
),

"core_libs.topic10.title": "dotenv — Ortam Değişkenleri",
"core_libs.topic10.body": (
    "Sırları (API anahtarları, parolalar, veritabanı adresleri) asla "
    "kodunuza gömüleyin. Onları bir .env dosyasında saklayın, python-dotenv "
    "ile yükleyin ve .env'i .gitignore'a ekleyin. Bu kalıp hem geliştirmede "
    "hem üretimde çalışır."
),

# ══════════════════════════════════════════════════════════════════════════
# finance
# ══════════════════════════════════════════════════════════════════════════
"finance.title": "Veri ve Finans",
"finance.desc": "yfinance, pandas-ta, Prophet, ARIMA, portföy çözümlemesi",

"finance.topic0.title": "yfinance — Hisse ve Piyasa Verişi",
"finance.topic0.body": (
    "yfinance; Yahoo Finance'ten geçmiş OHLCV verilerini, temettüleri, "
    "bölünmeleri ve şirket bilgilerini indirir. Ücretsizdir, API anahtarı "
    "gerektirmez."
),

"finance.topic1.title": "Zaman Serisi — ARIMA ve Öngörü",
"finance.topic1.body": (
    "ARIMA (Özbağlanımlı Bütünleşik Hareketli Ortalama), zaman serisi "
    "öngörüsüne klasik yaklaşımdır. statsmodels; ARIMA, SARIMA ve SARIMAX "
    "sunar."
),

"finance.topic2.title": "Prophet — Facebook'un Öngörü Aracı",
"finance.topic2.body": (
    "Prophet; tatilleri, mevsimselliği ve eksik verileri kendiliğinden "
    "işler. İş dünyası zaman serilerinde (satış, trafik, talep) çok iyi "
    "çalışır. ds (tarih) ve y (değer) sütunları olan bir DataFrame ister."
),

"finance.topic3.title": "Portföy Çözümlemesi ve Risk Ölçütleri",
"finance.topic3.body": (
    "Sharpe oranı, maksimum düşüş, riske maruz değer (VaR), korelasyon — bir "
    "portföyü değerlendirmek için gerekli temel ölçütler. Saf Python/pandas, "
    "ücretli veri gerekmez."
),

"finance.topic4.title": "pandas-ta ile Teknik Çözümleme",
"finance.topic4.body": (
    "pandas-ta, 130'dan fazla teknik göstergeyi DataFrame metodu olarak "
    "ekler. RSI, MACD, Bollinger Bantları, EMA — her biri tek satır. Tam "
    "alım satım sinyali hatları kurmak için yfinance ile birlikte kullanın."
),

"finance.topic5.title": "Bir Alım Satım Stratejisini Geriye Dönük Test Etme",
"finance.topic5.body": (
    "Geriye dönük test, bir stratejinin geçmiş veride nasıl sonuç vereceğini "
    "denetler. İleriye bakış yanlılığına (yanlışlıkla gelecek veriyi "
    "kullanmak) ve aşırı uyuma her zaman dikkat edin. Geçmiş veride çalışan "
    "bir strateji gelecekte de çalışacak demek değildir."
),

"finance.topic6.title": "darts — Zaman Serisini Kolaylaştırın",
"finance.topic6.body": (
    "darts bütünleşik bir zaman serisi kütüphanesidir: ARIMA, Prophet, "
    "N-BEATS, Transformer ve 30'dan fazla model aynı arayüzü paylaşır. "
    "Herhangi bir modeli .fit(series) ile eğitin, .predict(n) ile öngörü "
    "alın."
),

"finance.topic7.title": "QuantStats — Portföy Performans Raporu",
"finance.topic7.body": (
    "QuantStats profesyonel portföy performans raporları üretir. Tek "
    "fonksiyon çağrısı tam bir rapor oluşturur: Sharpe, Sortino, maksimum "
    "düşüş, aylık getiri ısı haritası, hareketli ölçütler — bir nicelikçinin "
    "ihtiyaç duyduğu her şey."
),

# ══════════════════════════════════════════════════════════════════════════
# llm
# ══════════════════════════════════════════════════════════════════════════
"llm.title": "Yapay Zeka / LLM",
"llm.desc": "OpenAI, Ollama, LangChain, HuggingFace, gömüler, RAG",

"llm.topic0.title": "OpenAI API — Sohbet Tamamlamaları",
"llm.topic0.body": (
    "OpenAI Python SDK'si GPT-4o, o1 ve diğerlerini çağırmanızı sağlar. "
    "Sohbet tamamlamaları, akış, fonksiyon çağırma, görme — hepsi temiz bir "
    "arayüzde. Ortamınızda OPENAI_API_KEY tanımlayın."
),

"llm.topic1.title": "Ollama — LLM'leri Yerelde Çalıştırın",
"llm.topic1.body": (
    "Ollama, açık kaynak büyük dil modellerini (Llama 3, Mistral, Phi-3, "
    "Gemma) kendi makinenizde çalıştırır — API anahtarı yok, bulut yok, "
    "maliyet yok. Python SDK'si geçişi kolaylaştırmak için OpenAI API'sini "
    "yansıtır."
),

"llm.topic2.title": "Gömüler ve Anlamsal Arama",
"llm.topic2.body": (
    "Gömüler (embedding) metni vektöre çevirir. Benzer anlam = benzer "
    "vektör. Yerel gömüler için sentence-transformers kullanın, sonra ilgili "
    "belgeleri bulmak için kosinüs benzerliği ya da bir vektör veritabanı "
    "kullanın."
),

"llm.topic3.title": "RAG — Getirmeyle Zenginleştirilmiş Üretim",
"llm.topic3.body": (
    "RAG, LLM yanıtlarını kendi belgelerinize dayandırır. Belgeleri "
    "parçalayın, gömün, vektör veritabanında saklayın, ilgili parçaları "
    "getirin ve soruyla birlikte LLM'e gönderin. Uydurmayı çarpıcı biçimde "
    "azaltır."
),

"llm.topic4.title": "HuggingFace Transformers — Yerel Modeller",
"llm.topic4.body": (
    "HuggingFace 500.000'den fazla modeli barındırır. transformers "
    "kütüphanesi bunları yerelde çalıştırmanızı sağlar: metin üretimi, "
    "sınıflandırma, varlık tanıma, özetleme, çeviri."
),

"llm.topic5.title": "LangChain — LLM Uygulama Çerçevesi",
"llm.topic5.body": (
    "LangChain istemleri, modelleri, araçları ve belleği zincirler. Sohbet "
    "botları, belge soru yanıt sistemleri, etmenler ve hatlar kurun. OpenAI, "
    "Ollama, Anthropic ve 50'den fazla sağlayıcıyla çalışır."
),

"llm.topic6.title": "İstem Mühendisliğinde İyi Uygulamalar",
"llm.topic6.body": (
    "İsteminizi nasıl ifade ettiğiniz, LLM çıktısının kalitesini çarpıcı "
    "biçimde etkiler. İyi istemler belirgindir, örnek verir, çıktı biçimini "
    "tanımlar ve bağlamı belirler. Kötü istemler genel geçer ve hedef dışı "
    "yanıtlar alır."
),

"llm.topic7.title": "Vektör Veritabanları — ChromaDB ve Pinecone",
"llm.topic7.body": (
    "Vektör veritabanları gömüleri verimli saklar ve arar. Tam değer "
    "eşleştiren sıradan veritabanlarının aksine, vektör veritabanları "
    "anlamca benzer öğeleri bulur. ChromaDB yerelde Python içinde çalışır. "
    "Pinecone ve Weaviate bulut barındırmalıdır."
),

# ══════════════════════════════════════════════════════════════════════════
# ai_concepts
# ══════════════════════════════════════════════════════════════════════════
"ai_concepts.title": "Yapay Zeka Kavramları",
"ai_concepts.desc": (
    "Makine öğrenmesi, derin öğrenme, Transformer ve zaman serisi — görsel "
    "hızlandırılmış dersler"
),

"ai_concepts.topic0.title": "Makine Öğrenmesi 101",
"ai_concepts.topic0.body": (
    "**Makine öğrenmesi** = elle yazılmış kuralları izlemek yerine veriden "
    "örüntü öğrenen programlar.\n"
    "\n"
    "Üç ana yaklaşım:\n"
    "• **Gözetimli** — etiketli örneklerden öğrenir (istenmeyen posta / "
    "değil)\n"
    "• **Gözetimsiz** — etiketsiz veride yapı bulur (kümeleme)\n"
    "• **Pekiştirmeli** — deneme ve ödülle öğrenir (oyun etmenleri, robotik)"
),
"ai_concepts.topic0.tip": (
    "Altın kural: **verinizi ayırın** — bir kısmında eğitin, görülmemiş "
    "veride değerlendirin. Yalnızca eğitim kümesini ezberleyen bir model "
    "*aşırı uyum* gösteriyordur."
),

"ai_concepts.topic1.title": "Yapay Sinir Ağları ve Derin Öğrenme",
"ai_concepts.topic1.body": (
    "**Yapay sinir ağı**, basit birimlerden (nöron) oluşan katmanları üst "
    "üste yığar. Her katman girdisini dönüştürür; derinlik, ağın hiyerarşik "
    "özellikler öğrenmesini sağlar (kenarlar → şekiller → nesneler).\n"
    "\n"
    "Eğitim = **geri yayılım**: yitimi hesapla, gradyanları geriye akıt, her "
    "ağırlığı birazcık oynat (gradyan inişi)."
),
"ai_concepts.topic1.tip": (
    "Küçük başlayın. Temiz veride 2 katmanlı bir ağ, dağınık veride 50 "
    "katmanlı ağı geride bırakır. **GPU önemlidir**: eğitim matris "
    "matematiğidir — donanım rehberliği için Yerel LLM konularına bakın."
),

"ai_concepts.topic2.title": "CNN ile RNN — Hangi Mimarı Ne Zaman?",
"ai_concepts.topic2.body": (
    "• **CNN** (Evrişimli): girdi üzerinde küçük süzgeçler gezdirir — "
    "**görüntüler** ve ızgara benzeri her veri için mükemmeldir.\n"
    "• **RNN/LSTM** (Yinelemeli): dizileri bellekle adım adım işler — "
    "**metin ve zaman serisi** için klasik seçim (bugün çoğunlukla "
    "Transformer'lar aldı ama bilmeye değer)."
),
"ai_concepts.topic2.tip": (
    "Genel kural (2026): görüntüler → CNN ya da Vision Transformer; "
    "metin/diziler → Transformer; kısıtlı kaynakla küçük sıralı veri → LSTM "
    "hala uygun."
),

"ai_concepts.topic3.title": "Transformer'lar ve Dikkat",
"ai_concepts.topic3.body": (
    "**Transformer** (2017, *Attention Is All You Need*) yinelemenin yerine "
    "**öz-dikkati** koydu: her simge aynı anda diğer tüm simgelere bakar ve "
    "*neyin önemli olduğuna* karar verir.\n"
    "\n"
    "Neden kazandı: paralel eğitim (adım adım değil), uzun erimli bağlam ve "
    "ölçeklenebilirlik — GPT, Claude, LLaMA hepsi Transformer'dir."
),
"ai_concepts.topic3.tip": (
    "**Simgeler ≠ kelimeler** — metin alt kelime parçalarına bölünür. Bağlam "
    "penceresi, modelin aynı anda bakabildiği simge sayısıdır. Kullandığınız "
    "her LLM'in arkasındaki mimarı budur."
),

"ai_concepts.topic4.title": "LLM'ler — Ön Eğitim, İnce Ayar, RAG",
"ai_concepts.topic4.body": (
    "**Büyük dil modeli**, bir sonraki simgeyi tahmin etmek üzere ınternet "
    "ölçeğinde metinle eğitilmiş devasa bir Transformer'dir.\n"
    "\n"
    "Birini *kendi* probleminize uyarlamanın üç yolu:\n"
    "1. **İstemleme** — iyi sorun (en ucuzu)\n"
    "2. **RAG** — belgelerinizi getirin, isteme yerleştirin\n"
    "3. **İnce ayar** (LoRA/QLoRA) — ağırlıkları gerçekten güncelleyin"
),
"ai_concepts.topic4.tip": (
    "Yerelde mi çalıştırıyorsunuz? **Her şeyi VRAM belirler**: 7B "
    "nicemlenmiş ≈ 6-8 GB, 70B için birden fazla GPU gerekir. Tek tıkla "
    "başlamak için Ollama başlatıcı kartına bakın."
),

"ai_concepts.topic5.title": "Zaman Serisi Öngörüsü",
"ai_concepts.topic5.body": (
    "**Zaman serisi** = zaman sırası olan veri (satış, algılayıcı, fiyat). "
    "Sıra önemlidir — bu yüzden alışılmış rastgele eğitim/test ayrımı "
    "**yanlıştır**.\n"
    "\n"
    "Klasik ayrıştırma: **Eğilim + Mevsimsellik + Artık**. Modeller: "
    "ARIMA/Prophet (klasik), gecikme öznitelikleri üzerinde gradyan artırma "
    "ya da çok serili büyük veri için Transformer'lar."
),
"ai_concepts.topic5.tip": (
    "Önce her zaman **saf taban çizgisini** geçin (yarın = bugün). "
    "Gösterişli modellerin çoğu bunu başaramaz. Gecikme öznitelikleri + "
    "LightGBM acımasız derecede güçlü bir başlangıçtır."
),

# ══════════════════════════════════════════════════════════════════════════
# async_concurrency
# ══════════════════════════════════════════════════════════════════════════
"async_concurrency.title": "Eşzamansızlık ve Eşzamanlılık",
"async_concurrency.desc": (
    "asyncio, eşzamansız HTTP ve G/C ağırlıklı işler için arka plan "
    "kuyrukları"
),

"async_concurrency.topic0.title": "async / await — Temeller",
"async_concurrency.topic0.body": (
    "Eşzamansızlık, tek bir iş parçacığının binlerce G/C ağırlıklı işi (ağ, "
    "disk) her bekleme anında geçiş yaparak idare etmesini sağlar. `async "
    "def` bir yordam tanımlar; `await` yavaş bir çağrı çalışırken denetimi "
    "bırakır. Bu, iş parçacığı olmadan eşzamanlılıktır — alışılmış "
    "durumlarda kilit gerekmez."
),
"async_concurrency.topic0.tip": (
    "Genel kural: eşzamansızlık G/C ağırlıklı işlerde (çok sayıda ağ "
    "çağrısı) parlar. İşlemci ağırlıklı işler için multiprocessing kullanın "
    "— async işe yaramaz."
),

"async_concurrency.topic1.title": "HTTPX ve aiohttp — Eşzamansız HTTP",
"async_concurrency.topic1.body": (
    "100 API çağrısını tek tek yapmak yavaştır, çünkü her biri bir öncekini "
    "bekler. Eşzamansız HTTP istemcileri bunları eşzamanlı başlatır. HTTPX, "
    "requests benzeri bir arayüzü eşzamansız destekle sunar; aiohttp ise "
    "savaşta sınanmış, eşzamansız doğmuş istemci/sunucudur."
),
"async_concurrency.topic1.tip": (
    "Çok sayıda istek için TEK bir AsyncClient'i yeniden kullanın — bağlantı "
    "havuzu tutar. Her istek için yeni istemci oluşturmak bu kazancı boşa "
    "harcar."
),

"async_concurrency.topic2.title": "Celery — Arka Plan Görev Kuyruğu",
"async_concurrency.topic2.body": (
    "Bir web isteği yavaş bir işi tetiklediğinde (e-posta gönderme, video "
    "işleme) kullanıcıyı bekletmezsiniz. Celery o işi bir kuyruğa koyar; "
    "işçi süreçler arka planda alır. Mesajları bir aracı (Redis/RabbitMQ) "
    "taşır."
),
"async_concurrency.topic2.tip": (
    "Önce aracıyı başlatın (en kolayı Redis). Kuyruğa koymak için "
    "`.delay(args)` kullanın; sonuç gerekiyorsa dönen AsyncResult ile "
    "denetleyin."
),

# ══════════════════════════════════════════════════════════════════════════
# web_scraping
# ══════════════════════════════════════════════════════════════════════════
"web_scraping.title": "Web Kazıyma",
"web_scraping.desc": (
    "HTML çözümleme, ölçekli tarama ve JavaScript ağırlıklı sayfalar"
),

"web_scraping.topic0.title": "BeautifulSoup — HTML Çözümleme",
"web_scraping.topic0.body": (
    "BeautifulSoup dağınık HTML'i gezilebilir bir ağaca çevirir. Sayfayı "
    "requests ile getirin, sonra öğeleri etikete, sınıfa ya da CSS seçiciye "
    "göre bulun. Tek seferlik kazımalar ve küçük betikler için mükemmeldir."
),
"web_scraping.topic0.tip": (
    "CSS seçicileri için `select()` kullanın (tarayıcıdaki gibi). Ölçekli "
    "kazıma yapmadan önce her zaman sitenin robots.txt dosyasını ve kullanım "
    "koşullarını denetleyin."
),

"web_scraping.topic1.title": "Scrapy — Üretim Düzeyinde Tarama",
"web_scraping.topic1.body": (
    "Scrapy büyük taramalar için eksiksiz bir çerçevedir: eşzamanlılık, "
    "yeniden deneme, hız kısma, işleme hatları ve dışa aktarım — requests "
    "ile elle yapmanız gereken her şeyi üstlenir. Öğe üreten ve bağlantıları "
    "izleyen bir Spider yazarsınız."
),
"web_scraping.topic1.tip": (
    "DOWNLOAD_DELAY ayarlayın ve robots.txt dosyasına uyun. Scrapy'nin "
    "AutoThrottle özelliği sunucuya uyum sağlar, böylece engellenmezsiniz."
),

"web_scraping.topic2.title": "Playwright — JavaScript Ağırlıklı Sayfalar",
"web_scraping.topic2.body": (
    "Birçok site içeriği JavaScript ile oluşturur, bu yüzden requests boş "
    "bir kabuk görür. Playwright gerçek bir tarayıcı "
    "(Chromium/Firefox/WebKit) sürer, sayfanın oluşmasını bekler ve son DOM "
    "üzerinde tıklamanıza, yazmanıza ve kazımanıza izin verir."
),
"web_scraping.topic2.tip": (
    "Tarayıcıları indirmek için bir kez `playwright install` çalıştırın. "
    "Hata ayıklarken çalışmasını izlemek için headless=False kullanın."
),

# ══════════════════════════════════════════════════════════════════════════
# data_engineering
# ══════════════════════════════════════════════════════════════════════════
"data_engineering.title": "Veri Mühendisliği",
"data_engineering.desc": (
    "Hızlı DataFrame'ler, süreç içi SQL, sütunlu depolama ve hatlar"
),

"data_engineering.topic0.title": "Polars — Hızlı DataFrame",
"data_engineering.topic0.body": (
    "Polars, Rust ile yazılmış bir DataFrame kütüphanesidir — çoğu zaman "
    "pandas'tan 5-30 kat hızlıdır ve tembel değerlendirme sayesinde "
    "bellekten büyük veri kümeleriyle başa çıkabilir. Arayüz ifade "
    "tabanlıdır; hem temiz okunur hem de kendiliğinden paralelleşir."
),
"data_engineering.topic0.tip": (
    "Tembel çalıştırma için scan_csv/scan_parquet + .collect() kullanın — "
    "Polars tüm sorguyu eniyiler ve belleğe sığmayan veriyi akıtarak işler."
),

"data_engineering.topic1.title": "DuckDB — Verinizin Üzerinde SQL",
"data_engineering.topic1.body": (
    "DuckDB süreç içi bir çözümleme veritabanıdır — 'çözümleme için SQLite' "
    "diye düşünün. CSV, Parquet ya da pandas/Polars DataFrame'lerini "
    "doğrudan SQL ile sorgulayın, kurulacak sunucu yok. Milyonlarca satır "
    "üzerinde toplulaştırmada çok hızlıdır."
),
"data_engineering.topic1.tip": (
    "DuckDB, Parquet'i tembel ve paralel okur — bellekten büyük dosyaları "
    "sorgulayabilirsiniz. Ayrıca pandas/Polars DataFrame'lerine doğrudan "
    "adlarıyla erişir."
),

"data_engineering.topic2.title": "Parquet ve PyArrow — Sütunlu Depolama",
"data_engineering.topic2.body": (
    "CSV yavaş ve kocamandır; Parquet ise sıkıştırılmış, sütunlu bir "
    "biçimdir — belirli sütunları hızla okur ve türleri korur. Arkasındaki "
    "motor PyArrow'dur ve pandas, Polars ile DuckDB bunu ortak kullanır."
),
"data_engineering.topic2.tip": (
    "Sık sık yeniden yüklediğiniz her veri kümesi için CSV yerine Parquet "
    "tercih edin: daha küçük dosyalar, türlü sütunlar ve sütun budama onu "
    "çok daha hızlı kılar."
),

"data_engineering.topic3.title": "Prefect — İş Akışı Düzenlemesi",
"data_engineering.topic3.body": (
    "Veri hatlarının çok adımı olduğunda (çıkar -> temizle -> yükle -> "
    "raporla), Prefect sade Python fonksiyonlarını yeniden deneme, "
    "zamanlama, önbellekleme ve gösterge panosu olan izlenen bir iş akışına "
    "çevirir — eski araçların ağır kurulumu olmadan."
),
"data_engineering.topic3.tip": (
    "Adımları dayanıklı kılmak ve tekrar eden işi atlamak için "
    "@task(retries=3, cache_key_fn=...) ekleyin. `prefect server start` "
    "yerel bir gösterge panosu verir."
),

# ══════════════════════════════════════════════════════════════════════════
# data_ml_apps
# ══════════════════════════════════════════════════════════════════════════
"data_ml_apps.title": "Veri ve Makine Öğrenmesi Uygulamaları",
"data_ml_apps.desc": (
    "JupyterLab, Spyder, Streamlit, Gradio, MLflow, TensorBoard ve dahası"
),

"data_ml_apps.topic0.title": "JupyterLab — Nasıl Kullanılır",
"data_ml_apps.topic0.body": (
    "JupyterLab, not defterleri için tarayıcı tabanlı bir IDE'dir. `jupyter "
    "lab` ile başlatın, http://localhost:8888 adresinde açılır. Arayüzde "
    "solda dosya gezgini, ortada ana çalışma alanı, sağda bağlam paneli "
    "bulunur. Not defterlerini, terminalleri ve CSV görüntüleyicileri yan "
    "yana dizmek için sekmeleri sürükleyin."
),
"data_ml_apps.topic0.tip": (
    "Temel kısayollar (komut kipine geçmek için Esc):\n"
    "  Shift+Enter   Hücreyi çalıştır ve ilerle\n"
    "  B             Alta hücre ekle\n"
    "  D D           Hücreyi sil\n"
    "  M / Y         Markdown / Kod'a geç\n"
    "  Ctrl+Shift+C  Komut paleti"
),

"data_ml_apps.topic1.title": "Spyder IDE — Nasıl Kullanılır",
"data_ml_apps.topic1.body": (
    "Spyder, MATLAB hissi vermek üzere tasarlanmış bilimsel bir Python "
    "IDE'sidir. Değişken Gezgini tüm canlı değişkenleri tablo olarak "
    "gösterir. Betikleri `# %%` ile hücrelere ayırın ve Ctrl+Enter ile "
    "bağımsız çalıştırın. Herhangi bir kodu seçip F9'a basarak yalnızca o "
    "seçimi çalıştırın."
),
"data_ml_apps.topic1.tip": (
    "Kısayollar:\n"
    "  Ctrl+Enter   Geçerli # %% hücresini çalıştır\n"
    "  F5           Tüm dosyayı çalıştır\n"
    "  F9           Seçili kodu çalıştır\n"
    "  Ctrl+I       Seçili fonksiyon için yardım göster\n"
    "  Ctrl+1       Yorum satırına al / çıkar"
),

"data_ml_apps.topic2.title": "Streamlit — Nasıl Kullanılır",
"data_ml_apps.topic2.body": (
    "Streamlit, sade bir Python betiğini HTML yazmadan web uygulamasına "
    "çevirir. Betiğinize `st.slider()`, `st.selectbox()`, `st.line_chart()` "
    "ekleyin. `streamlit run app.py` çalıştırın. Her bileşen etkileşimi "
    "betiği baştan sona kendiliğinden yeniden çalıştırır."
),
"data_ml_apps.topic2.tip": (
    "Streamlit ipuçları:\n"
    "  @st.cache_data          yavaş fonksiyonları önbellekle\n"
    "  st.sidebar.slider()     yan panele ekle\n"
    "  st.columns(3)           yan yana yerleşim\n"
    "  st.session_state        yeniden çalıştırmalar arası veri sakla\n"
    "  Community Cloud = share.streamlit.io'da ücretsiz barındırma"
),

"data_ml_apps.topic3.title": "Gradio — Nasıl Kullanılır",
"data_ml_apps.topic3.body": (
    "Gradio, herhangi bir Python fonksiyonu için dakikalar içinde bir web "
    "arayüzü oluşturur. Girdileri (görüntü, metin, kaydıraç) ve çıktıları "
    "(etiket, grafik, ses) tanımlayın — Gradio arayüzü kendiliğinden kurar. "
    "Tanıtımınızı Hugging Face Spaces üzerinden ücretsiz ve kalıcı olarak "
    "paylaşın."
),
"data_ml_apps.topic3.tip": (
    "Gradio ipuçları:\n"
    "  demo.launch(share=True)   açık URL üret\n"
    "  demo.queue()              çok sayıda kullanıcıyı karşıla\n"
    "  gr.Examples([...])        örnek girdiler ekle\n"
    "  Hugging Face Spaces = ücretsiz kalıcı barındırma"
),

"data_ml_apps.topic4.title": "MLflow — Nasıl Kullanılır",
"data_ml_apps.topic4.body": (
    "MLflow her eğitim koşusunu izler: parametreler, ölçütler, eserler ve "
    "modeller. Koşuları tabloda ya da grafikte karşılaştırmak için `mlflow "
    "ui` ile arayüzü açın. Artık hiçbir sonucu kaybetmezsiniz. MLflow ayrıca "
    "model sürümlemeyi ve REST API olarak yayına almayı da üstlenir."
),
"data_ml_apps.topic4.tip": (
    "MLflow ipuçları:\n"
    "  mlflow ui                   izleme arayüzünü aç\n"
    "  mlflow.autolog()            sklearn/keras/xgboost'u kendiliğinden "
    "günlükle\n"
    "  mlflow.set_experiment(ad)   projeye göre düzenle\n"
    "  mlflow models serve -m ...  REST API olarak yayına al"
),

"data_ml_apps.topic5.title": "TensorBoard — Nasıl Kullanılır",
"data_ml_apps.topic5.body": (
    "TensorBoard, eğitim sırasında olup biteni görselleştirir. Kodunuz bir "
    "klasöre günlük yazar; TensorBoard bunları okur ve canlı gösterir. "
    "Scalars sekmesi yitim ve doğruluk eğrilerini, Histograms ağırlık "
    "dağılımlarını devir devir, Graphs ise tüm model mimarisini gösterir."
),
"data_ml_apps.topic5.tip": (
    "TensorBoard ipuçları:\n"
    "  add_scalar(etiket, değer, adım)   bir ölçüt günlükle\n"
    "  add_image(etiket, tensör, adım)   bir görüntü günlükle\n"
    "  add_histogram(etiket, ağırlıklar) ağırlık dağılımı\n"
    "  add_graph(model, girdi)           model mimarisi\n"
    "\n"
    "PyTorch (torch.utils.tensorboard) ve TensorFlow ile çalışır."
),

"data_ml_apps.topic6.title": "Marimo — Nasıl Kullanılır",
"data_ml_apps.topic6.body": (
    "Marimo tepkisel bir not defteridir: bir hücrede değişkeni değiştirin, "
    "ona bağlı tüm hücreler kendiliğinden güncellenir. Jupyter'in aksine "
    "gizli durum yoktur. Bir Marimo not defteri sade bir .py dosyasıdır — "
    "betik olarak çalıştırın ya da web uygulaması olarak yayına alın. "
    "Düzenleyici için `marimo edit app.py`, temiz uygulama için `marimo run "
    "app.py`."
),
"data_ml_apps.topic6.tip": (
    "Marimo ipuçları:\n"
    "  mo.ui.slider(1, 100)   tepkisel kaydıraç bileşeni\n"
    "  mo.ui.dropdown([])     tepkisel açılır liste\n"
    "  mo.md(f'...')          değerlerle canlı Markdown\n"
    "  mo.pyplot(fig)         matplotlib şekli göster\n"
    "  marimo run app.py      temiz uygulama, kod görünmez"
),

"data_ml_apps.topic7.title": "Datasette — Nasıl Kullanılır",
"data_ml_apps.topic7.body": (
    "Datasette, herhangi bir SQLite veritabanını anında bir web uygulamasına "
    "çevirir. `datasette mydata.db` çalıştırın; gezilebilir bir tablo "
    "arayüzü, SQL sorgu düzenleyicisi ve kendiliğinden JSON/CSV üç noktaları "
    "elde edin. Arka üç kodu gerekmez. Veriyi teknik olmayan meslektaşlarla "
    "paylaşmak için mükemmeldir."
),
"data_ml_apps.topic7.tip": (
    "Datasette ipuçları:\n"
    "  datasette serve data.db --open   başlat + tarayıcıyı aç\n"
    "  datasette publish cloudrun data.db  buluta yayınla\n"
    "  datasette install datasette-vega  grafik eklentisi ekle\n"
    "  datasette install datasette-maps  harita eklentisi ekle"
),

"data_ml_apps.topic8.title": "Ollama — Nasıl Kullanılır",
"data_ml_apps.topic8.body": (
    "Ollama, büyük dil modellerini kendi bilgisayarınızda API anahtarı ya da "
    "bulut gerektirmeden çalıştırır. Ollama'yı kurun, bir model çekin ve "
    "terminalde ya da REST API üzerinden sohbete başlayın. ChatGPT ile aynı "
    "tarayıcı arayüzünü tamamen özel ve çevrimdışı elde etmek için Open "
    "WebUI kurun."
),
"data_ml_apps.topic8.tip": (
    "Ollama komutları:\n"
    "  ollama pull llama3.2   bir model indir\n"
    "  ollama run  llama3.2   terminalde sohbet et\n"
    "  ollama list            kurulu modelleri göster\n"
    "  ollama rm   llama3.2   bir modeli kaldır\n"
    "  ollama serve           API sunucusunu başlat"
),

"data_ml_apps.topic9.title": "Quarto — Nasıl Kullanılır",
"data_ml_apps.topic9.body": (
    "Quarto, .qmd dosyalarını (Python kodu + Markdown) HTML raporlara, "
    "PDF'lere, Word belgelerine ya da sunumlara çevirir. Çözümlemenizi bir "
    "kez yazın, istediğiniz biçimde yayınlayın. Düzenlerken tarayıcıda canlı "
    "yenileme için `quarto preview` çalıştırın. GitHub Pages'te ücretsiz "
    "barındırmak için `quarto publish gh-pages` kullanın."
),
"data_ml_apps.topic9.tip": (
    "Quarto ipuçları:\n"
    "  quarto preview report.qmd    canlı tarayıcı önizlemesi\n"
    "  echo: false                  kodu gizle, çıktıyı göster\n"
    "  execute: cache: true         yavaş hücreleri önbellekle\n"
    "  quarto create project website  tam bir site oluştur"
),

"data_ml_apps.topic10.title": "Orange Data Mining — Nasıl Kullanılır",
"data_ml_apps.topic10.body": (
    "**Orange**, veri bilimi için görsel programlamadır: bileşenleri bir "
    "tuvale sürükleyerek makine öğrenmesi hatları kurun — kod gerekmez. "
    "Öğretim, hızlı keşifsel çözümleme ve modelleri düzgün yazmadan önce "
    "prototiplemek için çok iyidir."
),
"data_ml_apps.topic10.tip": (
    "Ağır bir Qt uygulaması — ona kendi ortamını verin. VenvStudio başlatıcı "
    "kartı kurulum ile çalıştırmayı tek tıkta halleder."
),

"data_ml_apps.topic11.title": "IPython — Nasıl Kullanılır",
"data_ml_apps.topic11.body": (
    "**IPython**, Python'un güçlendirilmiş kabuğudur: sekme tamamlama, söz "
    "dizimi renklendirme, anında yardım için `?`, `%timeit` ile ölçüm ve "
    "sihirli komutlar. Ayrıca Jupyter'i çalıştıran çekirdektir."
),
"data_ml_apps.topic11.tip": (
    "Ezberlenecek sihirler: %timeit, %run script.py, %debug (ölüm sonrası "
    "inceleme), %history."
),

"data_ml_apps.topic12.title": "Dash — Nasıl Kullanılır",
"data_ml_apps.topic12.body": (
    "**Dash** (Plotly tarafından), saf Python'da etkileşimli çözümleme "
    "uygulamaları kurar. Bileşenler bildirimseldir; geri çağrılar girdileri "
    "çıktılara bağlar. İnce ayarlı denetim isteyen üretim gösterge panoları "
    "için ilk seçimdir."
),
"data_ml_apps.topic12.tip": (
    "Dash ile Streamlit: Streamlit'i yazmak daha hızlıdır, Dash karmaşık "
    "uygulamalarda daha fazla yerleşim/geri çağrı denetimi verir."
),

"data_ml_apps.topic13.title": "Panel — Nasıl Kullanılır",
"data_ml_apps.topic13.body": (
    "**Panel** (HoloViz), not defterlerini, grafikleri ve bileşenleri "
    "gösterge panolarına çevirir — neredeyse her grafik kütüphanesiyle "
    "çalışır (Matplotlib, Bokeh, Plotly, hvplot). Bilimsel Python dünyasında "
    "güçlüdür."
),
"data_ml_apps.topic13.tip": (
    "Öldürücü özellik: `panel serve notebook.ipynb` bir not defterini "
    "doğrudan uygulama olarak sunar."
),

"data_ml_apps.topic14.title": "Voilà — Nasıl Kullanılır",
"data_ml_apps.topic14.body": (
    "**Voilà**, bir Jupyter not defterini bağımsız bir web uygulamasına "
    "çevirir: kod hücreleri gizlenir, bileşenler etkileşimli kalır. Hiçbir "
    "şey yeniden yazılmaz — not defteriniz uygulamanın ta kendisidir."
),
"data_ml_apps.topic14.tip": (
    "Çözümlemeyi programcı olmayanlarla paylaşmak için mükemmel: onlar "
    "bileşenleri ve sonuçları görür, kodu asla."
),

"data_ml_apps.topic15.title": "R Konsolu ve RStudio — Nasıl Kullanılır",
"data_ml_apps.topic15.body": (
    "**R** istatistik öncelikli bir dildir; **RStudio** ise standart "
    "IDE'sidir. Sisteminizde kuruluysa VenvStudio ikisini de başlatabilir. "
    "Python↔R köprüleri: `rpy2` (Python'dan R çağırır) ve reticulate (R'den "
    "Python çağırır)."
),
"data_ml_apps.topic15.tip": (
    "İstatistik/biyoenformatik paketleri çoğu zaman önce R'de çıkar "
    "(CRAN/Bioconductor). Aşağıdaki jamovi/JASP, R gücünü bir arayüzle verir."
),

"data_ml_apps.topic16.title": "DBeaver — Nasıl Kullanılır",
"data_ml_apps.topic16.body": (
    "**DBeaver** evrensel veritabanı arayüzüdür: PostgreSQL, MySQL, SQLite, "
    "DuckDB ve onlarca diğeri. Şemaları gezin, otomatik tamamlamalı SQL "
    "yazın, sonuçları dışa aktarın — veritabanlarını kurcalamanın standart "
    "aracı."
),
"data_ml_apps.topic16.tip": (
    "Datasette ile iyi gider: düzenlemek/sorgulamak için DBeaver, salt "
    "okunur yayınlamak ve keşfetmek için Datasette."
),

"data_ml_apps.topic17.title": "jamovi ve JASP — Kodsuz İstatistik",
"data_ml_apps.topic17.body": (
    "**jamovi** ve **JASP**, R üzerine kurulu ücretsiz ve açık kaynak "
    "istatistik arayüzleridir — 'açık SPSS' diye düşünün. Tıkla ve seç "
    "şeklinde t testi, ANOVA, regresyon, faktör çözümlemesi; JASP üstüne her "
    "şeyin birinci sınıf **Bayesçi** sürümünü ekler. Öğretim ve makaleler "
    "için idealdir."
),
"data_ml_apps.topic17.tip": (
    "Hakem Bayes faktörü mü istedi? JASP. Arayüzün yanında R söz dizimi de "
    "görmek mi istiyorsunuz? jamovi her çözümleme için eşdeğer R kodunu "
    "gösterir."
),

"data_ml_apps.topic18.title": "Shiny — Nasıl Kullanılır",
"data_ml_apps.topic18.body": (
    "Python için Shiny (Posit tarafından), saf Python'da tepkisel web "
    "uygulamaları kurar. Bir arayüz yerleşimi ve bir sunucu fonksiyonu "
    "tanımlarsınız; bir girdi değiştiğinde yalnızca ona bağlı çıktılar "
    "yeniden hesaplanır. Elle bağlanacak geri çağrı yoktur — bağımlılıkları "
    "Shiny izler."
),
"data_ml_apps.topic18.tip": (
    "Shiny ipuçları:\n"
    "  @reactive.calc     türetilmiş bir değeri önbellekle\n"
    "  @render.table      bir DataFrame döndür\n"
    "  ui.sidebar(...)    katlanabilir yan panel\n"
    "  shiny create       başlangıç uygulaması iskeleti\n"
    "  shinyapps.io ya da Posit Connect üzerinde ücretsiz yayına alın"
),

"data_ml_apps.topic19.title": "NiceGUI — Nasıl Kullanılır",
"data_ml_apps.topic19.body": (
    "NiceGUI, dost canlısı bir Python arayüzüyle web arayüzleri kurar — "
    "düğmeler, girdiler, grafikler, tablolar, hatta 3B sahneler — altta "
    "FastAPI çalışır. Gösterge panoları, denetim panelleri ve donanım/IoT ön "
    "yüzleri için çok iyidir. Aynı kod hem tarayıcıda çalışır hem de "
    "masaüstü uygulaması olarak paketlenebilir."
),
"data_ml_apps.topic19.tip": (
    "NiceGUI ipuçları:\n"
    "  ui.run(native=True)   masaüstü penceresi olarak çalıştır\n"
    "  @ui.refreshable       sayfanın bir bölümünü yeniden çiz\n"
    "  ui.timer(1.0, fn)     düzenli güncellemeler\n"
    "  dosyalar için ui.upload / ui.download\n"
    "  Python değişkenlerine doğrudan bağlanır"
),

"data_ml_apps.topic20.title": "Dash — Nasıl Kullanılır",
"data_ml_apps.topic20.body": (
    "Dash, Plotly şekillerini bir web uygulamasına çevirir. Sayfayı "
    "app.layout içinde bir bileşen ağacı olarak tanımlarsınız, sonra hangi "
    "girdilerin hangi çıktıları beslediğini söyleyen geri çağrılar "
    "yazarsınız — tarayıcı tarafını Dash sizin için bağlar. Kesin yerleşim "
    "denetimi ve birbiriyle etkileşen birkaç bileşen gereken gösterge "
    "panoları için uygundur; Streamlit'in her şeyi yeniden çalıştıran modeli "
    "orada sizi zorlamaya başlar."
),
"data_ml_apps.topic20.tip": (
    "Dash ipuçları:\n"
    "  dcc.Graph            herhangi bir Plotly şekli\n"
    "  Input / Output / State  geri çağrı bağlantısı\n"
    "  prevent_initial_call=True  ilk tetiklemeyi atla\n"
    "  dcc.Store            küresel değişken olmadan durum\n"
    "  dash-bootstrap-components  hazır yerleşimler\n"
    "  Yalnızca geri çağrı yeniden çalışır — tüm betik değil"
),

"data_ml_apps.topic21.title": "Panel — Nasıl Kullanılır",
"data_ml_apps.topic21.body": (
    "Panel, elinizde zaten olan nesnelerden gösterge panoları kurar — bir "
    "Matplotlib şekli, bir Bokeh grafiği, bir DataFrame — sizi tek bir "
    "grafik kütüphanesine bağlamadan. Bir fonksiyonu @pn.depends ile "
    "işaretleyin, bileşenleri canlı denetimlere dönüşsün. Aynı kod hem "
    "Jupyter not defterinde satır içi hem de bağımsız sunucu olarak çalışır; "
    "keşif çalışmasını paylaşılabilir bir şeye çevirmek için bu yüzden "
    "uygundur."
),
"data_ml_apps.topic21.tip": (
    "Panel ipuçları:\n"
    "  .servable()          sunucunun neyi göstereceğini işaretler\n"
    "  pn.Row / pn.Column   yerleşim\n"
    "  pn.bind(fn, widget)  @pn.depends'ten daha yeni\n"
    "  pn.template.*        gösterişli sayfa şablonları\n"
    "  Bokeh üzerine kurulu — Bokeh modelleri doğrudan çalışır"
),

"data_ml_apps.topic22.title": "Voilà — Nasıl Kullanılır",
"data_ml_apps.topic22.body": (
    "Voilà, var olan bir not defterini kodu gizleyerek web sayfası olarak "
    "sunar — okuyucular bileşenleri ve çıktıyı görür, hücreleri değil. "
    "Hiçbir şey yeniden yazılmaz: not defteri zaten ipywidgets kullanıyorsa "
    "Voilà onu çalıştırır ve sonucu gösterir. Bitmiş bir çözümlemeden bir "
    "meslektaşınızın tarayıcıda açabileceği bir şeye giden en kısa yoldur."
),
"data_ml_apps.topic22.tip": (
    "Voilà ipuçları:\n"
    "  --template=lab       JupyterLab görünümü\n"
    "  --strip_sources=False  kodu yine de göster\n"
    "  Ziyaretçi başına bir çekirdek — belleğe dikkat\n"
    "  Etkileşimli kalmak için bileşenler ipywidgets olmalı\n"
    "  Birkaç not defterini listelemek için bir dizin şunun"
),

"data_ml_apps.topic23.title": "Bokeh — Nasıl Kullanılır",
"data_ml_apps.topic23.body": (
    "Bokeh, tarayıcıda görüntülenen etkileşimli grafikler oluşturur — "
    "kaydırma, yakınlaştırma, imleç balonları, bağlı seçimler — hiç "
    "JavaScript yazmadan. Bağımsız HTML grafikleri için kullanın ya da "
    "grafikleri Python geri çağrılarından ve akan veriden güncellenen canlı "
    "bir uygulama için `bokeh serve` çalıştırın."
),
"data_ml_apps.topic23.tip": (
    "Bokeh ipuçları:\n"
    "  ColumnDataSource     ortak veri -> bağlı grafikler\n"
    "  HoverTool(tooltips)  zengin imleç bilgisi\n"
    "  gridplot([[p1, p2]]) gösterge panoları\n"
    "  figure(x_axis_type='datetime') zaman serisi\n"
    "  Altta Panel ve HoloViews'i çalıştırır"
),

"data_ml_apps.topic24.title": "Chainlit — Nasıl Kullanılır",
"data_ml_apps.topic24.body": (
    "Chainlit, LLM uygulamaları için dakikalar içinde sohbet arayüzleri "
    "kurar. Bir fonksiyonu @cl.on_message ile işaretleyin; Chainlit size "
    "akan yanıtlar, mesaj geçmişi ve zengin öğeler (görüntü, dosya, düğme) "
    "içeren eksiksiz bir sohbet arayüzü versin. LangChain, LlamaIndex ya da "
    "doğrudan bir OpenAI/Anthropic çağrısıyla çalışır."
),
"data_ml_apps.topic24.tip": (
    "Chainlit ipuçları:\n"
    "  chainlit run app.py -w   kaydedince kendiliğinden yenile\n"
    "  cl.Message(elements=[...]) görüntü/dosya ekle\n"
    "  @cl.on_chat_start        karşıla / oturumu hazırla\n"
    "  cl.user_session          kullanıcı başına durum\n"
    "  Yerleşik kimlik doğrulama ve veri saklama kancaları"
),

# ── v1.6.122'de eklenen konular ───────────────────────────────────────────
"ai_concepts.topic6.title": "Aşırı Uyum — Model Ezberlediğinde",
"ai_concepts.topic6.body": (
    "Eğitim verişinde %99, yeni veride %70 alan bir model örüntüyü "
    "öğrenmemiştir — **örnekleri ezberlemiştir**. Bu fark aşırı uyumdur ve "
    "umut vaat eden bir modelin değersiz çıkmasının en yaygın yoludur.\n"
    "\n"
    "Üç çare, denenmeye değer sırayla:\n"
    "1. **Daha fazla veri** — neredeyse her zaman en güçlü ve neredeyse her "
    "zaman en zoru\n"
    "2. **Daha basit model** — az parametrenin ezberlemeye yeri azdır\n"
    "3. **Düzenlileştirme** — karmaşıklığı cezalandırın (L1/L2), birimleri "
    "düşürün (dropout) ya da erken durun"
),
"ai_concepts.topic6.tip": (
    "Son sayıya değil, iki eğriye bakın. Eğitim yitimi düşerken doğrulama "
    "yitiminin yükselmesi, gözünüzün önünde gerçekleşen aşırı uyumdur — "
    "erken durma tam o kesişme noktasına aittir."
),

"ai_concepts.topic7.title": "Ölçütler — Doğruluk Neden Yanıltır",
"ai_concepts.topic7.body": (
    "İşlemlerin %1'inin dolandırıcılık olduğu bir veri kümesi düşünün. Her "
    "seferinde \"dolandırıcılık değil\" diyen bir model **%99 doğruluk** alır "
    "ve hiçbirini yakalamaz. Sınıflar dengesizken — ki ilginç olanların çoğu "
    "öyledir — doğruluk yanlış sorudur.\n"
    "\n"
    "• **Kesinlik** — işaretlediklerimin ne kadarı doğruydu? (yanlış alarmın "
    "bedeli)\n"
    "• **Duyarlılık** — var olanların ne kadarını buldum? (kaçırmanın "
    "bedeli)\n"
    "• **F1** — ikisi de önemliyse, harmonik ortalamaları\n"
    "• **ROC-AUC** — her eşik değerinde sıralama kalitesi"
),
"ai_concepts.topic7.tip": (
    "Ölçütü seçmeden ÖNCE hangi hatanın daha kötü olduğuna karar verin. Bir "
    "tümörü kaçırmak ile sağlıklı bir hastayı işaretlemek aynı hata değildir "
    "ve tek bir sayı bunu bilmez."
),

"ai_concepts.topic8.title": "Gömüler — Koordinat Olarak Anlam",
"ai_concepts.topic8.body": (
    "**Gömü** (embedding), bir metni, görüntüyü ya da kullanıcıyı temsil "
    "eden bir sayı listesidir. İşe yarayan özelliği şudur: *o uzayda "
    "yakınlık, anlamda yakınlıktır* — \"köpek\" ile \"yavru köpek\" birbirine "
    "yakın düşer, \"köpek\" ile \"vergi beyannamesi\" düşmez.\n"
    "\n"
    "Üstüne kurulan her şey bu tek özellikten doğar: anlamsal arama, öneri "
    "sistemleri, kümeleme, yineleme temizliği ve RAG'in getirme yarısı."
),
"ai_concepts.topic8.tip": (
    "Oklid uzaklığıyla değil **kosinüs benzerliğiyle** karşılaştırın. Gömü "
    "modelleri yönle ilgilenir ve iki vektör çok farklı uzunluklarda aynı "
    "yöne bakabilir."
),

"ai_concepts.topic9.title": "İstemleme, RAG ya da İnce Ayar — Hangisi",
"ai_concepts.topic9.body": (
    "Genel bir modele işinizi yaptırmanın üç yolu ve genelde yanlış sırayla "
    "denenirler. Baştan başlayın ve işe yarayınca durun:\n"
    "\n"
    "1. **İstemleme** — dakikalar, bedava, altyapı yok. Çoğu zaman yeter.\n"
    "2. **RAG** — model belgelerinizi bilemez, o halde soru anında ona "
    "verin. *Eksik bilgiyi* düzeltir.\n"
    "3. **İnce ayar** — ağırlıkları değiştirir. *Biçimi, tonu ve davranışı* "
    "düzeltir; bir veri kümesine, bir GPU'ya ve veri her değiştiğinde yeni "
    "bir eğitime mal olur."
),
"ai_concepts.topic9.tip": (
    "Yaygın hata, bilgi öğretmek için ince ayar yapmaktır. Bilgiler değişir, "
    "ağırlıklar değişmez. Nasıl yanıtlanacağı için ince ayar yapın, neyle "
    "yanıtlanacağı için getirin."
),

"ai_concepts.topic10.title": "Difüzyon Modelleri — Görüntü Üretimi Nasıl Çalışır",
"ai_concepts.topic10.body": (
    "Bir difüzyon modeli tek bir küçük işi iyi yapmak üzere eğitilir: "
    "**biraz gürültülü bir görüntüyü alıp biraz daha az gürültülü yapmak**. "
    "Eğitim, gerçek görüntülere adım adım gürültü ekler ve ağa bir adımı "
    "geri almayı öğretir.\n"
    "\n"
    "Üretim ise saf gürültüden başlar ve aynı adımı yirmi ila elli kez "
    "çalıştırır. İçinde hiçbir yerde \"bir kedi çiz\" işlemi yoktur — metin "
    "istemi yalnızca her gürültü giderme adımının hangi yöne gideceğini "
    "yönlendirir. Stable Diffusion, Midjourney ve DALL-E hep bu fikirdir."
),
"ai_concepts.topic10.tip": (
    "Az adım daha hızlı ve daha bulanıktır; çoğu örnekleyicide 30-50 "
    "civarında getiri azalmaya başlar. Tohum (seed) başlangıç gürültüsünü "
    "sabitler; aynı tohum ve aynı istemin aynı resmi üretmesinin sebebi "
    "budur."
),

"ai_concepts.topic11.title": "Pekiştirmeli Öğrenme ve RLHF",
"ai_concepts.topic11.body": (
    "Pekiştirmeli öğrenmede etiketli yanıtlar yoktur. Bir **etmen** bir "
    "**ortamda** eylemde bulunur, bir **ödül** alır ve ileride daha çok ödül "
    "kazanacak şekilde kendini ayarlar. Oyun motorları, robot denetleyiciler "
    "ve alım satım etmenleri böyle eğitilir.\n"
    "\n"
    "**RLHF**, kullandığınız asistanları biçimlendiren sürümdür. İnsanlar "
    "model yanıtlarını sıralar, bir ödül modeli bu sıralamaları tahmin "
    "etmeyi öğrenir ve dil modeli sonra ona göre iyi puan alacak biçimde "
    "ayarlanır — \"yardımsever\"in bir makinenin eniyileyebileceği bir sayıya "
    "dönüşmesi böyle olur."
),
"ai_concepts.topic11.tip": (
    "Ödül, şartnamenin kendisidir. Bir etmen iyi puan alan en ucuz şeyi "
    "bulur ve bu nadiren kastettiğiniz şeydir — bir temizlik robotunu "
    "topladığı kir için ödüllendirin, kovayı devirip yeniden süpürsün."
),

"async_concurrency.topic3.title": "Yordamları Birlikte Çalıştırma — gather ve TaskGroup",
"async_concurrency.topic3.body": (
    "Üst üste üç kez `await` yazmak üç işi **sırayla** çalıştırır. Bu en "
    "yaygın async hatasıdır: tüm düzenek yerindedir ve hiçbir faydası "
    "yoktur, çünkü hiçbir şey örtüşmez.\n"
    "\n"
    "`asyncio.gather()` hepsini başlatır ve tümünü bekler. "
    "`asyncio.TaskGroup` (3.11+) aynı işi önemli bir farkla yapar: biri hata "
    "fırlatırsa diğerleri iptal edilir ve hata size ulaşır; kardeşleri devam "
    "ederken yutulmaz."
),
"async_concurrency.topic3.tip": (
    "3.11 ve sonrasında TaskGroup tercih edin. gather(..., "
    "return_exceptions=True) hataları SONUÇ olarak verir; bu tam olarak bir "
    "kez işe yarar, diğer her seferde sessiz bir hatadır."
),

"async_concurrency.topic4.title": "İş Parçacıkları, Süreçler ya da Async — Seçim",
"async_concurrency.topic4.body": (
    "Üç araç, tek soru: **program neyi bekliyor?**\n"
    "\n"
    "• **Ağ ya da disk bekleniyorsa** → async. Binlerce bekleme, tek iş "
    "parçacığı, kilit yok.\n"
    "• **İşlemci bekleniyorsa** → süreçler. GIL aynı anda yalnızca bir iş "
    "parçacığının Python bayt kodu çalıştırmasına izin verir, bu yüzden iş "
    "parçacıkları burada bir şey kazandırmaz.\n"
    "• **Eşzamansız sürümü olmayan engelleyici bir kütüphane varsa** → iş "
    "parçacıkları. Bir iş parçacığı, olay döngüsünü donduracak bir C "
    "çağrısının içinde oturabilir."
),
"async_concurrency.topic4.tip": (
    "Seçmeden önce ölçün. Profil süreyi `recv` içinde gösteriyorsa async "
    "istiyorsunuz; kendi döngülerinizde gösteriyorsa multiprocessing "
    "istiyorsunuz ve hiçbir async yardım etmez."
),

"async_concurrency.topic5.title": "Engelleyici Çağrılar — asyncio.to_thread",
"async_concurrency.topic5.body": (
    "Bir yordamın içindeki tek bir `time.sleep(5)` ya da `requests.get()`, "
    "süresi boyunca **tüm olay döngüsünü** durdurur. Yalnızca bir sokete "
    "bakan görevler dahil her şey donar. İnsanların async'in \"çalışmadığı\" "
    "sonucuna varmasına yol açan hata budur.\n"
    "\n"
    "`asyncio.to_thread()` engelleyici çağrıyı bir işçi iş parçacığına "
    "devreder ve onu bekler; böylece döngü dönmeye devam eder."
),
"async_concurrency.topic5.tip": (
    "Geliştirme sırasında `PYTHONASYNCIODEBUG=1` ile çalıştırın: asyncio o "
    "zaman döngüyü fazla tutan her geri çağrıyı günlüğe yazar ve söylediği "
    "satır, varlığından haberdar olmadığınız engelleyici çağrıdır."
),

"async_concurrency.topic6.title": "Zaman Aşımı ve İptal",
"async_concurrency.topic6.body": (
    "Zaman aşımı olmayan bir ağ çağrısı, olmayı bekleyen bir kilitlenmedir — "
    "çoğu istemcide varsayılan sonsuza kadar beklemektir. "
    "`asyncio.timeout()` (3.11+) herhangi bir bloğu sarar ve süre dolunca "
    "içindekini iptal eder.\n"
    "\n"
    "asyncio'da iptal bir öldürme değil **bir hatadır**: görev bir sonraki "
    "await'inde `CancelledError` alır ve temizlik yapabilir. Bu da demektir "
    "ki her şeyi yutan bir `try/except Exception`, iptali de yutar ve ölmeyi "
    "reddeden bir görev bırakır."
),
"async_concurrency.topic6.tip": (
    "CancelledError'ı yok saymak için asla yakalamayın. Bir dosyayı ya da "
    "bağlantıyı kapatmak için yakalayın, sonra yeniden fırlatın — "
    "CancelledError 3.8'den beri tam da bu yüzden BaseException'dan türeyir "
    "ki genel bir `except Exception` onu kaçırsın."
),

"async_concurrency.topic7.title": "Eşzamansız Bağlam Yöneticileri ve Yineleyiciler",
"async_concurrency.topic7.body": (
    "`with` ve `for` için eşzamansız ikizler vardır ve var olma sebepleri "
    "şudur: hazırlık ve temizlik de bekleyebilir. `async with`, "
    "`__aenter__`/`__aexit__` metotlarını yordam olarak çalıştırır — bir "
    "HTTP istemcisinin bağlantı havuzunu engellemeden böyle kapatır. `async "
    "for`, önce tüm listeyi kurmak yerine öğeleri geldikçe çeker; büyük bir "
    "yanıtı akıtmayı mümkün kılan şey budur."
),
"async_concurrency.topic7.tip": (
    "Eşzamansız bir üretec, hem `async def` hem `yield` içeren bir "
    "fonksiyondan başka bir şey değildir. Sonuçlar damla damla geldiğinde "
    "buna başvurun — sayfalanmış API'ler, sunucu gönderimli olaylar, izlenen "
    "bir günlük dosyası."
),

"async_concurrency.topic8.title": "Yapılandırılmış Eşzamanlılık — anyio ve Trio",
"async_concurrency.topic8.body": (
    "Yapılandırılmış eşzamanlılık tek bir kuraldır: **bir görev, onu "
    "başlatan bloktan daha uzun yaşayamaz.** Fonksiyon döndükten sonra "
    "çalışan öksüz görevler yok, kimsenin beklemediği bir görevin içinde "
    "kaybolan hatalar yok.\n"
    "\n"
    "Fikri Trio kurdu; asyncio bunu 3.11'de TaskGroup olarak ödünç aldı. "
    "**anyio** ikisinin de üzerinde durur, böylece anyio'ya göre yazılmış "
    "bir kütüphane her iki arka uçta da çalışır — FastAPI ve HTTPX'in taraf "
    "tutmak yerine onu kullanmasının sebebi budur."
),
"async_concurrency.topic8.tip": (
    "Bir KÜTÜPHANE yazıyorsanız anyio'yu hedefleyin: olay döngüsünü siz "
    "değil kullanıcılarınız seçer. Bir uygulama içinse asyncio'nun kendi "
    "TaskGroup'u bir bağımlılık eksiği demektir."
),

"web_scraping.topic3.title": "Nazik Kazıyın — robots.txt, Hız Sınırı, Kimlik",
"web_scraping.topic3.body": (
    "İlk istekten önce: `/robots.txt` dosyasını okuyun, koşulları okuyun ve "
    "bir API olup olmadığına bakın. Kazımaya değer sitelerin çoğunda vardır; "
    "hem daha hızlı, hem kararlı, hem de izinlidir.\n"
    "\n"
    "Sonra bir konuk gibi davranın. User-Agent içinde kendinizi ve size "
    "ulaşmanın bir yolunu belirtin, istekler arasında bekleyin ve 429 ya da "
    "503 görünce geri çekilin. Küçük bir siteyi dövüştüren bir kazıyıcı, ne "
    "amaçla yazılmış olursa olsun bir hizmet engellemedir."
),
"web_scraping.topic3.tip": (
    "Geliştirme sırasında getirdiğiniz her şeyi önbellekleyin. Seçicileri "
    "doğru yapana kadar çözümleyiciyi elli kez çalıştıracaksınız ve sitenin "
    "aynı sayfayı elli kez sunması için bir sebep yok."
),

"web_scraping.topic4.title": "Sayfanın Arkasındaki JSON'u Bulun",
"web_scraping.topic4.body": (
    "Tek bir seçici yazmadan önce tarayıcının Network sekmesini açın ve "
    "**Fetch/XHR** olarak süzün. Modern sayfalar verilerini JSON olarak "
    "çeker ve JavaScript ile çizer — ve o JSON üç noktası genellikle "
    "doğrudan çağrılabilir.\n"
    "\n"
    "Çağrılabildiğinde sorunun tamamı değişir: HTML çözümleme yok, tarayıcı "
    "otomasyonu yok, temiz türlü alanlar ve birisi bir CSS sınıfını yeniden "
    "adlandırdığında bozulmayan bir yanıt. Her zaman önce buna bakın."
),
"web_scraping.topic4.tip": (
    "Network sekmesinde isteğe sağ tıklayıp Copy as curl seçin, sonra "
    "Python'a çevirin. Bu, üç noktanın gerçekten istediği başlıkları ve "
    "çerezleri taşır; tahmin etmek yerine."
),

"web_scraping.topic5.title": "selectolax ve lxml — BeautifulSoup Darboğaz Olduğunda",
"web_scraping.topic5.body": (
    "BeautifulSoup en dost canlısı HTML çözümleyicisidir ve en yavaşıdır. "
    "Tek sayfada bunun önemi yoktur; elli bin sayfada çalışma süresinin "
    "tamamıdır.\n"
    "\n"
    "`lxml`, tam XPath desteği olan bir C kütüphanesidir. `selectolax` bir "
    "tarayıcının kendi çözümleyicisini sarar ve düz CSS seçimi için daha da "
    "hızlıdır. İkisi de aynı dağınık gerçek dünya HTML'ini okur — fark "
    "arayüzde, selectolax'ta ise arayüzün daha az olmasında."
),
"web_scraping.topic5.tip": (
    "Değiştirmeden önce profilleyin. Süre ağa gidiyorsa daha hızlı bir "
    "çözümleyici hiçbir şey değiştirmez ve rahat bir arayüzü sakar bir "
    "arayüzle takas etmiş olursunuz."
),

"web_scraping.topic6.title": "Oturumlar, Çerezler ve Sayfalama",
"web_scraping.topic6.body": (
    "Her istek için yeni bir bağlantı yavaştır ve çoğu zaman oturumu "
    "kapatılmıştır. `Session`, TCP bağlantısını canlı tutar ve çerezleri "
    "taşır; böylece bir oturum açma bir sonraki çağrıya aktarılır — "
    "\"tarayıcıda çalışıyor ama betiğimde çalışmıyor\" cümlesinin çoğu zaman "
    "anlamı budur.\n"
    "\n"
    "Sayfalama üç biçimde gelir: sayfa numarası, konum (offset) ya da "
    "yanıttaki bir imleç. Veri altınızda değişirken yalnızca imleç "
    "güvenlidir; diğerleri tarama sırasında bir ekleme olduğunda satır "
    "atlayabilir ya da tekrarlayabilir."
),
"web_scraping.topic6.tip": (
    "Tahmini bir sayfa sayısında değil, veride durun: sayfa satır "
    "döndürmeyene kadar dönün. Elle yazılmış bir `range(1, 50)`, 51. sayfa "
    "çıktığı gün bozulur ve sessizce."
),

"web_scraping.topic7.title": "Kazınan Veri Nereye İnmeli",
"web_scraping.topic7.body": (
    "İlerledikçe bir CSV'ye satır eklemek, çalışma %90'da ölürse her şeyi "
    "kaybeder ve devam etme imkanı bırakmaz. İki daha iyi alışkanlık:\n"
    "\n"
    "• Tarama sırasında **SQLite** — her satırı geldiği anda, kaynak URL "
    "benzersiz anahtar olacak biçimde yazın. Yeniden çalıştırma o zaman "
    "elinde olanı yeniden getirmek yerine atlar.\n"
    "• Bitmiş veri kümesi için **Parquet** — türlü sütunlar, boyutun küçük "
    "bir kesri ve dakikalarca değil saniyeler içinde yüklenme."
),
"web_scraping.topic7.tip": (
    "Getirilmesi pahalı olan her şeyin ham HTML'ini saklayın. Seçiciler ilk "
    "denemede yaklaşık yarım ihtimalle yanlıştır ve yerel bir dosyayı "
    "yeniden çözümlemek hiçbir şeye mal olmazken yeniden taramak bir öğleden "
    "sonraya mal olur."
),

"web_scraping.topic8.title": "Engellendiniz — Ne İşe Yarar, Ne Zaman Durmalı",
"web_scraping.topic8.body": (
    "Engellerin çoğu akıllı savunmalar değildir; eksik bir başlık, hiçbir "
    "insanın üretemeyeceği bir istek hızı ya da hiçbir çerezi saklamayan bir "
    "oturumdur. Bu üçünü düzeltin, 403'lerin çoğu kaybolur.\n"
    "\n"
    "Ama bir CAPTCHA, bir giriş duvarı ya da bir kullanım koşulu maddesi bir "
    "engel değil bir yanıttır. Bunları aşmak soruyu teknikten hukukiye taşır "
    "ve doğru sonraki adım bir API anahtarı ya da izin istemektir — ki bu "
    "çoğu zaman verilir ve her zaman alternatifinden ucuzdur."
),
"web_scraping.topic8.tip": (
    "403 aldığınızda bir şey değiştirmeden önce yanıt gövdesini okuyun. Çoğu "
    "zaman sebebini söyler — hız sınırı, eksik başlık, bölge — ve "
    "ihtiyacınız olmayan vekil sunucular üzerine bir günlük tahmini boşa "
    "çıkarır."
),

"data_engineering.topic4.title": "Değişmez Yüklemeler — İki Kez Çalışmak Güvenli Olmalı",
"data_engineering.topic4.body": (
    "Hatlar yarıda kalır. Ağ kopar, pod tahliye edilir, biri bir boşluk "
    "doldurmak için dünkü işi yeniden çalıştırır. Körlemesine ekleme yapan "
    "bir yükleme, bunların her birini bir toplam yanlış çıkana kadar "
    "kimsenin fark etmediği yinelenmiş satırlara çevirir.\n"
    "\n"
    "**Değişmezlik (idempotency)**, iki kez çalıştırmanın bir kez "
    "çalıştırmakla aynı sonucu bırakması demektir. Alışılmış biçimler: "
    "yazdığınız bölümü sil ve yeniden yükle, ya da doğal bir anahtar "
    "üzerinden upsert. İkisi de düşünmeden yeniden çalıştırmanıza izin verir."
),
"data_engineering.topic4.tip": (
    "Her satıra yüklendiği zamanı ve onu yükleyen çalıştırmayı verin. Altı "
    "ay sonra bir sayı yanlış göründüğünde, o sütun dakikalar içinde bir "
    "yanıt ile bir kazı projesi arasındaki farktır."
),

"data_engineering.topic5.title": "Kapıda Doğrulayın — Pandera ve Great Expectations",
"data_engineering.topic5.body": (
    "Bozuk veri kendini duyurmaz. Bir sütun sessizce metne döner, bir fiyat "
    "eksi gelir, bir birleştirme satırların üçte birini usulca düşürür — ve "
    "hat başarılı raporlar, çünkü hiçbir şey hata fırlatmaz.\n"
    "\n"
    "Girsite bir şema denetimi bunu doğru anda gürültülü bir başarısızlığa "
    "çevirir. **Pandera** sözleşmeyi kodun yanında Python'da yazar; **Great "
    "Expectations** ise profil çıkarma ve Python okumayanlar için rapor "
    "sunan daha ağır bir takımdır."
),
"data_engineering.topic5.tip": (
    "Yalnızca türleri değil, **işiniz** hakkında doğru olan şeyleri "
    "denetleyin: gelecekte bir tarih, eksi bir miktar, düne göre satır "
    "sayısında %40 düşüş. Bir tür denetiminin asla yakalayamayacağı hataları "
    "bunlar yakalar."
),

"data_engineering.topic6.title": "Bölümleme — Dosyalar Nasıl Dizilir",
"data_engineering.topic6.body": (
    "Tek bir devasa Parquet dosyası, her sorgunun tamamını okuması demektir. "
    "İnsanların süzdüğü sütuna göre — neredeyse her zaman bir tarih — bölün, "
    "motor dizinlerin tamamını açmadan atlasın.\n"
    "\n"
    "Diğer uçtaki tuzak çok sayıda minik dosyadır: binlerce 2 KB'lik parça, "
    "listeleme ve açmada atlamadan kazandırdığından fazlasına mal olur. "
    "Parçaları birkaç yüz megabayt civarında tutmayı hedefleyin."
),
"data_engineering.topic6.tip": (
    "Yazması kolay olana göre değil, WHERE tümcesinin söylediğine göre "
    "bölümleyin. Her sorgu tarihe göre süzerken müşteri kimliğine göre "
    "bölümlemek, küçük dosya maliyetinin tamamını verir ve atlamanın "
    "hiçbirini vermez."
),

"data_engineering.topic7.title": "SQLAlchemy — Veritabanıyla Konuşmak",
"data_engineering.topic7.body": (
    "`pandas.read_sql`, bir bağlantı havuzuna, bir işlem bloğuna ya da aynı "
    "kodu hem SQLite hem PostgreSQL üzerinde çalıştırmaya ihtiyaç duyana "
    "kadar yeterlidir. SQLAlchemy, veritabanına dokunan neredeyse her Python "
    "aracının altındaki katmandır.\n"
    "\n"
    "İki yarısı vardır: SQL kuran ve bağlantıları yöneten **Core** ile "
    "satırları nesnelere eşleyen **ORM**. Veri işleri genellikle Core ister "
    "— tek tek müşteri düzenlemiyor, satır kümeleri taşıyorsunuzdur."
),
"data_engineering.topic7.tip": (
    "SQL'i asla f-string ile kurmayın. Bağlı parametreler yalnızca "
    "enjeksiyonun önlenme biçimi değildir; veritabanının her çağride yeni "
    "bir ifade çözümlemek yerine sorgu planını yeniden kullanmasını da "
    "sağlar."
),

"data_engineering.topic8.title": "Düzenleyiciler — Airflow, Prefect, Dagster",
"data_engineering.topic8.body": (
    "cron bir betiği bir saatte çalıştırır. Bir düzenleyici ise B adımının A "
    "adımına ihtiyacı olduğunu bilir, başarısız olanı yeniden dener, hangi "
    "çalıştırmanın neden bozulduğunu gösterir ve hala süren bir işin üzerine "
    "yarının yüklemesini başlatmaz.\n"
    "\n"
    "• **Airflow** — yerleşik olan; her yerde, işletmesi en ağır\n"
    "• **Prefect** — dekoratörlü sade Python fonksiyonları; başlaması en "
    "hafif\n"
    "• **Dagster** — çalıştırılan görevler yerine üretilen veri VARLIKLARI "
    "etrafında kurulu; çözümleme işlerine iyi oturur"
),
"data_engineering.topic8.tip": (
    "Sade bir betik gerçekten canınızı yakana kadar birine başvurmayın. İki "
    "adım ve bir cron satırının, bakılacak bir zamanlayıcıya, bir "
    "veritabanına ve bir web sunucusuna ihtiyacı yok."
),

"data_engineering.topic9.title": "Toplu mu Akış mı — ve Ne Değişir",
"data_engineering.topic9.body": (
    "Toplu işleme, sınırlı bir kümeyi zamanlanmış işler: dünkü siparişler, "
    "02:00'de. Akış işleme ise olayları geldikçe işler ve hiç bitmez.\n"
    "\n"
    "Akış, hızlandırılmış toplu işleme değildir — toplu işlemede olmayan "
    "sorunlar getirir. Olaylar sırasız ve geç gelir, bu yüzden \"10:00 "
    "penceresi\" asla gerçekten kapanmaz; durum olaylar arasında bir yerde "
    "yaşamak zorundadır; ve tam olarak bir kez teslim, varsayılan değil bir "
    "tasarım kararıdır. Çoğu takım daha kısa bir toplu işlem aralığı ister "
    "ama Kafka istediğini sanır."
),
"data_engineering.topic9.tip": (
    "Verinin her yaşta ne değerde olduğunu sorun. Beş dakikalık bir yanıt, "
    "bir saniyelik kadar iyiyse, beş dakikada bir toplu çalıştırın ve "
    "akşamlarınızı koruyun."
),

"rust.topic7.title": "GIL'i Bırakmak — Rust'tan Gerçek Paralellik",
"rust.topic7.body": (
    "Bir Rust eklentisi hızlıdır ama varsayılan olarak çalışırken GIL'i "
    "elinde tutar; yani onu çağıran dört Python iş parçacığı yine sırayla "
    "çalışır. `Python::allow_threads`, hiçbir Python nesnesine dokunmayan "
    "bir hesaplama süresince GIL'i geri verir — ve ancak o zaman bu dört iş "
    "parçacığı gerçekten aynı anda çalışır.\n"
    "\n"
    "Polars gibi kütüphanelerin sıradan Python kodundan çekirdeklere "
    "yayılmasının gerçek sebebi budur: ağır döngü Rust'tadır ve o çalışırken "
    "yorumlayıcı serbesttir."
),
"rust.topic7.tip": (
    "Kural kesindir: bırakılan bloğun içinde hiçbir Python nesnesine "
    "dokunulamaz. İhtiyacınız olanı önce düz Rust türlerine kopyalayın — "
    "PyO3'un ödünç denetleyicisi bunu zorunlu kılar; bu yüzden yalnızca "
    "hızlı değil, güvenlidir."
),

"rust.topic8.title": "Rust Ne Zaman Cevap Değildir",
"rust.topic8.body": (
    "Rust'a yeniden yazmak elinizdeki en pahalı eniyilemedir ve çoğu zaman "
    "üçüncü en iyisidir. Ona uzanmadan önce:\n"
    "\n"
    "• **Profilleyin.** Yavaş kısım nadiren hissettiğiniz yerdedir. `py-spy "
    "top -- python x.py` saniyeler içinde yanıt verir ve kod değişikliği "
    "istemez.\n"
    "• **Vektörleştirin.** Bir NumPy ya da Polars ifadesi zaten C ya da "
    "Rust'tir. Bir Python döngüsünü dizi işlemine çevirmek çoğu zaman aynı "
    "50 katı bir saatlik işle kazandırır.\n"
    "• **Önbellekleyin.** Doğru fonksiyon üzerindeki `functools.lru_cache`, "
    "herhangi bir yeniden yazımdan daha çok başarım projesini bitirmiştir.\n"
    "\n"
    "Rust, sıcak döngü gerçekten skalerse, gerçekten sizinse ve gerçekten "
    "darboğazsa hakkını verir."
),
"rust.topic8.tip": (
    "Bir Rust eklentisi ayrıca size bir derleme araç zinciri, üç platform "
    "için wheel ve bir CI matrisi getirir. Bunu ölçümden sonra değil, önce "
    "hesaba katın."
),

"package_reference.title": "Paket Rehberi",
"package_reference.desc": (
    "VenvStudio'nun sunduğu her paket, ne işe yaradığı ve belgelerinin "
    "nerede olduğu"
),


}
