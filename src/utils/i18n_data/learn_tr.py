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
    (sanal ortam, bagimlilik, sozluk, demet), and the English term is given
    in brackets the first time a reader is likely to meet it in the wild.
  * `snippet`, `links`, `packages` and `diagram` are not translated at all --
    see the note above _LEARN_TRANSLATIONS in learn_content.py.
"""

LEARN_TEXT = {

# ══════════════════════════════════════════════════════════════════════════
# quickstart
# ══════════════════════════════════════════════════════════════════════════
"quickstart.title": "Hizli Baslangic",
"quickstart.desc": "VenvStudio ile dakikalar icinde calisir hale gelin",

"quickstart.topic0.title": "Sanal Ortam Nedir?",
"quickstart.topic0.body": (
    "**Sanal ortam** (virtual environment), yalitilmis bir Python kurulumudur. "
    "Her proje kendi paketlerine sahip olur — catisma yok, karisiklik yok.\n\n"
    "Her proje icin *ayri bir oda* gibi dusunun:\n"
    "• A odasinda eski bir proje icin `numpy 1.x` var\n"
    "• B odasinda yeni bir proje icin `numpy 2.x` var\n"
    "Ikisi de huzur icinde bir arada yasar."
),
"quickstart.topic0.tip": (
    "**Her proje icin bir sanal ortam** kullanin. Paketleri asla `sudo pip` ile "
    "sistem geneline kurmayin — bu, sistem Python'unu bozabilir."
),

"quickstart.topic1.title": "pip ve PyPI Temelleri",
"quickstart.topic1.body": (
    "**pip**, Python'un paket yoneticisidir. **PyPI** (Python Package Index) "
    "aninda kurabileceginiz **500.000'den fazla** paketi barindirir.\n\n"
    "Alisilmis akis:\n"
    "1. PyPI'da bir paket bulun (ya da aratin)\n"
    "2. `pip install packagename` calistirin\n"
    "3. Python kodunuzda `import packagename` yazin"
),
"quickstart.topic1.note": (
    "pip, Python 3.4 ve sonrasiyla **hazir gelir**. Ayrica kurmaniz gerekmez."
),

"quickstart.topic2.title": "requirements.txt ve Surum Sabitleme",
"quickstart.topic2.body": (
    "`requirements.txt` dosyasi projenizin ihtiyac duydugu tum paketleri listeler. "
    "**Takim arkadaslarinizla paylasin** ki herkeste ayni kurulum olsun.\n\n"
    "**Surum operatorleri** guncelleme esnekligini denetlemenizi saglar:"
),
"quickstart.topic2.warning": (
    "**Kirli bir ortamdan** (deneme amacli paketlerin kaldigi bir ortamdan) alinan "
    "`requirements.txt` dosyasini asla depoya islemeyin. Dogru bagimlilik cozumlemesi "
    "yapilmis temiz kilit dosyalari icin `pip-tools` ya da `uv pip compile` kullanin."
),

"quickstart.topic3.title": "Python Proje Duzeni",
"quickstart.topic3.body": (
    "Temiz bir klasor yapisi ileride basinizi agritmaktan kurtarir. Asagidaki duzen, "
    "modern Python paketleri icin fiili standarttir."
),

"quickstart.topic4.title": "Sanal Ortamlar — venv, uv ve conda",
"quickstart.topic4.body": (
    "Python'da sanal ortam olusturmanin uc ana yolu vardir. venv Python ile birlikte "
    "gelir ve guvenilirdir. uv 10-100 kat daha hizlidir ve paketleri de yonetir. conda "
    "ise Python disi bagimliliklari da (C kutuphaneleri, CUDA) yonetir. Cogu proje icin "
    "dogru secim venv ya da uv'dir."
),
"quickstart.topic4.tip": (
    "Kisa karsilastirma:\n"
    "  venv    yerlesik, kurulum gerektirmez\n"
    "          python -m venv .venv\n\n"
    "  uv      en hizlisi, modern, pip+venv yerine gecer\n"
    "          uv venv && uv pip install X\n\n"
    "  conda   C bagimliligi olan bilimsel/ML isleri icin\n"
    "          conda create -n myenv python=3.12"
),

"quickstart.topic5.title": "VenvStudio CLI — Ortamlari Terminalden Yonetin",
"quickstart.topic5.body": (
    "VenvStudio yalnizca bir arayuz degildir — temel islemler arayuzsuz da calisir; "
    "SSH uzerinden, betiklerde ya da tek bir isi hizlica halletmek istediginizde isinize "
    "yarar. pip ile kurdugunuzda ayni araca iki ad verilir: yazmasi kolay **`vs`** ve "
    "okumasi kolay **`venvstudio`** — hangisini isterseniz. Her alt komut **her ortam "
    "turunde** (venv, uv, poetry, conda, hatch, pdm, pixi) calisir — VenvStudio ortamin "
    "gercek turunu kendiliginden algilar ve altta uygun arka ucu (`pip`, `uv pip` vb.) "
    "calistirir; yani hangi ortamin hangi araci kullandigini hatirlamak zorunda kalmazsiniz."
),
"quickstart.topic5.tip": (
    "`vs preset install <ad> <ortam>` tek komutla hazirlanmis bir paket demetinin tamamini "
    "kurar (uygulamadaki Presets bolumune bakin) — her paketi tek tek yazmaniza gerek kalmaz. "
    "Preset adlari slug olarak (kucuk harf, tireli) ya da gercek adin bir parcasi olarak "
    "yazilabilir; `vs preset list` ikisini de gosterir."
),

"quickstart.topic6.title": "pyproject.toml — Modern Proje Yapilandirmasi",
"quickstart.topic6.body": (
    "pyproject.toml, modern Python projeleri icin tek yapilandirma dosyasidir. setup.py, "
    "setup.cfg ve requirements.txt dosyalarinin yerini tek ve temiz bir dosyada alir. Proje "
    "adini, surumu, bagimliliklari, derleme sistemini ve arac ayarlarini (ruff, mypy, pytest) "
    "tanimlar."
),

"quickstart.topic7.title": "Python'da Hata Ayiklama — pdb ve breakpoint()",
"quickstart.topic7.body": (
    "Python'un yerlesik bir hata ayiklayicisi vardir. Kodunuzun herhangi bir yerine "
    "`breakpoint()` ekleyin — calisma orada durur ve etkilesimli bir konsol acilir. "
    "Degiskenleri inceleyin, kodda satir satir ilerleyin, hatalari hizla bulun. IDE gerekmez."
),
"quickstart.topic7.tip": (
    "pdb komutlari:\n"
    "  n        sonraki satir\n"
    "  s        fonksiyonun icine gir\n"
    "  c        sonraki kesme noktasina devam et\n"
    "  p x      x degiskenini yazdir\n"
    "  pp x     x'i duzenli yazdir\n"
    "  l        cevredeki kodu listele\n"
    "  q        hata ayiklayicidan cik\n\n"
    "Python 3.7+ ile: herhangi bir yere breakpoint() eklemek yeter"
),

"quickstart.topic8.title": "Python Projeleri icin Git Temelleri",
"quickstart.topic8.body": (
    "Her Python projesi Git ile surum kontrolunde tutulmalidir. Iyi bir .gitignore "
    "__pycache__, .venv ve .env dosyalarini deponuzun disinda tutar. Sik sik ve acik "
    "mesajlarla islem yapin — git gecmisi sizin geri al dugmenizdir."
),
"quickstart.topic8.tip": (
    "Olmazsa olmaz .gitignore satirlari:\n"
    "  __pycache__/\n"
    "  *.pyc\n"
    "  .venv/\n"
    "  .env\n"
    "  *.egg-info/\n"
    "  dist/\n"
    "  .pytest_cache/\n\n"
    "Ise yarar git komutlari:\n"
    "  git init && git add . && git commit -m 'init'\n"
    "  git log --oneline\n"
    "  git diff HEAD~1"
),

# ══════════════════════════════════════════════════════════════════════════
# python_basics
# ══════════════════════════════════════════════════════════════════════════
"python_basics.title": "Python Temelleri",
"python_basics.desc": "Degiskenler, turler, akis denetimi, fonksiyonlar, siniflar — temeller",

"python_basics.topic0.title": "Degiskenler ve Veri Turleri",
"python_basics.topic0.body": (
    "Python'da **dinamik tur** vardir: bir degiskenin turu calisma aninda belirlenir. "
    "Tur bildirmezsiniz — sadece atarsiniz.\n\n"
    "Her yerlesik tur ya **degistirilebilir** (yerinde degisir) ya da **degistirilemez** "
    "(degisince yeni nesne olusur) niteliktedir. Bu ayrim hem basarim hem dogruluk "
    "acisindan onemlidir."
),
"python_basics.topic0.tip": (
    "Tum metin bicimlendirmesinde **f-string** kullanin — `%` ya da `.format()` "
    "yontemlerinden hem daha hizli hem daha okunakli."
),
"python_basics.topic0.warning": (
    "Degistirilebilir bir nesneyi (liste, sozluk) bir fonksiyona verdiginizde, fonksiyon "
    "**aslini degistirebilir**. Bunu istemiyorsaniz `list(x)` ya da `dict(x)` ile bir kopya "
    "gonderin."
),

"python_basics.topic1.title": "Akis Denetimi: if / for / while",
"python_basics.topic1.body": (
    "Python bloklari ayirmak icin suslu parantez yerine **girinti** kullanir (gelenek olarak "
    "4 bosluk). Satir sonlarinda noktali virgul gerekmez."
),
"python_basics.topic1.tip": (
    "Python donguleri, dongu `break` olmadan tamamlandiginda calisan **alisilmadik bir `else` "
    "bolumune** sahiptir. Arama kaliplari icin bicilmis kaftan: "
    "`for x in items: if match: break; else: print('not found')`."
),
"python_basics.topic1.note": (
    "C tarzi `for i in range(len(items))` yerine `for item in iterable:` kullanin. Hem deyimsel "
    "hem de bir-eksik/bir-fazla hatalarini onler."
),

"python_basics.topic2.title": "Fonksiyonlar ve Argumanlar",
"python_basics.topic2.body": (
    "Fonksiyonlar **birinci sinif nesnelerdir** — onlari gezdirebilir, dondurebilir, "
    "degiskenlerde tutabilirsiniz. Argumanlar **varsayilan deger**, `*args` ve `**kwargs` "
    "destekler."
),
"python_basics.topic2.note": (
    "Fonksiyonlar **ic ice** tanimlanabilir (kapanislar dis degiskenleri yakalar) ve deger "
    "olarak dondurulebilir — dekoratorlerin, geri cagrilarin ve islevsel kaliplarin temeli budur."
),
"python_basics.topic2.warning": (
    "**Degistirilebilir varsayilan arguman kullanmayin**, ornegin `def foo(items=[])`. "
    "Varsayilan deger bir KEZ olusturulur ve tum cagrilar arasinda paylasilir. Onun yerine "
    "`None` verin ve iceride `items = []` yazin."
),

"python_basics.topic3.title": "Siniflar ve Nesneler (OOP)",
"python_basics.topic3.body": (
    "Python, siniflarla **nesne yonelimli programlamayi** destekler. `self` ornegi, `cls` ise "
    "sinifin kendisini gosterir. Kurucu metot `__init__` adini tasir."
),
"python_basics.topic3.tip": (
    "Veri agirlikli siniflar icin `@dataclass` kullanin — `__init__`, `__repr__` ve `__eq__` "
    "sizin icin uretilir. Bir sonraki konuya bakin."
),

"python_basics.topic4.title": "Dataclass'lar",
"python_basics.topic4.body": (
    "`@dataclass` dekoratoru, **veri tasiyici** siniflar icin tekrarlayan kodu kendiliginden "
    "uretir. `__init__`, `__repr__` ve `__eq__` metotlarini elle yazmaktan cok daha temizdir.\n\n"
    "Python 3.7'den beri mevcuttur (`dataclasses` modulu) — dis bagimlilik gerektirmez."
),
"python_basics.topic4.tip": (
    "**Dogrulama** ve serilestirme icin bunun yerine **Pydantic** kullanin — daha siki tur "
    "denetimi, JSON/sozluk donusumu ve FastAPI tumlesmesi sunar. Dataclass'lar basit durumlar "
    "icin standart kutuphanede kalir."
),
"python_basics.topic4.warning": (
    "Degistirilebilir varsayilan degerler (`list`, `dict`, `set`) icin `= []` **degil**, "
    "`field(default_factory=list)` kullanin. Dogrudan degistirilebilir varsayilanlar "
    "dataclass'larda ValueError firlatir."
),

"python_basics.topic5.title": "Hata Yonetimi",
"python_basics.topic5.body": (
    "Hatalari duzgunce ele almak icin `try`/`except`/`else`/`finally` kullanin. Python'un "
    "zengin bir hata hiyerarsisi vardir — genis degil, **ozel olarak yakalayin**."
),
"python_basics.topic5.tip": (
    "Tam hata izlerini yakalamak icin `except ... as e:` ve `logging.exception(e)` kullanin — "
    "uretim kodunda hatalari asla sessizce yutmayin."
),
"python_basics.topic5.warning": (
    "**Ciplak `except:` asla kullanmayin** — `KeyboardInterrupt` ve `SystemExit` hatalarini da "
    "yakalar ve gercek hatalari gizler. Her zaman hata turunu belirtin ya da Ctrl+C'yi calisir "
    "birakan bir genel yakalama icin `except Exception:` yazin."
),

"python_basics.topic6.title": "Liste / Sozluk / Kume Uretecleri",
"python_basics.topic6.body": (
    "Uretecler (comprehension) koleksiyonlari donusturmenin **kisa ve okunakli** yoludur. "
    "Esdeger `for` dongulerinden cok daha hizlidir (icerde C hizinda calisir)."
),
"python_basics.topic6.tip": (
    "Yalnizca bir kez dolasacaksaniz liste ureteci yerine **uretec ifadesi** "
    "`(x for x in ...)` tercih edin — buyuk verilerde bellek kazandirir."
),
"python_basics.topic6.warning": (
    "**Ikiden fazla ureteci ic ice koymayin** — okunabilirlik hizla duser. Onun yerine acik "
    "adlandirilmis degiskenlerle sade bir `for` dongusu yazin."
),

"python_basics.topic7.title": "Dekoratorler",
"python_basics.topic7.body": (
    "Dekoratorler, bir fonksiyonun kodunu degistirmeden davranis eklemek icin onu **sarmalar**. "
    "`func = decorator(func)` yaziminin sekerlenmis halidir.\n\n"
    "Yaygin kullanimlar: **gunlukleme, sure olcme, onbellekleme, kimlik dogrulama, yeniden "
    "deneme, hiz sinirlama.**"
),
"python_basics.topic7.tip": (
    "Sarmalayicinizin icinde her zaman `@functools.wraps(func)` kullanin — ozgun fonksiyonun "
    "adini, aciklamasini ve imzasini korur (hata ayiklama ve IDE'ler icin kritik)."
),

"python_basics.topic8.title": "Uretecler ve Yineleyiciler",
"python_basics.topic8.body": (
    "Uretecler `yield` ile degerleri **tembel** uretir. Bir uretec uzerinde dolasmak tum "
    "degerleri bellege yuklemez — **devasa veri kumeleri, sonsuz diziler ve akis hatlari** icin "
    "bicilmis kaftandir."
),
"python_basics.topic8.tip": (
    "**Veri hatlari** icin uretecleri zincirleyin: `squared = (x*x for x in read_log())` — her "
    "adim akarak calisir, ara liste olusmaz."
),
"python_basics.topic8.warning": (
    "Uretecler **tek kullanimliktir** — tukendiklerinde bos kalirlar. Yeni bir yineleyici icin "
    "uretec fonksiyonunu yeniden cagirin ya da `itertools.tee()` kullanin."
),

"python_basics.topic9.title": "Tur Ipuclari ve typing",
"python_basics.topic9.body": (
    "Tur ipuclari kodu **kendini belgeler** hale getirir ve **mypy** gibi statik "
    "denetleyicilerin hatalari calisma aninden once yakalamasini saglar. Ipuclarinin "
    "**calisma anina maliyeti yoktur** — yalnizca birer aciklamadir."
),
"python_basics.topic9.tip": (
    "Eski Python dosyalarinin basina `from __future__ import annotations` ekleyin — Python "
    "surumunden bagimsiz olarak her yerde modern `list[int]` / `int | None` yazimini "
    "kullanabilirsiniz."
),
"python_basics.topic9.note": (
    "`mypy`, `pyright` ve `ruff` tur ipuclarini denetler. Yeni kodda **siki kipi** kullanin ve "
    "guven kazandikca sikilastirin. IDE'ler (VS Code, PyCharm) bunlari otomatik tamamlama icin "
    "kullanir."
),

"python_basics.topic10.title": "Moduller ve Paketler",
"python_basics.topic10.body": (
    "**Modul** bir `.py` dosyasidir. **Paket** ise `__init__.py` iceren bir dizindir (ya da "
    "PEP 420 ad alani). Ice aktarmalar kodu dosyalar arasinda yeniden kullanmanizi saglar."
),
"python_basics.topic10.note": (
    "`if __name__ == \"__main__\":` kalibi bir dosyanin hem **bagimsiz betik** hem de **ice "
    "aktarilabilir modul** olarak calismasini saglar. Kutuphane kodu icin sarttir."
),
"python_basics.topic10.warning": (
    "Uretim kodunda **`from x import *` asla kullanmayin** — ad alaninizi kirletir, IDE otomatik "
    "tamamlamasini bozar ve kullanimi `grep` ile bulmayi imkansizlastirir."
),

"python_basics.topic11.title": "async / await (asyncio)",
"python_basics.topic11.body": (
    "`async`/`await`, is parcaciklari olmadan **eszamanli G/C** saglar. Ag istekleri, web "
    "sunuculari, veritabani sorgulari — **cokca bekleyen her sey** icin bicilmis kaftandir.\n\n"
    "Async, paralellik degil **eszamanlilik** demektir: tek bir olay dongusu bircok yordami "
    "idare eder ve biri beklemeye gectiginde digerine gecer."
),
"python_basics.topic11.tip": (
    "Yordamlari **eszamanli** calistirmak icin `asyncio.gather()` kullanin. Tek tek beklemek "
    "siralı calistirir — amaci bosa cikarir."
),
"python_basics.topic11.warning": (
    "Async kodun icinde **engelleyici cagrilari** (`requests.get`, `time.sleep`) **asla "
    "karistirmayin** — olay dongusunu dondururlar. `aiohttp`/`httpx`, `asyncio.sleep` vb. "
    "kullanin."
),

# ══════════════════════════════════════════════════════════════════════════
# stats_math
# ══════════════════════════════════════════════════════════════════════════
"stats_math.title": "Istatistik ve Matematik",
"stats_math.desc": "Olasilik, dagilimlar, dogrusal cebir, analiz — veri biliminin temelleri",

"stats_math.topic0.title": "Betimsel Istatistik",
"stats_math.topic0.body": (
    "Veriyi **merkezi egilim** (ortalama, ortanca, mod) ve **yayilim** (varyans, standart "
    "sapma, ceyrekler acikligi) ile ozetleyin. Bunlar her veri cozumlemesinin yapi taslaridir."
),

"stats_math.topic1.title": "Olasilik Dagilimlari",
"stats_math.topic1.body": (
    "Dagilimlar verinin nasil yayildigini modeller. **Normal** (Gauss), **Poisson**, **Binom** "
    "ve **Ustel** dagilimlar gercek dunyadaki durumlarin cogunu kapsar. `scipy.stats` kullanin."
),

"stats_math.topic2.title": "Hipotez Testi",
"stats_math.topic2.body": (
    "Hipotez testleri su soruyu yanitlar: **\"bu etki gercek mi, yoksa rastlanti mi?\"** "
    "Standart akis:\n"
    "1. Sifir hipotezi `H₀` (etki yok)\n"
    "2. Alternatif `H₁` (etki var)\n"
    "3. Test istatistigini hesapla\n"
    "4. p degerini al — `p < α` ise (genelde 0,05) `H₀` reddedilir"
),
"stats_math.topic2.warning": (
    "`p < 0,05` bir sonucun pratikte onemli oldugu anlamina **gelmez**. Cok buyuk orneklemlerde "
    "onemsiz etkiler bile minik p degerleri verir. p degerinin yaninda her zaman **etki "
    "buyuklugunu** (Cohen d, η²) bildirin."
),

"stats_math.topic3.title": "NumPy ile Dogrusal Cebir",
"stats_math.topic3.body": (
    "Makine ogrenmesi, grafikler, benzetimler — hepsi matris ve vektorler uzerine kuruludur. "
    "`numpy.linalg` size gerekli olan her seyi verir."
),
"stats_math.topic3.tip": (
    "NumPy skalerleri ve uyumlu bicimleri yayar (broadcast) — acik donguye gerek kalmaz. "
    "**NumPy dizileri uzerinde Python for dongusunden kacinin** — 100 kat daha yavastir."
),

"stats_math.topic4.title": "SymPy ile Analiz",
"stats_math.topic4.body": (
    "**SymPy** sembolik matematik yapar — tam turevler, integraller, limitler. NumPy'nin "
    "aksine (sayisal), SymPy formul dondurur."
),

"stats_math.topic5.title": "Bayes Teoremi ve Bayesci Dusunme",
"stats_math.topic5.body": (
    "Bayes teoremi inanclari kanitla gunceller:\n\n"
    "**P(A|B) = P(B|A) × P(A) / P(B)**\n\n"
    "Soyle okunur: *sonsal ∝ olabilirlik × onsel*. Istenmeyen posta suzgecleri, tibbi tani, "
    "A/B testleri ve Bayesci makine ogrenmesinin cekirdegidir."
),
"stats_math.topic5.note": (
    "'Hastalik testi paradoksu': %95 dogrulukta bir testte bile, ender bir hastalik icin pozitif "
    "cikmak cogu zaman o hastaliga sahip OLMADIGINIZ anlamina gelir. Onsel olasiligi her zaman "
    "hesaba katin."
),

"stats_math.topic6.title": "Dogrusal Regresyon (EKK)",
"stats_math.topic6.body": (
    "**Dogrusal regresyon** veriye `y = β₀ + β₁x + ε` modelini uydurur. Ongoru modellemesinin ve "
    "ekonometrinin temelidir. Python'da uc yolu vardir:"
),
"stats_math.topic6.tip": (
    "p degerleri, guven araliklari ve tani olcutleri gerekiyorsa **statsmodels** kullanin. Bir "
    "makine ogrenmesi hattinda ongoru gerekiyorsa **sklearn** kullanin."
),

"stats_math.topic7.title": "PCA — Temel Bilesenler Analizi",
"stats_math.topic7.body": (
    "PCA, yuksek boyutlu veriyi varyansin cogunu tasiyan birkac bilesene indirger. "
    "**Gorsellestirme, sikistirma ve gurultu temizleme** icin kullanilir."
),
"stats_math.topic7.warning": (
    "Ozniteliklerin birimleri farkliysa (yil cinsinden yas ile para cinsinden gelir gibi) PCA'dan "
    "once **mutlaka standartlastirin**. Once `StandardScaler` uygulayin."
),

"stats_math.topic8.title": "Monte Carlo Benzetimi",
"stats_math.topic8.body": (
    "**Monte Carlo**, sonuclari rastgele orneklemeyle kestirir. Integraller, risk cozumlemesi, "
    "fizik benzetimleri, opsiyon fiyatlama ve oyun yapay zekasi icin gucludur."
),
"stats_math.topic8.tip": (
    "Monte Carlo hatasi `1/√N` ile azalir. Hatayi yariya indirmek icin **4 kat** daha fazla "
    "ornek gerekir. Daha hizli yakinsama icin **varyans azaltma** (karsit degiskenler, kontrol "
    "degiskenleri) kullanin."
),

"stats_math.topic9.title": "Eniyileme (scipy.optimize)",
"stats_math.topic9.body": (
    "Bir fonksiyonun en kucuk/en buyuk degerini bulun — makine ogrenmesi (yitim), muhendislik "
    "(tasarim) ve isletme (maliyet) icin kritiktir."
),

# ══════════════════════════════════════════════════════════════════════════
# scientific
# ══════════════════════════════════════════════════════════════════════════
"scientific.title": "Bilimsel Hesaplama",
"scientific.desc": "NumPy, SciPy, SymPy — Python biliminin temeli",

"scientific.topic0.title": "NumPy — Hizli N Boyutlu Diziler",
"scientific.topic0.body": (
    "NumPy, bilimsel Python'un temel tasidir. Vektorlestirilmis islemler C hizinda calisir — "
    "Python dongusune gerek yoktur."
),

"scientific.topic1.title": "SciPy — Bilimsel Algoritmalar",
"scientific.topic1.body": (
    "SciPy, NumPy'nin uzerine eniyileme, integrasyon, aradeger bulma, sinyal isleme, seyrek "
    "matrisler ve cok daha fazlasini ekler."
),

"scientific.topic2.title": "SymPy — Sembolik Matematik",
"scientific.topic2.body": (
    "Mathematica gibi cebir ve analizi sembolik yapin. Fizik turetmeleri, denklem cozumu ve kod "
    "uretimi icin cok elverislidir."
),

"scientific.topic3.title": "JAX — Otomatik Turev + GPU/TPU",
"scientific.topic3.body": (
    "NumPy uyumlu arayuze ek olarak otomatik turev ve GPU/TPU'ya JIT derleme sunar. Modern "
    "makine ogrenmesi arastirmalarinin gozdesidir."
),

"scientific.topic4.title": "Numba — Python icin JIT Derleme",
"scientific.topic4.body": (
    "Numba, Python fonksiyonlarini calisma aninda LLVM ile makine koduna derler. `@jit` "
    "dekoratorunu ekleyin, yavas donguler C kadar hizlansin. C eklentisi yazmaniz gerekmez. "
    "NumPy dizilerini dogrudan destekler."
),
"scientific.topic4.tip": (
    "@nb.jit(nopython=True)   yerel koda derle\n"
    "@nb.jit(parallel=True)   dongulari kendiliginden paralellestir\n"
    "@nb.cuda.jit             GPU uzerinde calistir\n\n"
    "Ideal: sayisal donguler, dizi matematigi\n"
    "Uygun degil: metin isleme, G/C, pandas"
),

"scientific.topic5.title": "Xarray — Etiketli N Boyutlu Diziler",
"scientific.topic5.body": (
    "Xarray, NumPy dizilerine etiket (koordinat ve boyut) ekler. arr[0, 3, :] yerine "
    "arr.sel(time='2020-01', lat=45.0) yazarsiniz. Iklim verileri, uydu goruntuleri ve cok "
    "boyutlu her bilimsel veri kumesi icin vazgecilmezdir."
),
"scientific.topic5.tip": (
    "Xarray ile NumPy:\n"
    "  NumPy:  temp[0, 3, :]          anlasilmaz indisler\n"
    "  Xarray: ds.temp.sel(time='2020-01', lat=45)  acik!\n\n"
    "Temel islemler:\n"
    "  ds.sel(lat=slice(30, 60))   aralik secimi\n"
    "  ds.mean(dim='time')         eksen boyunca indirgeme\n"
    "  ds.resample(time='1Y')      zaman yeniden orneklemesi\n"
    "  ds.to_dataframe()           pandas'a cevir"
),

"scientific.topic6.title": "NetworkX — Cizge ve Ag Cozumlemesi",
"scientific.topic6.body": (
    "NetworkX cizgeler olusturur ve cozumler: sosyal aglar, bagimlilik agaclari, yol haritalari, "
    "molekul yapilari. En kisa yollari, merkeziligi, kumelenmeyi ve topluluk tespitini hesaplar. "
    "matplotlib ile gorsellestirin."
),

"scientific.topic7.title": "Dask — Olcekte Paralel Hesaplama",
"scientific.topic7.body": (
    "Dask, Python hesaplamalarini tek makinenin bellegi otesine olceklendirir. pandas ve NumPy "
    "arayuzlerini yansitir, bu yuzden mevcut kodunuz cok az degisiklikle calisir. Dask buyuk veri "
    "kumelerini parcalara boler ve paralel isler."
),
"scientific.topic7.tip": (
    "Dask ile pandas:\n"
    "  import pandas as pd        ->  import dask.dataframe as dd\n"
    "  df = pd.read_csv(file)     ->  df = dd.read_csv('data/*.csv')\n"
    "  df.groupby('x').mean()     ->  ayni! (tembel)\n"
    "  # sadece .compute() ekle       df.groupby('x').mean().compute()\n\n"
    "Dask ne zaman kullanilir:\n"
    "  - DataFrame bellege sigmiyorsa\n"
    "  - Cok sayida dosya paralel islenecekse\n"
    "  - NumPy kumelere olceklenecekse"
),

# ══════════════════════════════════════════════════════════════════════════
# physics
# ══════════════════════════════════════════════════════════════════════════
"physics.title": "Fizik ve Benzetimler",
"physics.desc": "N cisim, osilatorler, akiskanlar dinamigi ve dahasi",

"physics.topic0.title": "Hava Surtunmeli Egik Atis",
"physics.topic0.body": (
    "Klasik mekanigin gercekci bir hali. Surtunme kuvveti yorungeyi parabolik olmaktan cikarir — "
    "SciPy ile sayisal olarak cozun."
),

"physics.topic1.title": "N Cisim Kutlecekim Benzetimi",
"physics.topic1.body": (
    "Newton'un kutlecekim yasasinin cok sayida cisme uygulanmasi. Dogrudan algoritma O(N²) "
    "karmasikligindadir — buyuk N icin Barnes-Hut kullanin (DarkFlow tarzinda)."
),

"physics.topic2.title": "Sonumlu Harmonik Osilator",
"physics.topic2.body": (
    "Yay-kutle-sonumleyici: d²x/dt² + 2ζω₀·dx/dt + ω₀²·x = 0\n\n"
    "ζ < 1 → az sonumlu (salinir)\n"
    "ζ = 1 → kritik sonumlu (dengeye en hizli donus)\n"
    "ζ > 1 → asiri sonumlu (yavas yaklasir, salinim yok)"
),

"physics.topic3.title": "Kosegen Kafes Teoremi",
"physics.topic3.body": (
    "Tam sayi izgarasinda (0,0) noktasindan (m,n) noktasina cizilen bir dogrunun gectigi farkli "
    "hucre sayisi f(m,n) = m + n − ebob(m,n) formuluyle verilir.\n\n"
    "Geometri ile sayilar kurami arasinda zarif bir koprudur."
),

"physics.topic4.title": "Monte Carlo Integrasyonu",
"physics.topic4.body": (
    "Integralleri rastgele orneklemeyle kestirin. Boyuttan bagimsiz olarak O(1/√N) hiziyla "
    "yakinsar — boyut laneti ortadan kalkar."
),

"physics.topic5.title": "SciPy ile Adi Diferansiyel Denklemler",
"physics.topic5.body": (
    "Fiziksel sistemlerin cogu adi diferansiyel denklemlerle anlatilir: yaylar, sarkaclar, nufus "
    "dinamikleri, kimyasal tepkimeler. scipy.integrate.solve_ivp bunlari sayisal olarak cozer."
),

"physics.topic6.title": "Monte Carlo Yontemleri",
"physics.topic6.body": (
    "Monte Carlo, ilke olarak belirlenimci olan problemleri rastgele ornekleme ile cozer. Pi "
    "sayisini kestirin, integral hesaplayin, finansal opsiyon fiyatlayin, fiziksel sistemleri "
    "benzetin. Ornek sayisi arttikca kestirim iyilesir."
),

"physics.topic7.title": "Fourier Donusumu ve Sinyal Cozumlemesi",
"physics.topic7.body": (
    "Fourier donusumu herhangi bir sinyali frekans bilesenlerine ayirir. Ses isleme, goruntu "
    "suzme, titresim cozumlemesi ve haberlesme icin vazgecilmezdir. NumPy'nin FFT'si hem hizli "
    "hem kullanimi kolaydir."
),

# ══════════════════════════════════════════════════════════════════════════
# ml
# ══════════════════════════════════════════════════════════════════════════
"ml.title": "Makine Ogrenmesi / Derin Ogrenme",
"ml.desc": "Makine ogrenmesi, yapay sinir aglari ve yapay zeka araclari",

"ml.topic0.title": "scikit-learn — Klasik Makine Ogrenmesi",
"ml.topic0.body": (
    "Siniflandirma, regresyon, kumeleme ve dahasi — hepsi tutarli tek bir arayuzle. Tablo "
    "verileri icin varsayilan secim."
),

"ml.topic1.title": "PyTorch — Derin Ogrenme",
"ml.topic1.body": (
    "En yaygin derin ogrenme cercevesi. Dinamik cizgeler, anlik calistirma ve kutudan cikar "
    "cikmaz GPU hizlandirmasi."
),

"ml.topic2.title": "Hugging Face Transformers",
"ml.topic2.body": (
    "Dogal dil islemede ve otesinde en ileri duzey. Duygu cozumlemesi, ceviri, ozetleme, goruntu "
    "siniflandirma icin onceden egitilmis modelleri kullanin — hepsi 3 satir kodla."
),

"ml.topic3.title": "LangChain + LLM Uygulamalari",
"ml.topic3.body": (
    "Buyuk dil modelleriyle calisan uygulamalar kurun. Istemleri zincirleyin, belge getirin, "
    "veritabani sorgulayin — hepsi bildirimsel bicimde."
),

"ml.topic4.title": "Scikit-learn — Klasik Makine Ogrenmesi",
"ml.topic4.body": (
    "scikit-learn, klasik makine ogrenmesi icin ilk basvurulan kutuphanedir. Tutarli arayuz: her "
    "model icin fit/predict/score. Karar agaclari, SVM'ler, rastgele ormanlar, k-ortalamalar ve "
    "dahasi."
),

"ml.topic5.title": "Sifirdan Yapay Sinir Aglari",
"ml.topic5.body": (
    "Yalnizca NumPy ile 2 katmanli bir sinir agi kurun. Ileri gecis, geri yayilim, gradyan "
    "inisi — bu temelleri anlamak cerceve belgelerini birden anlasilir kilar."
),

"ml.topic6.title": "PyTorch — Tensorler ve Autograd",
"ml.topic6.body": (
    "PyTorch, arastirmada en yaygin derin ogrenme cercevesidir. Dinamik hesaplama cizgeleri, "
    "sezgisel hata ayiklama ve zengin bir ekosistem sunar. Autograd gradyanlari kendiliginden "
    "hesaplar."
),

"ml.topic7.title": "Veri On Isleme Hatti",
"ml.topic7.body": (
    "Ham veri daginiktir. sklearn'un Pipeline yapisi on isleme adimlarini ve modeli tek bir "
    "nesnede zincirler — veri sizintisini onler ve capraz dogrulamayi kolaylastirir."
),

"ml.topic8.title": "Model Degerlendirme ve Hiperparametre Ayari",
"ml.topic8.body": (
    "Tek bir egitim/test ayrimina asla guvenmeyin. k-kat capraz dogrulama ve GridSearchCV/"
    "RandomizedSearchCV, test kumesine asiri uydurmadan en iyi hiperparametreleri bulur."
),

"ml.topic9.title": "Model Serilestirme ve Yayina Alma",
"ml.topic9.body": (
    "Egitilmis modeller kaydedilmeli ve sunulmalidir. sklearn modelleri icin joblib, PyTorch icin "
    "torch.save, cercevelerarasi disa aktarim icin ONNX. FastAPI ile basit bir cikarim sunucusu "
    "kurulur."
),

"ml.topic10.title": "Dogrusal ve Lojistik Regresyon",
"ml.topic10.body": (
    "Dogrusal regresyon, surekli bir ciktiyi girdilerin agirlikli toplami olarak ongorur. "
    "Lojistik regresyon bunu sigmoid fonksiyonuyla ikili siniflandirmaya genisletir. Ikisi de "
    "gradyan inisiyle egitilir. Bunlar tum yapay sinir aglarinin matematiksel temelidir — derin "
    "bir ag, aralarina dogrusal olmayan katmanlar konmus ust uste yiginlanmis lojistik regresyon "
    "birimlerinden baska bir sey degildir."
),
"ml.topic10.tip": (
    "Duzenlilestirme:\n"
    "  L2 (Ridge):  loss += lambda * sum(w^2)   -> agirliklari kuculturur\n"
    "  L1 (Lasso):  loss += lambda * sum(|w|)   -> seyrek agirliklar\n"
    "  ElasticNet:  L1 + L2 birlikte\n\n"
    "sklearn parametreleri:\n"
    "  penalty='l2'      C=1.0 (duzenlilestirme gucunun tersi)\n"
    "  solver='lbfgs'    cok sinifli icin\n"
    "  max_iter=1000     yakinsamazsa arttirin"
),

"ml.topic11.title": "SVM — Destek Vektor Makineleri",
"ml.topic11.body": (
    "SVM, siniflar arasindaki pay (margin) genisligini en buyuk yapan hiperduzlemi bulur. "
    "Hiperduzlemi yalnizca sinira en yakin noktalar — destek vektorleri — belirler. Cekirdek "
    "hilesi veriyi ortuk olarak daha yuksek (hatta sonsuz) boyuta tasir ve SVM'lerin yuksek "
    "boyutta hic hesap yapmadan dogrusal olmayan sinirlar ogrenmesini saglar. SVM'ler kucuk veri "
    "kumelerinde ve yuksek boyutlu seyrek verilerde (metin, genomik) ustundur."
),
"ml.topic11.tip": (
    "SVM ayari:\n"
    "  Once mutlaka StandardScaler — SVM olcege duyarlidir\n"
    "  Izgara aramasi: C icin [0.01, 0.1, 1, 10, 100]\n"
    "                 gamma icin ['scale', 'auto', 0.001, 0.01]\n\n"
    "SVM ne zaman kullanilir:\n"
    "  + Kucuk/orta veri kumesi (< 100k ornek)\n"
    "  + Yuksek boyut: metin, gen ifadesi\n"
    "  + Net bir ayrim payi bekleniyorsa\n"
    "  - Buyuk veride yavastir (O(n^2) - O(n^3))\n"
    "  - Olasilik kalibrasyonu gerekiyorsa (CalibratedClassifierCV kullanin)"
),

"ml.topic12.title": "Karar Agaci ve Rastgele Orman",
"ml.topic12.body": (
    "Karar agaci, oznitelik uzayini eksene hizali bolmelerle ayirir ve her dugumde bilgi "
    "kazancini en buyuk (ya da Gini safsizligini en kucuk) yapan bolmeyi secer. Rastgele orman, "
    "onyukleme ornekleriyle egitilmis ve her biri rastgele bir oznitelik alt kumesine bakan cok "
    "sayida iliskisizlestirilmis agacin topluludur — ongorulerinin ortalamasi varyansi carpici "
    "bicimde dusurur."
),
"ml.topic12.tip": (
    "Rastgele orman hiperparametreleri:\n"
    "  n_estimators:   100-500 (fazlasi daha iyi, getirisi azalarak)\n"
    "  max_depth:      None (tam buyume) ya da 10-30\n"
    "  max_features:   siniflandirmada 'sqrt', regresyonda 'log2' ya da 1/3\n"
    "  min_samples_leaf: 1-5 (yuksek deger = daha puruzsuz, daha az asiri uyum)\n\n"
    "Oznitelik onemi:\n"
    "  rf.feature_importances_  (safsizliktaki ortalama dusus)\n"
    "  Daha guvenilir kestirim icin permutation_importance kullanin\n\n"
    "Gradyan artirma (XGBoost/LightGBM) genelde RF'i geride birakir\n"
    "ama RF'in ayari daha hizli ve daha dayaniklidir."
),

"ml.topic13.title": "Geri Yayilim — Zincir Kuralina Yakindan Bakis",
"ml.topic13.body": (
    "Geri yayilim, zincir kuralini ciktidan girdiye dogru katman katman uygulayarak yitimin her "
    "agirliga gore gradyanini hesaplar. Ileri gecis: etkinlestirmeleri hesapla ve sakla. Geri "
    "gecis: 'hata sinyalini' (delta) geriye tasi ve her adimda yerel gradyanla carp. Eniyileyici "
    "sonra bu gradyanlarla agirliklari gunceller."
),

"ml.topic14.title": "CNN — Evrisimli Sinir Aglari",
"ml.topic14.body": (
    "CNN'ler parametre paylasimi ve yerel baglanti sayesinde uzamsal yapidan yararlanir. Bir "
    "evrisim katmani ogrenilmis suzgecleri girdi boyunca gezdirir; kenarlari, dokulari ve derin "
    "katmanlarda giderek karmasiklasan oruntuleri yakalar. BatchNorm egitimi kararli kilar, "
    "MaxPool uzamsal boyutu kuculturur, atlama baglantilari (ResNet) 100'den fazla katmanli "
    "aglarin egitilmesini mumkun kilar. CNN'ler goruntu siniflandirma, nesne tespiti ve "
    "bolutlemede baskindir."
),
"ml.topic14.tip": (
    "Mimari kopya kagidi:\n"
    "  LeNet-5:    5 katman, MNIST (1998)\n"
    "  AlexNet:    8 katman, 2012 ImageNet birincisi\n"
    "  VGG-16:     16 katman, yalnizca 3x3 evrisimler\n"
    "  ResNet-50:  50 katman, atlama baglantilari\n"
    "  EfficientNet: bilesik olcekleme, en iyi dogruluk/FLOP\n\n"
    "Ogrenme aktarimi:\n"
    "  Onceden egitilmis agirliklari (ImageNet) baslangic noktasi yapin\n"
    "  Ilk katmanlari dondurun, son birkac katmani ince ayarlayin\n"
    "  Alaniniz ImageNet'ten farkli olsa bile ise yarar"
),

"ml.topic15.title": "RNN — Yinelemeli Sinir Aglari",
"ml.topic15.body": (
    "RNN'ler, her zaman adiminda hem o anki girdiyi x_t hem de onceki gizli durumu h_{t-1} "
    "kullanarak guncellenen bir gizli durum h_t tutarak sirali veriyi isler. Bu, aga bir tur "
    "bellek kazandirir. Kritik zayifligi uzun dizilerde kaybolan gradyanlardir — gradyan sinyali "
    "zamanda geriye yayilirken ustel olarak kuculur ve uzun erimli bagimliliklari ogrenmek "
    "zorlasir. LSTM ve GRU bunu cozer."
),

"ml.topic16.title": "LSTM — Uzun Kisa Sureli Bellek",
"ml.topic16.body": (
    "LSTM (Hochreiter ve Schmidhuber, 1997), ayri bir Hucre Durumu C_t tanimlayarak kaybolan "
    "gradyan sorununu cozer — bu, bilgiyi yalnizca kucuk carpimsal etkilesimlerle bircok adim "
    "boyunca tasiyan bir 'tasiyici bant'tir. Ogrenilmis uc kapi hucre durumuna neyin girecegini, "
    "neyin cikacagini ve neyin kalacagini denetler. Unutma kapisi neyin silinecegine, girdi "
    "kapisi hangi yeni bilginin saklanacagina, cikti kapisi ise gizli durum olarak neyin "
    "gosterilecegine karar verir."
),
"ml.topic16.tip": (
    "LSTM ile GRU:\n"
    "  LSTM: 4 kapi, 4*(h^2+ih) parametre — daha anlatimli\n"
    "  GRU:  2 kapi, 3*(h^2+ih) parametre — %25 daha az, daha hizli\n"
    "  Pratikte: GRU ile baslayin, kalite onemliyse LSTM'e gecin\n\n"
    "Temel hiperparametreler:\n"
    "  hidden_size:     tipik 64–512\n"
    "  num_layers:      1–3 (ust uste LSTM)\n"
    "  bidirectional:   True parametreyi ikiye katlar, iki yonu de okur\n"
    "  dropout:         katmanlar arasinda 0.2–0.5 (sonuncuda degil)\n\n"
    "Gradyan kirpma — patlayan gradyanlari onler:\n"
    "  torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)"
),

"ml.topic17.title": "GRU — Kapili Yinelemeli Birim",
"ml.topic17.body": (
    "GRU (Cho ve ark., 2014), hucre durumu ile gizli durumu tek bir h_t icinde birlestirerek ve "
    "kapi sayisini ikiye indirerek LSTM'i sadelestirir: Sifirlama Kapisi (aday hesaplanirken "
    "gecmisin ne kadarinin unutulacagi) ve Guncelleme Kapisi (eski gizli durum ile yeni aday "
    "arasindaki aradeger). GRU, LSTM'den yaklasik %25 daha az parametreye sahiptir ve cogu zaman "
    "ayni basarimi gosterir."
),

"ml.topic18.title": "Transformer — Dikkat Her Seydir",
"ml.topic18.body": (
    "Transformer (Vaswani ve ark., 2017) yinelemeyi butunuyle birakti. Oz-dikkat, her simgenin "
    "diger tum simgelere paralel olarak bakmasini saglar ve hem yerel hem kuresel bagimliliklari "
    "tek bir islemde yakalar. Cok basli dikkat, her biri farkli iliski turlerini ogrenen H adet "
    "dikkat fonksiyonunu ayni anda calistirir. Sirali bir yapi kalmadigi icin konum kodlamasi "
    "sira bilgisini enjekte eder. Transformer; BERT, GPT, T5, LLaMA ve tum modern buyuk dil "
    "modellerinin temeli oldu."
),

"ml.topic19.title": "BERT — Cift Yonlu Kodlayici Temsilleri",
"ml.topic19.body": (
    "BERT (Devlin ve ark., 2018) yalnizca Transformer Kodlayici yigitini kullanir ve cift yonlu "
    "on egitilir — her simge hem solundan HEM de sagindan baglam gorur. On egitim gorevleri: "
    "Maskeli Dil Modellemesi (rastgele maskelenen simgelerin %15'ini tahmin etme) ve Sonraki "
    "Cumle Tahmini. Ince ayarda [CLS] simgesinin gomulmesi uzerine goreve ozgu bir bas eklenir. "
    "BERT, yayimlandiginda 11 dogal dil isleme olcutunde ayni anda en iyi sonucu verdi."
),

"ml.topic20.title": "GPT — Uretici On Egitimli Transformer",
"ml.topic20.body": (
    "GPT yalnizca Transformer Kod Cozucu yigitini kullanir (maskeli/nedensel oz-dikkat). On "
    "egitim amaci: onceki tum simgeler verildiginde bir sonraki simgeyi tahmin etmek. Buna "
    "nedensel ya da ozbaglanimli dil modellemesi denir. GPT-3'un gosterdigi temel bulgu: yeterli "
    "parametre ve veriyle baglam ici ogrenme ortaya cikar — model, agirliklari hic guncellenmeden, "
    "yalnizca istemdeki birkac ornekten yeni gorevleri yerine getirebilir (sifir atisli / az "
    "atisli)."
),

# ══════════════════════════════════════════════════════════════════════════
# datascience
# ══════════════════════════════════════════════════════════════════════════
"datascience.title": "Veri Bilimi",
"datascience.desc": "Pandas, grafikler, Jupyter — veriyi etkilesimli kesfedin",

"datascience.topic0.title": "Pandas — Python icin DataFrame",
"datascience.topic0.body": (
    "Python'un Excel'i. Tablo verilerini anlatimli ve zincirlenebilir bir arayuzle yukleyin, "
    "temizleyin, donusturun ve cozumleyin."
),

"datascience.topic1.title": "Matplotlib + Seaborn — Gorsellestirme",
"datascience.topic1.body": (
    "Tam denetim icin Matplotlib, guzel istatistiksel grafikler icin Seaborn. Ikisi birlikte "
    "grafik ihtiyacinin %99'unu karsilar."
),

"datascience.topic2.title": "Plotly — Etkilesimli Grafikler",
"datascience.topic2.body": (
    "Jupyter'de, web uygulamalarinda ve duragan HTML'de calisan guzel etkilesimli grafikler. "
    "Kaydirma, yakinlastirma, imlec balonlari — hepsi hazir gelir."
),

"datascience.topic3.title": "Jupyter Not Defterleri",
"datascience.topic3.body": (
    "Veri kesfi ve ogretim icin fiili standart. Kodu, markdown'i, denklemleri (LaTeX) ve zengin "
    "ciktilari tek bir belgede harmanlayin.\n\n"
    "JupyterLab modern IDE'dir; klasik Notebook hala hos ve hafiftir."
),

"datascience.topic4.title": "Polars — Cok Hizli DataFrame",
"datascience.topic4.body": (
    "Rust ile yazilmis DataFrame kutuphanesi. Cogu zaman Pandas'tan 5–30 kat hizlidir ve daha "
    "temiz, ifade tabanli bir arayuzu vardir. Bellekten buyuk veriler icin cok elverislidir."
),

"datascience.topic5.title": "Kesifsel Veri Analizi (EDA)",
"datascience.topic5.body": (
    "EDA her veri projesinin ilk adimidir: modellemeden once veriyi anlayin. Dagilimlara bakin, "
    "eksik degerleri bulun, aykiri degerleri saptayin ve korelasyonlari kesfedin. pandas-profiling "
    "ya da sweetviz tam EDA raporlarini kendiliginden uretir."
),

"datascience.topic6.title": "Oznitelik Muhendisligi",
"datascience.topic6.body": (
    "Oznitelik muhendisligi, ham veriyi makine ogrenmesi modellerinin daha iyi anladigi girdilere "
    "donusturur. Cogu zaman algoritma secmekten daha etkilidir. Kategorik degiskenleri kodlamayi, "
    "sayisallari olceklemeyi, etkilesim oznitelikleri olusturmayi ve tarihleri islemeyi kapsar."
),

"datascience.topic7.title": "Pandas GroupBy ve Toplulastirma",
"datascience.topic7.body": (
    "GroupBy veriyi gruplara boler, bir fonksiyon uygular ve sonuclari birlestirir. SQL'deki "
    "GROUP BY'in pandas karsiligidir. Bunu iyi ogrenirseniz is sorularinin cogunu bir iki satirda "
    "yanitlarsiniz."
),

# ══════════════════════════════════════════════════════════════════════════
# astronomy
# ══════════════════════════════════════════════════════════════════════════
"astronomy.title": "Astronomi",
"astronomy.desc": "astropy, skyfield, yildiz fizigi",

"astronomy.topic0.title": "astropy — Birimler, Koordinatlar, Zaman",
"astronomy.topic0.body": (
    "Astronominin standart kutuphanesi. Birimleri (km, parsek, Jy) isleyin, koordinat cerceveleri "
    "arasinda donusum yapin (ICRS, Galaktik) ve astronomik zaman olcekleriyle calisin."
),

"astronomy.topic1.title": "Skyfield — Gezegen Konumlari",
"astronomy.topic1.body": (
    "Gezegenlerin, uydularin, yildizlarin ve yapay uydularin duyarli konumlari. Yay saniyesinin "
    "altinda dogruluk icin JPL efemeridlerini kullanir."
),

"astronomy.topic2.title": "Yildiz Evrimi — Anakol",
"astronomy.topic2.body": (
    "Basit kutle-isinim gucu ve kutle-yaricap bagintilari. Gercek yildiz evrimi icin MESA "
    "(Modules for Experiments in Stellar Astrophysics) kullanilir."
),

"astronomy.topic3.title": "FITS Dosyalari — Astronomik Veri Bicimi",
"astronomy.topic3.body": (
    "FITS (Flexible Image Transport System), astronomik verilerin standart dosya bicimidir. "
    "astropy.io.fits, dunyanin dort bir yanindaki teleskoplardan gelen goruntuleri, tayflari ve "
    "tablolari okur."
),

"astronomy.topic4.title": "Tayf Olcum — Yildiz Tayflarini Cozumleme",
"astronomy.topic4.body": (
    "Tayfolcerler yildiz isigini dalga boylarina ayirir. Sogurma/salma cizgilerini cozumleyerek "
    "sicakligi, kimyasal bilesimi ve dikine hizi belirleriz."
),

"astronomy.topic5.title": "N Cisim Kutlecekim Benzetimi",
"astronomy.topic5.body": (
    "N cisim arasindaki kutlecekim etkilesimlerini benzetin — gezegenler, yildizlar ya da karanlik "
    "madde parcaciklari. Enerjinin korunmasi icin Leapfrog integrasyonu kullanilir."
),

"astronomy.topic6.title": "Radyo Astronomi — Sinyal Isleme",
"astronomy.topic6.body": (
    "Radyo teleskoplar cok zayif sinyalleri algilar ve yogun sayisal sinyal isleme gerektirir. "
    "FFT tabanli tayf cozumlemesi, pulsar sinyallerinin katlanmasi ve radyo frekansi girisiminin "
    "(RFI) temizlenmesi."
),

"astronomy.topic7.title": "Otegezegen Gecisi Tespiti",
"astronomy.topic7.body": (
    "Bir gezegen yildizinin onunden gectiginde parlaklik hafifce duser. Bu gecis fotometrisi "
    "yontemiyle binlerce otegezegen kesfedildi. lightkurve ile gecisleri benzetin ve saptayin."
),

# ══════════════════════════════════════════════════════════════════════════
# gamedev
# ══════════════════════════════════════════════════════════════════════════
"gamedev.title": "Oyun Gelistirme",
"gamedev.desc": "Pygame, Pyglet ve 2B/3B oyun temelleri",

"gamedev.topic0.title": "Pygame — Ilk Oyununuz",
"gamedev.topic0.body": (
    "30 satirda ziplayan bir top. Pygame, Python'da 2B oyun yapmaya baslamanin en kolay yoludur — "
    "oyun donguleri, olaylar ve goruntuleme ogrenmek icin idealdir."
),

"gamedev.topic1.title": "Pyglet — Modern OpenGL Oyunlari",
"gamedev.topic1.body": (
    "Pyglet, donanim hizlandirmasi icin yerel OpenGL kullanir. Pygame'den daha temiz bir arayuzu "
    "vardir, buyuk oyunlar icin daha uygundur, 3B goruntuleme ve golgelendiricileri destekler."
),

"gamedev.topic2.title": "Arcade — Dost Canlisi Oyun Cercevesi",
"gamedev.topic2.body": (
    "Pyglet uzerine kurulu Arcade'in arayuzu Pygame'den daha yalin ve daha Python'cadir. Fizik, "
    "grafik ogesi sistemleri ve dosemeli harita yukleyicileriyle birlikte gelir."
),

"gamedev.topic3.title": "Carpisma Algilama ve Fizik",
"gamedev.topic3.body": (
    "Carpisma algilama her oyunun bel kemigidir. Pygame dikdortgen tabanli AABB carpismasi sunar. "
    "Daha gercekci fizik icin pymunk kullanin (2B Chipmunk baglayicisi)."
),

"gamedev.topic4.title": "Grafik Sayfalari ve Canlandirma",
"gamedev.topic4.body": (
    "Grafik sayfalari (sprite sheet) bircok canlandirma karesini tek bir goruntude toplar. Bir kez "
    "yukleyin, her karede farkli bolgeyi cizdirin — ayri dosyalar yuklemekten hizlidir."
),

"gamedev.topic5.title": "Dosemeli Harita ve Tiled Tumlestirmesi",
"gamedev.topic5.body": (
    "Dosemeli haritalar dunyalari yeniden kullanilabilir dosemelerden kurar. Bolumleri Tiled "
    "duzenleyicisinde (ucretsiz) tasarlayin, TMX olarak disa aktarin ve pytiled-parser ya da "
    "arcade'in yerlesik yukleyicisiyle yukleyin."
),

"gamedev.topic6.title": "Pygame ile Ses ve Muzik",
"gamedev.topic6.body": (
    "pygame.mixer ses efektlerini ve arka plan muzigini yonetir. Ses efektleri icin OGG/WAV, muzik "
    "icin MP3/OGG dosyalari yukleyin. Ses duzeyini, kanallari ve dongu sayisini denetleyin."
),

"gamedev.topic7.title": "Oyun Durum Makinesi",
"gamedev.topic7.body": (
    "Durum makinesi (FSM) Menu, Oynaniyor, Duraklatildi ve Oyun Bitti durumlarini temiz bicimde "
    "ayirir. Her durum kendi olaylarini, guncellemelerini ve goruntulemesini yonetir — ic ice "
    "gecmis if/else zincirleri olmaz."
),

# ══════════════════════════════════════════════════════════════════════════
# gui
# ══════════════════════════════════════════════════════════════════════════
"gui.title": "Arayuz / Masaustu Uygulamalari",
"gui.desc": "PySide6, Tkinter, Textual — yerel uygulamalar gelistirin",

"gui.topic0.title": "PySide6 — Profesyonel Qt Arayuzleri",
"gui.topic0.body": (
    "VenvStudio'nun da kullandigi cerceve! Endustriyel saglamlikta bilesenler, Linux/macOS/"
    "Windows uzerinde yerel gorunum ve kapsamli bir olay sistemi."
),

"gui.topic1.title": "Tkinter — Yerlesik ve Basit",
"gui.topic1.body": (
    "Her Python kurulumuyla gelir. Varsayilan gorunumu cirkindir ama hizli araclar ve tek dosyalik "
    "betikler icin esi yoktur. Modern bir gorunum icin ttk ile birlikte kullanin."
),

"gui.topic2.title": "Textual — Uygulama Gibi Gorunen Terminal Arayuzleri",
"gui.topic2.body": (
    "CSS benzeri bicimlendirmeyle zengin terminal uygulamalari gelistirin. Tepkisel, eszamansiz "
    "ve capraz platform. Terminaliniz sonunda guzel gorunuyor."
),

"gui.topic3.title": "Yerlesimler ve Uyarlanir Arayuz",
"gui.topic3.body": (
    "PySide6 yerlesimleri pencere buyudukce bilesenleri kendiliginden yeniden boyutlandirir. "
    "QHBoxLayout, QVBoxLayout, QGridLayout ve QFormLayout dort temel tastir. Karmasik arayuzleri "
    "bunlari birlestirerek kurun."
),

"gui.topic4.title": "Sinyaller ve Yuvalar — Olay Sistemi",
"gui.topic4.body": (
    "Qt'nin sinyal/yuva duzenegi olaylari isleyicilere siki baglanti olmadan baglar. Yerlesik "
    "sinyalleri (clicked, textChanged) kullanin ya da Signal() ile kendi sinyalinizi tanimlayin."
),

"gui.topic5.title": "Is Parcaciklari — Arayuzu Tepkili Tutun",
"gui.topic5.body": (
    "Uzun suren isleri asla ana is parcaciginda calistirmayin — arayuz donar. QThread ya da "
    "concurrent.futures kullanin. Sonuclari sinyallerle geri iletin."
),

"gui.topic6.title": "Sistem Tepsisi ve Bildirimler",
"gui.topic6.body": (
    "QSystemTrayIcon uygulamanizin sistem tepsisinde yasamasini saglar. Bildirim gosterin, baglam "
    "menusu sunun ve tepsi simgesine tiklandiginda ana pencereyi gizleyip gosterin."
),

"gui.topic7.title": "Tkinter — Yerlesik Arayuz",
"gui.topic7.body": (
    "Tkinter Python ile birlikte gelir — kurulum gerekmez. Basit araclar ve betikler icin cok "
    "uygundur. Modern bir gorunum icin ttk temali bilesenleri destekler."
),

"gui.topic8.title": "Dosya Iletisim Kutulari ve Ayarlarin Saklanmasi",
"gui.topic8.body": (
    "QFileDialog yerel dosya secicilerini acar. QSettings kullanici tercihlerini isletim sisteminin "
    "kendi konumunda saklar (Windows'ta Kayit Defteri, Linux'ta ~/.config, macOS'ta plist)."
),

# ══════════════════════════════════════════════════════════════════════════
# web
# ══════════════════════════════════════════════════════════════════════════
"web.title": "Web Gelistirme",
"web.desc": "FastAPI, Flask, Django — web API'leri ve uygulamalari gelistirin",

"web.topic0.title": "FastAPI — Modern Eszamansiz API'ler",
"web.topic0.body": (
    "Kendiliginden OpenAPI belgeleri, tur ipucu dogrulamasi, kutudan cikar cikmaz async/await. "
    "2026'da yeni Python web API'leri icin ilk secenek."
),

"web.topic1.title": "Flask — Yalin ve Klasik",
"web.topic1.body": (
    "Klasik mikro cerceve. Kucuk bir cekirdek, devasa bir ekosistem. Yiginiz uzerinde tam denetim "
    "istediginizde bicilmis kaftandir."
),

"web.topic2.title": "Streamlit — Dakikalar Icinde Veri Uygulamalari",
"web.topic2.body": (
    "Bir Python betigini HTML ya da JS yazmadan web uygulamasina cevirin. Makine ogrenmesi "
    "tanitimlari, gosterge panolari ve sirket ici araclar icin mukemmeldir."
),

"web.topic3.title": "httpx — Modern HTTP Istemcisi",
"web.topic3.body": (
    "requests'in halefi. Ayni dost canlisi arayuz, ustune eszamansiz destek ve HTTP/2. Betikler, "
    "kaziyicilar ve API istemcileri icin kullanin."
),

"web.topic4.title": "Django — Tam Yigin Web Cercevesi",
"web.topic4.body": (
    "Django, Python'un her sey dahil web cercevesidir. ORM, yonetim paneli, kimlik dogrulama, "
    "formlar ve sablon motoru hazir gelir. Icerik siteleri, gosterge panolari ve veritabani "
    "destekli bir web uygulamasina hizlica ihtiyac duyan her proje icin mukemmeldir."
),
"web.topic4.tip": (
    "Django proje yapisi:\n"
    "  myproject/\n"
    "    manage.py\n"
    "    myproject/settings.py\n"
    "    myapp/models.py     <- veritabani tablolari\n"
    "    myapp/views.py      <- istek isleyiciler\n"
    "    myapp/urls.py       <- URL yonlendirme\n"
    "    myapp/templates/    <- HTML sablonlari\n\n"
    "Temel komutlar:\n"
    "  django-admin startproject mysite\n"
    "  python manage.py startapp blog\n"
    "  python manage.py makemigrations\n"
    "  python manage.py migrate\n"
    "  python manage.py runserver"
),

"web.topic5.title": "WebSocket ve Gercek Zamanli Uygulamalar",
"web.topic5.body": (
    "WebSocket, tarayici ile sunucu arasinda kalici ve cift yonlu bir baglanti saglar. Canli "
    "gosterge panolari, sohbet uygulamalari, ortak calisma araclari ve akan makine ogrenmesi "
    "sonuclari icin kullanin. FastAPI WebSocket'i dogrudan destekler. Olceklendirme icin "
    "websockets ya da socket.io kullanin."
),

"web.topic6.title": "REST API Tasariminda Iyi Uygulamalar",
"web.topic6.body": (
    "Iyi tasarlanmis bir REST API, HTTP yontemlerini dogru kullanir, tutarli JSON dondurur ve "
    "dogru durum kodlariyla hata mesajlari icerir. Bu kaliplar API'nizi ongorulebilir ve kullanimi "
    "kolay kilar."
),
"web.topic6.tip": (
    "HTTP yontemleri:\n"
    "  GET    /items          tum ogeleri listele\n"
    "  GET    /items/{id}     tek oge getir\n"
    "  POST   /items          yeni oge olustur\n"
    "  PUT    /items/{id}     ogeyi degistir\n"
    "  PATCH  /items/{id}     alanlari guncelle\n"
    "  DELETE /items/{id}     ogeyi sil\n\n"
    "Durum kodlari:\n"
    "  200 OK        201 Olusturuldu    204 Icerik Yok\n"
    "  400 Hatali Istek  401 Yetkisiz  404 Bulunamadi\n"
    "  422 Dogrulama Hatasi  500 Sunucu Hatasi"
),

"web.topic7.title": "Celery — Arka Plan Gorevleri ve Is Kuyruklari",
"web.topic7.body": (
    "Celery, Python gorevlerini arka planda eszamansiz calistirir. E-posta gondermek, goruntu "
    "islemek, makine ogrenmesi cikarimi yapmak, yavas API'leri cagirmak — bunlari Celery "
    "iscilerine devredin ki web sunucunuz tepkili kalsin. Mesaj araci olarak Redis ya da RabbitMQ "
    "kullanir."
),
"web.topic7.tip": (
    "Celery is akisi:\n"
    "  1. Gorevi @celery.task dekoratoruyle tanimlayin\n"
    "  2. Web gorunumunuzden task.delay(args) cagirin\n"
    "  3. Celery iscisi gorevi alir ve calistirir\n"
    "  4. Sonuc arka ucta saklanir (Redis/VT)\n\n"
    "Isciyi baslatin:\n"
    "  celery -A myapp worker --loglevel=info\n\n"
    "Gorevleri izleyin:\n"
    "  celery -A myapp flower  (web panosu)"
),

# ══════════════════════════════════════════════════════════════════════════
# testing
# ══════════════════════════════════════════════════════════════════════════
"testing.title": "Test ve Kod Kalitesi",
"testing.desc": "pytest, mypy, ruff, pre-commit — guvenle yayinlayin",

"testing.topic0.title": "pytest — Test Standardi",
"testing.topic0.body": (
    "unittest'ten daha yalin; guclu fixture'lari ve eklentileri vardir. Her Python projesinde "
    "beklenen test aracidir."
),

"testing.topic1.title": "ruff — Yildirim Hizinda Linter",
"testing.topic1.body": (
    "Rust ile yazilmistir, flake8/pylint'ten 10-100 kat hizlidir. Bicimlendirmeyi de yapar (Black "
    "yerine dogrudan gecer) ve sorunlarin cogunu kendiliginden duzeltir."
),

"testing.topic2.title": "mypy — Statik Tur Denetimi",
"testing.topic2.body": (
    "Tur hatalarini calistirmadan once yakalar. Python'un tur ipuclari dis kazanir — None "
    "cozumlemelerini, yanlis arguman turlerini ve dahasini derleme aninda bulun."
),

"testing.topic3.title": "pre-commit — Otomatik Git Kancalari",
"testing.topic3.body": (
    "Her git commit oncesinde ruff, mypy ve diger denetimleri kendiliginden calistirin. Bir daha "
    "yanlislikla bicimlenmemis kod gondermeyin."
),

"testing.topic4.title": "pytest — Fixture ve Parametrize",
"testing.topic4.body": (
    "pytest fixture'lari hazirlik kodunu testler arasinda paylasir. @pytest.mark.parametrize ayni "
    "testi bircok girdiyle kendiliginden calistirir. Ikisi birlikte test tekrarini ortadan kaldirir "
    "ve test takiminizi yalin tutar."
),

"testing.topic5.title": "Hypothesis — Ozellik Tabanli Test",
"testing.topic5.body": (
    "Belirli test durumlari yazmak yerine Hypothesis yuzlerce rastgele girdi uretir ve aklinizdan "
    "bile gecmeyen ucdurumlari bulur. Ozellikle bir-eksik hatalarini, tasma hatalarini ve kodlama "
    "sorunlarini bulmakta cok gucludur."
),

"testing.topic6.title": "GitHub Actions ile CI/CD",
"testing.topic6.body": (
    "GitHub Actions testlerinizi her gonderimde ve her cekme isteginde kendiliginden calistirir. "
    ".github/workflows/ icinde bir is akisi YAML dosyasi tanimlayin; GitHub bunu kendi "
    "sunucularinda ucretsiz calistirir. Hatalari main'e ulasmadan yakalayin."
),

"testing.topic7.title": "Kod Kapsami — Neyi Olcmeli",
"testing.topic7.body": (
    "Kapsam, testler sirasinda kodunuzun hangi satirlarinin calistigini olcer. Yuksek kapsam hatasiz "
    "kod guvencesi vermez ama hangi bolumlerin test edilmedigini gosterir. Kritik is mantiginda "
    "%80 ve ustunu hedefleyin; her seyde %100 kapsam genelde gereginden fazladir."
),
"testing.topic7.tip": (
    "pytest-cov komutlari:\n"
    "  pytest --cov=src                  temel rapor\n"
    "  pytest --cov=src --cov-report=html  HTML rapor\n"
    "  pytest --cov=src --cov-fail-under=80  %80 altinda basarisiz say\n\n"
    "Nereye odaklanmali:\n"
    "  - Cekirdek is mantigi: %90+ hedefleyin\n"
    "  - Hata yonetimi yollari: cogu zaman test edilmez\n"
    "  - Yardimci fonksiyonlar: %100'e ulasmak kolaydir\n"
    "  - Arayuz kodu: test etmesi zor, onceligi dusuk"
),

# ══════════════════════════════════════════════════════════════════════════
# automation
# ══════════════════════════════════════════════════════════════════════════
"automation.title": "Otomasyon ve DevOps",
"automation.desc": "Betikler, gorevler, zamanlama, yayina alma",

"automation.topic0.title": "pathlib — Modern Dosya Yollari",
"automation.topic0.body": (
    "os.path.join'i unutun! pathlib, dosya ve dizinlerle calismanin modern, nesne yonelimli "
    "yoludur — varsayilan olarak capraz platformdur."
),

"automation.topic1.title": "Click — Guzel Komut Satiri Araclari",
"automation.topic1.body": (
    "Komut satiri araclarini dekoratorlerle gelistirin. Kendiliginden yardim ekranlari, arguman "
    "cozumleme, ic ice komutlar — hepsi okunakli kalarak."
),

"automation.topic2.title": "Rich — Guzel Terminal Ciktisi",
"automation.topic2.body": (
    "Ilerleme cubuklari, tablolar, soz dizimi renklendirilmis kod, markdown, hata izleri — hepsi "
    "terminalinizde goz alici. Betikleriniz bu kadar guzel gorunmeyi hak ediyor."
),

"automation.topic3.title": "Selenium / Playwright — Tarayici Otomasyonu",
"automation.topic3.body": (
    "Kaziyma, test ya da botlar icin web tarayicilarini otomatiklestirin. Playwright modern "
    "secimdir — Selenium'dan hem daha hizli hem daha guvenilir."
),

"automation.topic4.title": "subprocess — Sistem Komutlarini Calistirma",
"automation.topic4.body": (
    "subprocess, Python'dan kabuk komutlari calistirir ve ciktilarini yakalar. Dis araclari "
    "cagirmak, betik calistirmak, dosyalari komut satiri araclariyla islemek ya da sistem yonetimi "
    "gorevlerini otomatiklestirmek icin kullanin."
),

"automation.topic5.title": "Docker + Python — Uygulamalari Kapsayicilastirma",
"automation.topic5.body": (
    "Docker, Python uygulamanizi ve tum bagimliliklarini her yerde ayni calisan bir kapsayiciya "
    "paketler. Artik 'benim makinemde calisiyor' yok. Bir Dockerfile yazin, imge olusturun ve "
    "istediginiz yere dagitin."
),
"automation.topic5.tip": (
    "Docker ipuclari:\n"
    "  python:3.12-slim    python:3.12'den daha kucuk imge\n"
    "  .dockerignore       .venv, __pycache__, .git'i disla\n"
    "  --no-cache-dir      daha kucuk imge (pip onbellegi yok)\n"
    "  docker compose up   cok kapsayicili uygulamalari calistir"
),

"automation.topic6.title": "schedule ve APScheduler — Gorev Zamanlama",
"automation.topic6.body": (
    "Python fonksiyonlarini zamanlanmis calistirin: her dakika, her gun 09:00'da, her Pazartesi. "
    "schedule basit ve essuremlidir. APScheduler ise cron ifadeleri ve kalici is deposuyla daha "
    "gucludur."
),

"automation.topic7.title": "Fabric ve Paramiko — Uzaktan Otomasyon",
"automation.topic7.body": (
    "Fabric, Python kodunu ve kabuk komutlarini SSH uzerinden uzak sunucularda calistirir. Tek bir "
    "Python betiginden yayina almalari otomatiklestirin, veritabani gocleri calistirin, servisleri "
    "yeniden baslatin ve sunuculari yonetin — Ansible ya da Bash gerekmez."
),

# ══════════════════════════════════════════════════════════════════════════
# rust
# ══════════════════════════════════════════════════════════════════════════
"rust.title": "Rust ↔ Python",
"rust.desc": "PyO3, maturin — Python'u Rust ile hizlandirin",

"rust.topic0.title": "PyO3 — Python icin Rust Eklentileri",
"rust.topic0.body": (
    "Yerel Python eklentilerini Rust ile yazin. 10-100 kat hizlanma, GIL kisiti yok, tam Python "
    "API erisimi. polars, pydantic v2 ve ruff tarafindan kullanilir."
),

"rust.topic1.title": "maturin — Rust Wheel'leri Derleyin ve Yayinlayin",
"rust.topic1.body": (
    "PyO3 eklentilerini derlemek icin resmi arac. Tek komutla manylinux, macOS ve Windows "
    "wheel'leri olusturur. PyPI'ya yayinlamayi da ustlenir."
),

"rust.topic2.title": "uv — Rust Destekli Paket Yoneticisi",
"rust.topic2.body": (
    "Astral'dan (ruff, PyOxidizer ekibi). pip'ten 10-100 kat hizli. Bagimliliklari dakikalar "
    "yerine milisaniyeler icinde cozen, dogrudan yerine gecen bir arac."
),

"rust.topic3.title": "Maturin — Rust Eklentilerini Derleyin ve Yayinlayin",
"rust.topic3.body": (
    "Maturin, PyO3 projelerini derler ve PyPI'ya yayinlar. Tek komut Linux, macOS ve Windows icin "
    "wheel'ler olusturur. Rust kodundan `pip install`'a giden en kisa yol."
),

"rust.topic4.title": "cffi ve ctypes — Python'dan C/C++ Cagirma",
"rust.topic4.body": (
    "Her sey Rust gerektirmez. ctypes standart kutuphanededir, cffi daha kullanislidir. Ikisi de "
    "derlenmis C kutuphanelerini sarmalayici yazmadan cagirmanizi saglar — eski kod tabanlari icin "
    "cok elverislidir."
),

"rust.topic5.title": "Polars — Rust Destekli DataFrame",
"rust.topic5.body": (
    "Polars, Rust ile yazilmis bir DataFrame kutuphanesidir — buyuk veri kumelerinde genellikle "
    "pandas'tan 5–50 kat hizlidir. Tembel degerlendirme bir sorgu plani kurar ve calistirmadan "
    "once eniyiler."
),

"rust.topic6.title": "Ruff — Rust Destekli Python Linter",
"rust.topic6.body": (
    "Ruff; flake8, isort, pyupgrade ve digerlerinin yerine gecer — Rust ile yazildigi icin 10–100 "
    "kat hizlidir. pyproject.toml icinde yapilandirilir, CI dostudur ve duzenleyicilerle "
    "tumlesiktir."
),

# ══════════════════════════════════════════════════════════════════════════
# tools
# ══════════════════════════════════════════════════════════════════════════
"tools.title": "Gelistirme Araclari",
"tools.desc": "Bicimlendiriciler, linterlar, hata ayiklayicilar, profilleyiciler",

"tools.topic0.title": "black — Odun Vermeyen Bicimlendirici",
"tools.topic0.body": (
    "Kodunuzu sifir yapilandirmayla bicimlendirin. Python toplulugunun standardi — ruff-format'in "
    "uyumlu oldugu arac."
),

"tools.topic1.title": "icecream — print()'ten Iyisi",
"tools.topic1.body": (
    "`print(f'x={x}')` yerine `ic(x)` yazin. Degisken adlarini kendiliginden algilar, renk ekler, "
    "dosya ve satir bilgisini gosterir. Hata ayiklama akisiniz size tesekkur edecek."
),

"tools.topic2.title": "py-spy — Calisan Python'u Profilleyin",
"tools.topic2.body": (
    "Herhangi bir Python surecine baglanabilen orneklemeli profilleyici — kod degisikligi "
    "gerektirmez. Uretimde calisir, darbogazlari saniyeler icinde bulur."
),

"tools.topic3.title": "Poetry ve uv — Modern Bagimlilik Yonetimi",
"tools.topic3.body": (
    "pip'in otesinde: bu araclar kilit dosyalarini, sanal ortamlari ve yayinlamayi tek elden "
    "yonetir. Poetry olgun, uv ise hizli yeni gelen."
),

"tools.topic4.title": "rich — Guzel Terminal Ciktisi",
"tools.topic4.body": (
    "rich; renkler, tablolar, ilerleme cubuklari ve soz dizimi renklendirmesiyle terminal ciktisini "
    "guzellestirir."
),

"tools.topic5.title": "Loguru — Daha Iyi Gunlukleme",
"tools.topic5.body": (
    "Loguru, Python'un logging modulunun yerine daha yalin bir arayuz koyar. Renkli cikti, dosya "
    "dondurme ve kendiliginden hata izleri."
),

"tools.topic6.title": "Typer — Tur Ipuclarindan Komut Satiri",
"tools.topic6.body": (
    "Typer, Python tur ipuclarindan komut satiri araclari kurar. Turlendirilmis bir fonksiyon "
    "yazin; Typer --help ekranini ve arguman cozumlemesini uretsin."
),

"tools.topic7.title": "dotenv — Sirlari Guvenle Yonetin",
"tools.topic7.body": (
    "API anahtarlarini asla koda gomuleyin. Onlari bir .env dosyasinda saklayin, python-dotenv ile "
    "yukleyin ve .env'i .gitignore'a ekleyin."
),

# ══════════════════════════════════════════════════════════════════════════
# core_libs
# ══════════════════════════════════════════════════════════════════════════
"core_libs.title": "Temel Kutuphaneler",
"core_libs.desc": "NumPy, Pandas, Matplotlib, Seaborn, Plotly, Requests, Pillow",

"core_libs.topic0.title": "NumPy — Diziler ve Vektorlestirilmis Matematik",
"core_libs.topic0.body": (
    "NumPy, bilimsel Python'un temelidir. ndarray size saf Python soz diziminde C hizinda dizi "
    "islemleri verir. Yayma (broadcasting), farkli bicimdeki diziler uzerinde donguye gerek "
    "kalmadan islem yapmanizi saglar."
),

"core_libs.topic1.title": "Pandas — DataFrame ve Veri Duzenleme",
"core_libs.topic1.body": (
    "Pandas, Python'un Excel'idir — ama programlanabilir. DataFrame, etiketli satir ve sutunlari "
    "olan bir tablodur. Tablo verilerini dakikalar icinde yukleyin, temizleyin, donusturun, "
    "birlestirin ve cozumleyin."
),

"core_libs.topic2.title": "Matplotlib — Grafik Temelleri",
"core_libs.topic2.body": (
    "Matplotlib, Python gorsellestirmesinin temel tasidir. Her piksel uzerinde tam denetim — "
    "eksenler, isaretler, renkler, aciklamalar. pyplot, hizli grafikler icin MATLAB benzeri bir "
    "arayuz sunar."
),

"core_libs.topic3.title": "Seaborn — Istatistiksel Gorsellestirme",
"core_libs.topic3.body": (
    "Seaborn, Matplotlib uzerine guzel varsayilanlar ve istatistiksel grafikler icin ust duzey "
    "fonksiyonlar ekler. Isi haritalari, keman grafikleri, cift grafikleri — her biri tek satir."
),

"core_libs.topic4.title": "Plotly — Etkilesimli Grafikler",
"core_libs.topic4.body": (
    "Plotly, yakinlastirilabilen, kaydirilabilen ve imlecle bilgi gosteren etkilesimli grafikler "
    "olusturur. plotly.express ust duzey arayuzdur — cogu grafik turu icin tek satir yeter. "
    "Jupyter'de, tarayicilarda ve Dash uygulamalarinda calisir."
),

"core_libs.topic5.title": "Requests — Insanlar icin HTTP",
"core_libs.topic5.body": (
    "En cok indirilen Python paketi. GET, POST, kimlik dogrulama, oturumlar, zaman asimlari — "
    "hepsi temiz bir arayuzle. Eszamansiz HTTP icin httpx kullanin."
),

"core_libs.topic6.title": "Pillow — Goruntu Isleme",
"core_libs.topic6.body": (
    "Pillow (PIL catallanmasi) goruntuleri acar, duzenler ve kaydeder. Yeniden boyutlandirma, "
    "kirpma, dondurme, suzme, metin yazma — hepsi ImageMagick olmadan."
),

"core_libs.topic7.title": "rich — Guzel Terminal Ciktisi",
"core_libs.topic7.body": (
    "rich; renkler, tablolar, ilerleme cubuklari, soz dizimi renklendirilmis kod ve markdown "
    "gosterimiyle terminal ciktisini guzellestirir. Cirkin print() cagrilarini rich.print() ile "
    "degistirin, aninda fark gorun."
),

"core_libs.topic8.title": "Loguru — Daha Iyi Gunlukleme",
"core_libs.topic8.body": (
    "Loguru, Python'un standart logging modulunun yerine cok daha yalin bir arayuz koyar. Renkli "
    "cikti, dosya dondurme, yapilandirilmis gunlukler ve hata izleri — hepsi tek satirlik "
    "kurulumla."
),

"core_libs.topic9.title": "Typer — Tur Ipuclariyla Komut Satiri Uygulamalari",
"core_libs.topic9.body": (
    "Typer, Python tur ipuclarindan komut satiri arayuzleri kurar. Turlendirilmis parametreleri "
    "olan bir fonksiyon yazin — Typer --help ekranini, arguman cozumlemesini ve sekme tamamlamayi "
    "kendiliginden uretir. Click uzerine kuruludur."
),

"core_libs.topic10.title": "dotenv — Ortam Degiskenleri",
"core_libs.topic10.body": (
    "Sirlari (API anahtarlari, parolalar, veritabani adresleri) asla kodunuza gomuleyin. Onlari bir "
    ".env dosyasinda saklayin, python-dotenv ile yukleyin ve .env'i .gitignore'a ekleyin. Bu kalip "
    "hem gelistirmede hem uretimde calisir."
),

# ══════════════════════════════════════════════════════════════════════════
# finance
# ══════════════════════════════════════════════════════════════════════════
"finance.title": "Veri ve Finans",
"finance.desc": "yfinance, pandas-ta, Prophet, ARIMA, portfoy cozumlemesi",

"finance.topic0.title": "yfinance — Hisse ve Piyasa Verisi",
"finance.topic0.body": (
    "yfinance; Yahoo Finance'ten gecmis OHLCV verilerini, temettuleri, bolunmeleri ve sirket "
    "bilgilerini indirir. Ucretsizdir, API anahtari gerektirmez."
),

"finance.topic1.title": "Zaman Serisi — ARIMA ve Ongoru",
"finance.topic1.body": (
    "ARIMA (Ozbaglanimli Butunlesik Hareketli Ortalama), zaman serisi ongorusune klasik "
    "yaklasimdir. statsmodels; ARIMA, SARIMA ve SARIMAX sunar."
),

"finance.topic2.title": "Prophet — Facebook'un Ongoru Araci",
"finance.topic2.body": (
    "Prophet; tatilleri, mevsimselligi ve eksik verileri kendiliginden isler. Is dunyasi zaman "
    "serilerinde (satis, trafik, talep) cok iyi calisir. ds (tarih) ve y (deger) sutunlari olan "
    "bir DataFrame ister."
),

"finance.topic3.title": "Portfoy Cozumlemesi ve Risk Olcutleri",
"finance.topic3.body": (
    "Sharpe orani, maksimum dusus, riske maruz deger (VaR), korelasyon — bir portfoyu "
    "degerlendirmek icin gerekli temel olcutler. Saf Python/pandas, ucretli veri gerekmez."
),

"finance.topic4.title": "pandas-ta ile Teknik Cozumleme",
"finance.topic4.body": (
    "pandas-ta, 130'dan fazla teknik gostergeyi DataFrame metodu olarak ekler. RSI, MACD, "
    "Bollinger Bantlari, EMA — her biri tek satir. Tam alim satim sinyali hatlari kurmak icin "
    "yfinance ile birlikte kullanin."
),

"finance.topic5.title": "Bir Alim Satim Stratejisini Geriye Donuk Test Etme",
"finance.topic5.body": (
    "Geriye donuk test, bir stratejinin gecmis veride nasil sonuc verecegini denetler. Ileriye "
    "bakis yanliligina (yanlislikla gelecek veriyi kullanmak) ve asiri uyuma her zaman dikkat "
    "edin. Gecmis veride calisan bir strateji gelecekte de calisacak demek degildir."
),

"finance.topic6.title": "darts — Zaman Serisini Kolaylastirin",
"finance.topic6.body": (
    "darts butunlesik bir zaman serisi kutuphanesidir: ARIMA, Prophet, N-BEATS, Transformer ve "
    "30'dan fazla model ayni arayuzu paylasir. Herhangi bir modeli .fit(series) ile egitin, "
    ".predict(n) ile ongoru alin."
),

"finance.topic7.title": "QuantStats — Portfoy Performans Raporu",
"finance.topic7.body": (
    "QuantStats profesyonel portfoy performans raporlari uretir. Tek fonksiyon cagrisi tam bir "
    "rapor olusturur: Sharpe, Sortino, maksimum dusus, aylik getiri isi haritasi, hareketli "
    "olcutler — bir nicelikcinin ihtiyac duydugu her sey."
),

# ══════════════════════════════════════════════════════════════════════════
# llm
# ══════════════════════════════════════════════════════════════════════════
"llm.title": "Yapay Zeka / LLM",
"llm.desc": "OpenAI, Ollama, LangChain, HuggingFace, gomuler, RAG",

"llm.topic0.title": "OpenAI API — Sohbet Tamamlamalari",
"llm.topic0.body": (
    "OpenAI Python SDK'si GPT-4o, o1 ve digerlerini cagirmanizi saglar. Sohbet tamamlamalari, "
    "akis, fonksiyon cagirma, gorme — hepsi temiz bir arayuzde. Ortaminizda OPENAI_API_KEY "
    "tanimlayin."
),

"llm.topic1.title": "Ollama — LLM'leri Yerelde Calistirin",
"llm.topic1.body": (
    "Ollama, acik kaynak buyuk dil modellerini (Llama 3, Mistral, Phi-3, Gemma) kendi makinenizde "
    "calistirir — API anahtari yok, bulut yok, maliyet yok. Python SDK'si gecisi kolaylastirmak "
    "icin OpenAI API'sini yansitir."
),

"llm.topic2.title": "Gomuler ve Anlamsal Arama",
"llm.topic2.body": (
    "Gomuler (embedding) metni vektore cevirir. Benzer anlam = benzer vektor. Yerel gomuler icin "
    "sentence-transformers kullanin, sonra ilgili belgeleri bulmak icin kosinus benzerligi ya da "
    "bir vektor veritabani kullanin."
),

"llm.topic3.title": "RAG — Getirmeyle Zenginlestirilmis Uretim",
"llm.topic3.body": (
    "RAG, LLM yanitlarini kendi belgelerinize dayandirir. Belgeleri parcalayin, gomun, vektor "
    "veritabaninda saklayin, ilgili parcalari getirin ve soruyla birlikte LLM'e gonderin. "
    "Uydurmayi carpici bicimde azaltir."
),

"llm.topic4.title": "HuggingFace Transformers — Yerel Modeller",
"llm.topic4.body": (
    "HuggingFace 500.000'den fazla modeli barindirir. transformers kutuphanesi bunlari yerelde "
    "calistirmanizi saglar: metin uretimi, siniflandirma, varlik tanima, ozetleme, ceviri."
),

"llm.topic5.title": "LangChain — LLM Uygulama Cercevesi",
"llm.topic5.body": (
    "LangChain istemleri, modelleri, araclari ve bellegi zincirler. Sohbet botlari, belge soru "
    "yanit sistemleri, etmenler ve hatlar kurun. OpenAI, Ollama, Anthropic ve 50'den fazla "
    "saglayiciyla calisir."
),

"llm.topic6.title": "Istem Muhendisliginde Iyi Uygulamalar",
"llm.topic6.body": (
    "Isteminizi nasil ifade ettiginiz, LLM ciktisinin kalitesini carpici bicimde etkiler. Iyi "
    "istemler belirgindir, ornek verir, cikti bicimini tanimlar ve baglami belirler. Kotu istemler "
    "genel gecer ve hedef disi yanitlar alir."
),

"llm.topic7.title": "Vektor Veritabanlari — ChromaDB ve Pinecone",
"llm.topic7.body": (
    "Vektor veritabanlari gomuleri verimli saklar ve arar. Tam deger eslestiren siradan "
    "veritabanlarinin aksine, vektor veritabanlari anlamca benzer ogeleri bulur. ChromaDB yerelde "
    "Python icinde calisir. Pinecone ve Weaviate bulut barindirmalidir."
),

# ══════════════════════════════════════════════════════════════════════════
# ai_concepts
# ══════════════════════════════════════════════════════════════════════════
"ai_concepts.title": "Yapay Zeka Kavramlari",
"ai_concepts.desc": "Makine ogrenmesi, derin ogrenme, Transformer ve zaman serisi — gorsel hizlandirilmis dersler",

"ai_concepts.topic0.title": "Makine Ogrenmesi 101",
"ai_concepts.topic0.body": (
    "**Makine ogrenmesi** = elle yazilmis kurallari izlemek yerine veriden oruntu ogrenen "
    "programlar.\n\n"
    "Uc ana yaklasim:\n"
    "• **Gozetimli** — etiketli orneklerden ogrenir (istenmeyen posta / degil)\n"
    "• **Gozetimsiz** — etiketsiz veride yapi bulur (kumeleme)\n"
    "• **Pekistirmeli** — deneme ve odulle ogrenir (oyun etmenleri, robotik)"
),
"ai_concepts.topic0.tip": (
    "Altin kural: **verinizi ayirin** — bir kisminda egitin, gorulmemis veride degerlendirin. "
    "Yalnizca egitim kumesini ezberleyen bir model *asiri uyum* gosteriyordur."
),

"ai_concepts.topic1.title": "Yapay Sinir Aglari ve Derin Ogrenme",
"ai_concepts.topic1.body": (
    "**Yapay sinir agi**, basit birimlerden (noron) olusan katmanlari ust uste yigar. Her katman "
    "girdisini donusturur; derinlik, agin hiyerarsik ozellikler ogrenmesini saglar (kenarlar → "
    "sekiller → nesneler).\n\n"
    "Egitim = **geri yayilim**: yitimi hesapla, gradyanlari geriye akit, her agirligi birazcik "
    "oynat (gradyan inisi)."
),
"ai_concepts.topic1.tip": (
    "Kucuk baslayin. Temiz veride 2 katmanli bir ag, daginik veride 50 katmanli agi geride birakir. "
    "**GPU onemlidir**: egitim matris matematigidir — donanim rehberligi icin Yerel LLM konularina "
    "bakin."
),

"ai_concepts.topic2.title": "CNN ile RNN — Hangi Mimari Ne Zaman?",
"ai_concepts.topic2.body": (
    "• **CNN** (Evrisimli): girdi uzerinde kucuk suzgecler gezdirir — **goruntuler** ve izgara "
    "benzeri her veri icin mukemmeldir.\n"
    "• **RNN/LSTM** (Yinelemeli): dizileri bellekle adim adim isler — **metin ve zaman serisi** "
    "icin klasik secim (bugun cogunlukla Transformer'lar aldi ama bilmeye deger)."
),
"ai_concepts.topic2.tip": (
    "Genel kural (2026): goruntuler → CNN ya da Vision Transformer; metin/diziler → Transformer; "
    "kisitli kaynakla kucuk sirali veri → LSTM hala uygun."
),

"ai_concepts.topic3.title": "Transformer'lar ve Dikkat",
"ai_concepts.topic3.body": (
    "**Transformer** (2017, *Attention Is All You Need*) yinelemenin yerine **oz-dikkati** koydu: "
    "her simge ayni anda diger tum simgelere bakar ve *neyin onemli oldugune* karar verir.\n\n"
    "Neden kazandi: paralel egitim (adim adim degil), uzun erimli baglam ve olceklenebilirlik — "
    "GPT, Claude, LLaMA hepsi Transformer'dir."
),
"ai_concepts.topic3.tip": (
    "**Simgeler ≠ kelimeler** — metin alt kelime parcalarina bolunur. Baglam penceresi, modelin ayni "
    "anda bakabildigi simge sayisidir. Kullandiginiz her LLM'in arkasindaki mimari budur."
),

"ai_concepts.topic4.title": "LLM'ler — On Egitim, Ince Ayar, RAG",
"ai_concepts.topic4.body": (
    "**Buyuk dil modeli**, bir sonraki simgeyi tahmin etmek uzere internet olceginde metinle "
    "egitilmis devasa bir Transformer'dir.\n\n"
    "Birini *kendi* probleminize uyarlamanin uc yolu:\n"
    "1. **Istemleme** — iyi sorun (en ucuzu)\n"
    "2. **RAG** — belgelerinizi getirin, isteme yerlestirin\n"
    "3. **Ince ayar** (LoRA/QLoRA) — agirliklari gercekten guncelleyin"
),
"ai_concepts.topic4.tip": (
    "Yerelde mi calistiriyorsunuz? **Her seyi VRAM belirler**: 7B nicemlenmis ≈ 6-8 GB, 70B icin "
    "birden fazla GPU gerekir. Tek tikla baslamak icin Ollama baslatici kartina bakin."
),

"ai_concepts.topic5.title": "Zaman Serisi Ongorusu",
"ai_concepts.topic5.body": (
    "**Zaman serisi** = zaman sirasi olan veri (satis, algilayici, fiyat). Sira onemlidir — bu "
    "yuzden alisilmis rastgele egitim/test ayrimi **yanlistir**.\n\n"
    "Klasik ayristirma: **Egilim + Mevsimsellik + Artik**. Modeller: ARIMA/Prophet (klasik), gecikme "
    "oznitelikleri uzerinde gradyan artirma ya da cok serili buyuk veri icin Transformer'lar."
),
"ai_concepts.topic5.tip": (
    "Once her zaman **saf taban cizgisini** gecin (yarin = bugun). Gosterisli modellerin cogu bunu "
    "basaramaz. Gecikme oznitelikleri + LightGBM acimasiz derecede guclu bir baslangictir."
),

# ══════════════════════════════════════════════════════════════════════════
# async_concurrency
# ══════════════════════════════════════════════════════════════════════════
"async_concurrency.title": "Eszamansizlik ve Eszamanlilik",
"async_concurrency.desc": "asyncio, eszamansiz HTTP ve G/C agirlikli isler icin arka plan kuyruklari",

"async_concurrency.topic0.title": "async / await — Temeller",
"async_concurrency.topic0.body": (
    "Eszamansizlik, tek bir is parcaciginin binlerce G/C agirlikli isi (ag, disk) her bekleme "
    "aninda gecis yaparak idare etmesini saglar. `async def` bir yordam tanimlar; `await` yavas bir "
    "cagri calisirken denetimi birakir. Bu, is parcacigi olmadan eszamanliliktir — alisilmis "
    "durumlarda kilit gerekmez."
),
"async_concurrency.topic0.tip": (
    "Genel kural: eszamansizlik G/C agirlikli islerde (cok sayida ag cagrisi) parlar. Islemci "
    "agirlikli isler icin multiprocessing kullanin — async ise yaramaz."
),

"async_concurrency.topic1.title": "HTTPX ve aiohttp — Eszamansiz HTTP",
"async_concurrency.topic1.body": (
    "100 API cagrisini tek tek yapmak yavastir, cunku her biri bir oncekini bekler. Eszamansiz HTTP "
    "istemcileri bunlari eszamanli baslatir. HTTPX, requests benzeri bir arayuzu eszamansiz "
    "destekle sunar; aiohttp ise savasta sinanmis, eszamansiz dogmus istemci/sunucudur."
),
"async_concurrency.topic1.tip": (
    "Cok sayida istek icin TEK bir AsyncClient'i yeniden kullanin — baglanti havuzu tutar. Her "
    "istek icin yeni istemci olusturmak bu kazanci bosa harcar."
),

"async_concurrency.topic2.title": "Celery — Arka Plan Gorev Kuyrugu",
"async_concurrency.topic2.body": (
    "Bir web istegi yavas bir isi tetikledigende (e-posta gonderme, video isleme) kullaniciyi "
    "bekletmezsiniz. Celery o isi bir kuyruga koyar; isci surecler arka planda alir. Mesajlari bir "
    "araci (Redis/RabbitMQ) tasir."
),
"async_concurrency.topic2.tip": (
    "Once araciyi baslatin (en kolayi Redis). Kuyruga koymak icin `.delay(args)` kullanin; sonuc "
    "gerekiyorsa donen AsyncResult ile denetleyin."
),

# ══════════════════════════════════════════════════════════════════════════
# web_scraping
# ══════════════════════════════════════════════════════════════════════════
"web_scraping.title": "Web Kaziyma",
"web_scraping.desc": "HTML cozumleme, olcekli tarama ve JavaScript agirlikli sayfalar",

"web_scraping.topic0.title": "BeautifulSoup — HTML Cozumleme",
"web_scraping.topic0.body": (
    "BeautifulSoup daginik HTML'i gezilebilir bir agaca cevirir. Sayfayi requests ile getirin, sonra "
    "ogeleri etikete, sinifa ya da CSS seciciye gore bulun. Tek seferlik kazimalar ve kucuk betikler "
    "icin mukemmeldir."
),
"web_scraping.topic0.tip": (
    "CSS secicileri icin `select()` kullanin (tarayicidaki gibi). Olcekli kazima yapmadan once her "
    "zaman sitenin robots.txt dosyasini ve kullanim kosullarini denetleyin."
),

"web_scraping.topic1.title": "Scrapy — Uretim Duzeyinde Tarama",
"web_scraping.topic1.body": (
    "Scrapy buyuk taramalar icin eksiksiz bir cercevedir: eszamanlilik, yeniden deneme, hiz kisma, "
    "isleme hatlari ve disa aktarim — requests ile elle yapmaniz gereken her seyi ustlenir. Oge "
    "ureten ve baglantilari izleyen bir Spider yazarsiniz."
),
"web_scraping.topic1.tip": (
    "DOWNLOAD_DELAY ayarlayin ve robots.txt dosyasina uyun. Scrapy'nin AutoThrottle ozelligi sunucuya "
    "uyum saglar, boylece engellenmezsiniz."
),

"web_scraping.topic2.title": "Playwright — JavaScript Agirlikli Sayfalar",
"web_scraping.topic2.body": (
    "Bircok site icerigi JavaScript ile olusturur, bu yuzden requests bos bir kabuk gorur. "
    "Playwright gercek bir tarayici (Chromium/Firefox/WebKit) surer, sayfanin olusmasini bekler ve "
    "son DOM uzerinde tiklamaniza, yazmaniza ve kazimaniza izin verir."
),
"web_scraping.topic2.tip": (
    "Tarayicilari indirmek icin bir kez `playwright install` calistirin. Hata ayiklarken calismasini "
    "izlemek icin headless=False kullanin."
),

# ══════════════════════════════════════════════════════════════════════════
# data_engineering
# ══════════════════════════════════════════════════════════════════════════
"data_engineering.title": "Veri Muhendisligi",
"data_engineering.desc": "Hizli DataFrame'ler, surec ici SQL, sutunlu depolama ve hatlar",

"data_engineering.topic0.title": "Polars — Hizli DataFrame",
"data_engineering.topic0.body": (
    "Polars, Rust ile yazilmis bir DataFrame kutuphanesidir — cogu zaman pandas'tan 5-30 kat hizlidir "
    "ve tembel degerlendirme sayesinde bellekten buyuk veri kumeleriyle basa cikabilir. Arayuz ifade "
    "tabanlidir; hem temiz okunur hem de kendiliginden paralellesir."
),
"data_engineering.topic0.tip": (
    "Tembel calistirma icin scan_csv/scan_parquet + .collect() kullanin — Polars tum sorguyu eniyiler "
    "ve bellege sigmayan veriyi akitarak isler."
),

"data_engineering.topic1.title": "DuckDB — Verinizin Uzerinde SQL",
"data_engineering.topic1.body": (
    "DuckDB surec ici bir cozumleme veritabanidir — 'cozumleme icin SQLite' diye dusunun. CSV, "
    "Parquet ya da pandas/Polars DataFrame'lerini dogrudan SQL ile sorgulayin, kurulacak sunucu yok. "
    "Milyonlarca satir uzerinde toplulastirmada cok hizlidir."
),
"data_engineering.topic1.tip": (
    "DuckDB, Parquet'i tembel ve paralel okur — bellekten buyuk dosyalari sorgulayabilirsiniz. Ayrica "
    "pandas/Polars DataFrame'lerine dogrudan adlariyla erisir."
),

"data_engineering.topic2.title": "Parquet ve PyArrow — Sutunlu Depolama",
"data_engineering.topic2.body": (
    "CSV yavas ve kocamandir; Parquet ise sikistirilmis, sutunlu bir bicimdir — belirli sutunlari "
    "hizla okur ve turleri korur. Arkasindaki motor PyArrow'dur ve pandas, Polars ile DuckDB bunu "
    "ortak kullanir."
),
"data_engineering.topic2.tip": (
    "Sik sik yeniden yukledigeniz her veri kumesi icin CSV yerine Parquet tercih edin: daha kucuk "
    "dosyalar, turlu sutunlar ve sutun budama onu cok daha hizli kilar."
),

"data_engineering.topic3.title": "Prefect — Is Akisi Duzenlemesi",
"data_engineering.topic3.body": (
    "Veri hatlarinin cok adimi oldugunda (cikar -> temizle -> yukle -> raporla), Prefect sade Python "
    "fonksiyonlarini yeniden deneme, zamanlama, onbellekleme ve gosterge panosu olan izlenen bir is "
    "akisina cevirir — eski araclarin agir kurulumu olmadan."
),
"data_engineering.topic3.tip": (
    "Adimlari dayanikli kilmak ve tekrar eden isi atlamak icin @task(retries=3, cache_key_fn=...) "
    "ekleyin. `prefect server start` yerel bir gosterge panosu verir."
),

# ══════════════════════════════════════════════════════════════════════════
# data_ml_apps
# ══════════════════════════════════════════════════════════════════════════
"data_ml_apps.title": "Veri ve Makine Ogrenmesi Uygulamalari",
"data_ml_apps.desc": "JupyterLab, Spyder, Streamlit, Gradio, MLflow, TensorBoard ve dahasi",

"data_ml_apps.topic0.title": "JupyterLab — Nasil Kullanilir",
"data_ml_apps.topic0.body": (
    "JupyterLab, not defterleri icin tarayici tabanli bir IDE'dir. `jupyter lab` ile baslatin, "
    "http://localhost:8888 adresinde acilir. Arayuzde solda dosya gezgini, ortada ana calisma alani, "
    "sagda baglam paneli bulunur. Not defterlerini, terminalleri ve CSV goruntuleyicileri yan yana "
    "dizmek icin sekmeleri surukleyin."
),
"data_ml_apps.topic0.tip": (
    "Temel kisayollar (komut kipine gecmek icin Esc):\n"
    "  Shift+Enter   Hucreyi calistir ve ilerle\n"
    "  B             Alta hucre ekle\n"
    "  D D           Hucreyi sil\n"
    "  M / Y         Markdown / Kod'a gec\n"
    "  Ctrl+Shift+C  Komut paleti"
),

"data_ml_apps.topic1.title": "Spyder IDE — Nasil Kullanilir",
"data_ml_apps.topic1.body": (
    "Spyder, MATLAB hissi vermek uzere tasarlanmis bilimsel bir Python IDE'sidir. Degisken Gezgini "
    "tum canli degiskenleri tablo olarak gosterir. Betikleri `# %%` ile hucrelere ayirin ve "
    "Ctrl+Enter ile bagimsiz calistirin. Herhangi bir kodu secip F9'a basarak yalnizca o secimi "
    "calistirin."
),
"data_ml_apps.topic1.tip": (
    "Kisayollar:\n"
    "  Ctrl+Enter   Gecerli # %% hucresini calistir\n"
    "  F5           Tum dosyayi calistir\n"
    "  F9           Secili kodu calistir\n"
    "  Ctrl+I       Secili fonksiyon icin yardim goster\n"
    "  Ctrl+1       Yorum satirina al / cikar"
),

"data_ml_apps.topic2.title": "Streamlit — Nasil Kullanilir",
"data_ml_apps.topic2.body": (
    "Streamlit, sade bir Python betigini HTML yazmadan web uygulamasina cevirir. Betiginize "
    "`st.slider()`, `st.selectbox()`, `st.line_chart()` ekleyin. `streamlit run app.py` calistirin. "
    "Her bilesen etkilesimi betigi bastan sona kendiliginden yeniden calistirir."
),
"data_ml_apps.topic2.tip": (
    "Streamlit ipuclari:\n"
    "  @st.cache_data          yavas fonksiyonlari onbellekle\n"
    "  st.sidebar.slider()     yan panele ekle\n"
    "  st.columns(3)           yan yana yerlesim\n"
    "  st.session_state        yeniden calistirmalar arasi veri sakla\n"
    "  Community Cloud = share.streamlit.io'da ucretsiz barindirma"
),

"data_ml_apps.topic3.title": "Gradio — Nasil Kullanilir",
"data_ml_apps.topic3.body": (
    "Gradio, herhangi bir Python fonksiyonu icin dakikalar icinde bir web arayuzu olusturur. "
    "Girdileri (goruntu, metin, kaydirac) ve ciktilari (etiket, grafik, ses) tanimlayin — Gradio "
    "arayuzu kendiliginden kurar. Tanitiminizi Hugging Face Spaces uzerinden ucretsiz ve kalici "
    "olarak paylasin."
),
"data_ml_apps.topic3.tip": (
    "Gradio ipuclari:\n"
    "  demo.launch(share=True)   acik URL uret\n"
    "  demo.queue()              cok sayida kullaniciyi karsila\n"
    "  gr.Examples([...])        ornek girdiler ekle\n"
    "  Hugging Face Spaces = ucretsiz kalici barindirma"
),

"data_ml_apps.topic4.title": "MLflow — Nasil Kullanilir",
"data_ml_apps.topic4.body": (
    "MLflow her egitim kosusunu izler: parametreler, olcutler, eserler ve modeller. Kosulari tabloda "
    "ya da grafikte karsilastirmak icin `mlflow ui` ile arayuzu acin. Artik hicbir sonucu "
    "kaybetmezsiniz. MLflow ayrica model surumlemeyi ve REST API olarak yayina almayi da ustlenir."
),
"data_ml_apps.topic4.tip": (
    "MLflow ipuclari:\n"
    "  mlflow ui                   izleme arayuzunu ac\n"
    "  mlflow.autolog()            sklearn/keras/xgboost'u kendiliginden gunlukle\n"
    "  mlflow.set_experiment(ad)   projeye gore duzenle\n"
    "  mlflow models serve -m ...  REST API olarak yayina al"
),

"data_ml_apps.topic5.title": "TensorBoard — Nasil Kullanilir",
"data_ml_apps.topic5.body": (
    "TensorBoard, egitim sirasinda olup biteni gorsellestirir. Kodunuz bir klasore gunluk yazar; "
    "TensorBoard bunlari okur ve canli gosterir. Scalars sekmesi yitim ve dogruluk egrilerini, "
    "Histograms agirlik dagilimlarini devir devir, Graphs ise tum model mimarisini gosterir."
),
"data_ml_apps.topic5.tip": (
    "TensorBoard ipuclari:\n"
    "  add_scalar(etiket, deger, adim)   bir olcut gunlukle\n"
    "  add_image(etiket, tensor, adim)   bir goruntu gunlukle\n"
    "  add_histogram(etiket, agirliklar) agirlik dagilimi\n"
    "  add_graph(model, girdi)           model mimarisi\n\n"
    "PyTorch (torch.utils.tensorboard) ve TensorFlow ile calisir."
),

"data_ml_apps.topic6.title": "Marimo — Nasil Kullanilir",
"data_ml_apps.topic6.body": (
    "Marimo tepkisel bir not defteridir: bir hucrede degiskeni degistirin, ona bagli tum hucreler "
    "kendiliginden guncellenir. Jupyter'in aksine gizli durum yoktur. Bir Marimo not defteri sade "
    "bir .py dosyasidir — betik olarak calistirin ya da web uygulamasi olarak yayina alin. "
    "Duzenleyici icin `marimo edit app.py`, temiz uygulama icin `marimo run app.py`."
),
"data_ml_apps.topic6.tip": (
    "Marimo ipuclari:\n"
    "  mo.ui.slider(1, 100)   tepkisel kaydirac bileseni\n"
    "  mo.ui.dropdown([])     tepkisel acilir liste\n"
    "  mo.md(f'...')          degerlerle canli Markdown\n"
    "  mo.pyplot(fig)         matplotlib sekli goster\n"
    "  marimo run app.py      temiz uygulama, kod gorunmez"
),

"data_ml_apps.topic7.title": "Datasette — Nasil Kullanilir",
"data_ml_apps.topic7.body": (
    "Datasette, herhangi bir SQLite veritabanini aninda bir web uygulamasina cevirir. "
    "`datasette mydata.db` calistirin; gezilebilir bir tablo arayuzu, SQL sorgu duzenleyicisi ve "
    "kendiliginden JSON/CSV uc noktalari elde edin. Arka uc kodu gerekmez. Veriyi teknik olmayan "
    "meslektaslarla paylasmak icin mukemmeldir."
),
"data_ml_apps.topic7.tip": (
    "Datasette ipuclari:\n"
    "  datasette serve data.db --open   baslat + tarayiciyi ac\n"
    "  datasette publish cloudrun data.db  buluta yayinla\n"
    "  datasette install datasette-vega  grafik eklentisi ekle\n"
    "  datasette install datasette-maps  harita eklentisi ekle"
),

"data_ml_apps.topic8.title": "Ollama — Nasil Kullanilir",
"data_ml_apps.topic8.body": (
    "Ollama, buyuk dil modellerini kendi bilgisayarinizda API anahtari ya da bulut gerektirmeden "
    "calistirir. Ollama'yi kurun, bir model cekin ve terminalde ya da REST API uzerinden sohbete "
    "baslayin. ChatGPT ile ayni tarayici arayuzunu tamamen ozel ve cevrimdisi elde etmek icin Open "
    "WebUI kurun."
),
"data_ml_apps.topic8.tip": (
    "Ollama komutlari:\n"
    "  ollama pull llama3.2   bir model indir\n"
    "  ollama run  llama3.2   terminalde sohbet et\n"
    "  ollama list            kurulu modelleri goster\n"
    "  ollama rm   llama3.2   bir modeli kaldir\n"
    "  ollama serve           API sunucusunu baslat"
),

"data_ml_apps.topic9.title": "Quarto — Nasil Kullanilir",
"data_ml_apps.topic9.body": (
    "Quarto, .qmd dosyalarini (Python kodu + Markdown) HTML raporlara, PDF'lere, Word belgelerine ya "
    "da sunumlara cevirir. Cozumlemenizi bir kez yazin, istediginiz bicimde yayinlayin. Duzenlerken "
    "tarayicida canli yenileme icin `quarto preview` calistirin. GitHub Pages'te ucretsiz barindirmak "
    "icin `quarto publish gh-pages` kullanin."
),
"data_ml_apps.topic9.tip": (
    "Quarto ipuclari:\n"
    "  quarto preview report.qmd    canli tarayici onizlemesi\n"
    "  echo: false                  kodu gizle, ciktiyi goster\n"
    "  execute: cache: true         yavas hucreleri onbellekle\n"
    "  quarto create project website  tam bir site olustur"
),

"data_ml_apps.topic10.title": "Orange Data Mining — Nasil Kullanilir",
"data_ml_apps.topic10.body": (
    "**Orange**, veri bilimi icin gorsel programlamadir: bilesenleri bir tuvale surukleyerek makine "
    "ogrenmesi hatlari kurun — kod gerekmez. Ogretim, hizli kesifsel cozumleme ve modelleri duzgun "
    "yazmadan once prototiplemek icin cok iyidir."
),
"data_ml_apps.topic10.tip": (
    "Agir bir Qt uygulamasi — ona kendi ortamini verin. VenvStudio baslatici karti kurulum ile "
    "calistirmayi tek tikta halleder."
),

"data_ml_apps.topic11.title": "IPython — Nasil Kullanilir",
"data_ml_apps.topic11.body": (
    "**IPython**, Python'un guclendirilmis kabugudur: sekme tamamlama, soz dizimi renklendirme, "
    "aninda yardim icin `?`, `%timeit` ile olcum ve sihirli komutlar. Ayrica Jupyter'i calistiran "
    "cekirdektir."
),
"data_ml_apps.topic11.tip": (
    "Ezberlenecek sihirler: %timeit, %run script.py, %debug (olum sonrasi inceleme), %history."
),

"data_ml_apps.topic12.title": "Dash — Nasil Kullanilir",
"data_ml_apps.topic12.body": (
    "**Dash** (Plotly tarafindan), saf Python'da etkilesimli cozumleme uygulamalari kurar. Bilesenler "
    "bildirimseldir; geri cagrilar girdileri ciktilara baglar. Ince ayarli denetim isteyen uretim "
    "gosterge panolari icin ilk secimdir."
),
"data_ml_apps.topic12.tip": (
    "Dash ile Streamlit: Streamlit'i yazmak daha hizlidir, Dash karmasik uygulamalarda daha fazla "
    "yerlesim/geri cagri denetimi verir."
),

"data_ml_apps.topic13.title": "Panel — Nasil Kullanilir",
"data_ml_apps.topic13.body": (
    "**Panel** (HoloViz), not defterlerini, grafikleri ve bilesenleri gosterge panolarina cevirir — "
    "neredeyse her grafik kutuphanesiyle calisir (Matplotlib, Bokeh, Plotly, hvPlot). Bilimsel Python "
    "dunyasinda gucludur."
),
"data_ml_apps.topic13.tip": (
    "Oldurucu ozellik: `panel serve notebook.ipynb` bir not defterini dogrudan uygulama olarak sunar."
),

"data_ml_apps.topic14.title": "Voilà — Nasil Kullanilir",
"data_ml_apps.topic14.body": (
    "**Voilà**, bir Jupyter not defterini bagimsiz bir web uygulamasina cevirir: kod hucreleri "
    "gizlenir, bilesenler etkilesimli kalir. Hicbir sey yeniden yazilmaz — not defteriniz "
    "uygulamanin ta kendisidir."
),
"data_ml_apps.topic14.tip": (
    "Cozumlemeyi programci olmayanlarla paylasmak icin mukemmel: onlar bilesenleri ve sonuclari "
    "gorur, kodu asla."
),

"data_ml_apps.topic15.title": "R Konsolu ve RStudio — Nasil Kullanilir",
"data_ml_apps.topic15.body": (
    "**R** istatistik oncelikli bir dildir; **RStudio** ise standart IDE'sidir. Sisteminizde "
    "kuruluysa VenvStudio ikisini de baslatabilir. Python↔R koprulari: `rpy2` (Python'dan R cagirir) "
    "ve reticulate (R'den Python cagirir)."
),
"data_ml_apps.topic15.tip": (
    "Istatistik/biyoenformatik paketleri cogu zaman once R'de cikar (CRAN/Bioconductor). Asagidaki "
    "jamovi/JASP, R gucunu bir arayuzle verir."
),

"data_ml_apps.topic16.title": "DBeaver — Nasil Kullanilir",
"data_ml_apps.topic16.body": (
    "**DBeaver** evrensel veritabani arayuzudur: PostgreSQL, MySQL, SQLite, DuckDB ve onlarca "
    "digeri. Semalari gezin, otomatik tamamlamali SQL yazin, sonuclari disa aktarin — veritabanlarini "
    "kurcalamanin standart araci."
),
"data_ml_apps.topic16.tip": (
    "Datasette ile iyi gider: duzenlemek/sorgulamak icin DBeaver, salt okunur yayinlamak ve kesfetmek "
    "icin Datasette."
),

"data_ml_apps.topic17.title": "jamovi ve JASP — Kodsuz Istatistik",
"data_ml_apps.topic17.body": (
    "**jamovi** ve **JASP**, R uzerine kurulu ucretsiz ve acik kaynak istatistik arayuzleridir — "
    "'acik SPSS' diye dusunun. Tikla ve sec seklinde t testi, ANOVA, regresyon, faktor cozumlemesi; "
    "JASP ustune her seyin birinci sinif **Bayesci** surumunu ekler. Ogretim ve makaleler icin "
    "idealdir."
),
"data_ml_apps.topic17.tip": (
    "Hakem Bayes faktoru mu istedi? JASP. Arayuzun yaninda R soz dizimi de gormek mi istiyorsunuz? "
    "jamovi her cozumleme icin esdeger R kodunu gosterir."
),

"data_ml_apps.topic18.title": "Shiny — Nasil Kullanilir",
"data_ml_apps.topic18.body": (
    "Python icin Shiny (Posit tarafindan), saf Python'da tepkisel web uygulamalari kurar. Bir arayuz "
    "yerlesimi ve bir sunucu fonksiyonu tanimlarsiniz; bir girdi degistiginde yalnizca ona bagli "
    "ciktilar yeniden hesaplanir. Elle baglanacak geri cagri yoktur — bagimliliklari Shiny izler."
),
"data_ml_apps.topic18.tip": (
    "Shiny ipuclari:\n"
    "  @reactive.calc     turetilmis bir degeri onbellekle\n"
    "  @render.table      bir DataFrame dondur\n"
    "  ui.sidebar(...)    katlanabilir yan panel\n"
    "  shiny create       baslangic uygulamasi iskeleti\n"
    "  shinyapps.io ya da Posit Connect uzerinde ucretsiz yayina alin"
),

"data_ml_apps.topic19.title": "NiceGUI — Nasil Kullanilir",
"data_ml_apps.topic19.body": (
    "NiceGUI, dost canlisi bir Python arayuzuyle web arayuzleri kurar — dugmeler, girdiler, "
    "grafikler, tablolar, hatta 3B sahneler — altta FastAPI calisir. Gosterge panolari, denetim "
    "panelleri ve donanim/IoT on yuzleri icin cok iyidir. Ayni kod hem tarayicida calisir hem de "
    "masaustu uygulamasi olarak paketlenebilir."
),
"data_ml_apps.topic19.tip": (
    "NiceGUI ipuclari:\n"
    "  ui.run(native=True)   masaustu penceresi olarak calistir\n"
    "  @ui.refreshable       sayfanin bir bolumunu yeniden ciz\n"
    "  ui.timer(1.0, fn)     duzenli guncellemeler\n"
    "  dosyalar icin ui.upload / ui.download\n"
    "  Python degiskenlerine dogrudan baglanir"
),

"data_ml_apps.topic20.title": "Dash — Nasil Kullanilir",
"data_ml_apps.topic20.body": (
    "Dash, Plotly sekillerini bir web uygulamasina cevirir. Sayfayi app.layout icinde bir bilesen "
    "agaci olarak tanimlarsiniz, sonra hangi girdilerin hangi ciktilari besledigini soyleyen geri "
    "cagrilar yazarsiniz — tarayici tarafini Dash sizin icin baglar. Kesin yerlesim denetimi ve "
    "birbiriyle etkilesen birkac bilesen gereken gosterge panolari icin uygundur; Streamlit'in her "
    "seyi yeniden calistiran modeli orada sizi zorlamaya baslar."
),
"data_ml_apps.topic20.tip": (
    "Dash ipuclari:\n"
    "  dcc.Graph            herhangi bir Plotly sekli\n"
    "  Input / Output / State  geri cagri baglantisi\n"
    "  prevent_initial_call=True  ilk tetiklemeyi atla\n"
    "  dcc.Store            kuresel degisken olmadan durum\n"
    "  dash-bootstrap-components  hazir yerlesimler\n"
    "  Yalnizca geri cagri yeniden calisir — tum betik degil"
),

"data_ml_apps.topic21.title": "Panel — Nasil Kullanilir",
"data_ml_apps.topic21.body": (
    "Panel, elinizde zaten olan nesnelerden gosterge panolari kurar — bir Matplotlib sekli, bir Bokeh "
    "grafigi, bir DataFrame — sizi tek bir grafik kutuphanesine baglamadan. Bir fonksiyonu "
    "@pn.depends ile isaretleyin, bilesenleri canli denetimlere donussun. Ayni kod hem Jupyter not "
    "defterinde satir ici hem de bagimsiz sunucu olarak calisir; kesif calismasini paylasilabilir bir "
    "seye cevirmek icin bu yuzden uygundur."
),
"data_ml_apps.topic21.tip": (
    "Panel ipuclari:\n"
    "  .servable()          sunucunun neyi gosterecegini isaretler\n"
    "  pn.Row / pn.Column   yerlesim\n"
    "  pn.bind(fn, widget)  @pn.depends'ten daha yeni\n"
    "  pn.template.*        gosterisli sayfa sablonlari\n"
    "  Bokeh uzerine kurulu — Bokeh modelleri dogrudan calisir"
),

"data_ml_apps.topic22.title": "Voilà — Nasil Kullanilir",
"data_ml_apps.topic22.body": (
    "Voilà, var olan bir not defterini kodu gizleyerek web sayfasi olarak sunar — okuyucular "
    "bilesenleri ve ciktiyi gorur, hucreleri degil. Hicbir sey yeniden yazilmaz: not defteri zaten "
    "ipywidgets kullaniyorsa Voilà onu calistirir ve sonucu gosterir. Bitmis bir cozumlemeden bir "
    "meslektasinizin tarayicida acabilecegi bir seye giden en kisa yoldur."
),
"data_ml_apps.topic22.tip": (
    "Voilà ipuclari:\n"
    "  --template=lab       JupyterLab gorunumu\n"
    "  --strip_sources=False  kodu yine de goster\n"
    "  Ziyaretci basina bir cekirdek — bellege dikkat\n"
    "  Etkilesimli kalmak icin bilesenler ipywidgets olmali\n"
    "  Birkac not defterini listelemek icin bir dizin sunun"
),

"data_ml_apps.topic23.title": "Bokeh — Nasil Kullanilir",
"data_ml_apps.topic23.body": (
    "Bokeh, tarayicida goruntulenen etkilesimli grafikler olusturur — kaydirma, yakinlastirma, imlec "
    "balonlari, bagli secimler — hic JavaScript yazmadan. Bagimsiz HTML grafikleri icin kullanin ya "
    "da grafikleri Python geri cagrilarindan ve akan veriden guncellenen canli bir uygulama icin "
    "`bokeh serve` calistirin."
),
"data_ml_apps.topic23.tip": (
    "Bokeh ipuclari:\n"
    "  ColumnDataSource     ortak veri -> bagli grafikler\n"
    "  HoverTool(tooltips)  zengin imlec bilgisi\n"
    "  gridplot([[p1, p2]]) gosterge panolari\n"
    "  figure(x_axis_type='datetime') zaman serisi\n"
    "  Altta Panel ve HoloViews'i calistirir"
),

"data_ml_apps.topic24.title": "Chainlit — Nasil Kullanilir",
"data_ml_apps.topic24.body": (
    "Chainlit, LLM uygulamalari icin dakikalar icinde sohbet arayuzleri kurar. Bir fonksiyonu "
    "@cl.on_message ile isaretleyin; Chainlit size akan yanitlar, mesaj gecmisi ve zengin ogeler "
    "(goruntu, dosya, dugme) iceren eksiksiz bir sohbet arayuzu versin. LangChain, LlamaIndex ya da "
    "dogrudan bir OpenAI/Anthropic cagrisiyla calisir."
),
"data_ml_apps.topic24.tip": (
    "Chainlit ipuclari:\n"
    "  chainlit run app.py -w   kaydedince kendiliginden yenile\n"
    "  cl.Message(elements=[...]) goruntu/dosya ekle\n"
    "  @cl.on_chat_start        karsila / oturumu hazirla\n"
    "  cl.user_session          kullanici basina durum\n"
    "  Yerlesik kimlik dogrulama ve veri saklama kancalari"
),

# ── v1.6.122'de eklenen konular ───────────────────────────────────────────
"ai_concepts.topic6.title": "Asiri Uyum — Model Ezberlediginde",
"ai_concepts.topic6.body": (
    "Egitim verisinde %99, yeni veride %70 alan bir model oruntuyu ogrenmemistir — "
    "**ornekleri ezberlemistir**. Bu fark asiri uyumdur ve umut vaat eden bir modelin "
    "degersiz cikmasinin en yaygin yoludur.\n\n"
    "Uc care, denenmeye deger sirayla:\n"
    "1. **Daha fazla veri** — neredeyse her zaman en gucluu ve neredeyse her zaman en zoru\n"
    "2. **Daha basit model** — az parametrenin ezberlemeye yeri azdir\n"
    "3. **Duzenlilestirme** — karmasikligi cezalandirin (L1/L2), birimleri dusurun (dropout) "
    "ya da erken durun"
),
"ai_concepts.topic6.tip": (
    "Son sayiya degil, iki egriye bakin. Egitim yitimi duserken dogrulama yitiminin yukselmesi, "
    "gozunuzun onunde gerceklesen asiri uyumdur — erken durma tam o kesisme noktasina aittir."
),

"ai_concepts.topic7.title": "Olcutler — Dogruluk Neden Yaniltir",
"ai_concepts.topic7.body": (
    "Islemlerin %1'inin dolandiricilik oldugu bir veri kumesi dusunun. Her seferinde "
    "\"dolandiricilik degil\" diyen bir model **%99 dogruluk** alir ve hicbirini yakalamaz. "
    "Siniflar dengesizken — ki ilginc olanlarin cogu oyledir — dogruluk yanlis sorudur.\n\n"
    "• **Kesinlik** — isaretlediklerimin ne kadari dogruydu? (yanlis alarmin bedeli)\n"
    "• **Duyarlilik** — var olanlarin ne kadarini buldum? (kacirmanin bedeli)\n"
    "• **F1** — ikisi de onemliyse, harmonik ortalamalari\n"
    "• **ROC-AUC** — her esik degerinde siralama kalitesi"
),
"ai_concepts.topic7.tip": (
    "Olcutu secmeden ONCE hangi hatanin daha kotu oldugune karar verin. Bir tumoru kacirmak ile "
    "saglikli bir hastayi isaretlemek ayni hata degildir ve tek bir sayi bunu bilmez."
),

"ai_concepts.topic8.title": "Gomuler — Koordinat Olarak Anlam",
"ai_concepts.topic8.body": (
    "**Gomu** (embedding), bir metni, goruntuyu ya da kullaniciyi temsil eden bir sayi "
    "listesidir. Ise yarayan ozelligi sudur: *o uzayda yakinlik, anlamda yakinliktir* — "
    "\"kopek\" ile \"yavru kopek\" birbirine yakin duser, \"kopek\" ile \"vergi beyannamesi\" "
    "dusmez.\n\n"
    "Ustune kurulan her sey bu tek ozellikten dogar: anlamsal arama, oneri sistemleri, "
    "kumeleme, yineleme temizligi ve RAG'in getirme yarisi."
),
"ai_concepts.topic8.tip": (
    "Oklid uzakligiyla degil **kosinus benzerligiyle** karsilastirin. Gomu modelleri yonle "
    "ilgilenir ve iki vektor cok farkli uzunluklarda ayni yone bakabilir."
),

"ai_concepts.topic9.title": "Istemleme, RAG ya da Ince Ayar — Hangisi",
"ai_concepts.topic9.body": (
    "Genel bir modele isinizi yaptirmanin uc yolu ve genelde yanlis sirayla denenirler. "
    "Bastan baslayin ve ise yarayinca durun:\n\n"
    "1. **Istemleme** — dakikalar, bedava, altyapi yok. Cogu zaman yeter.\n"
    "2. **RAG** — model belgelerinizi bilemez, o halde soru aninda ona verin. *Eksik bilgiyi* "
    "duzeltir.\n"
    "3. **Ince ayar** — agirliklari degistirir. *Bicimi, tonu ve davranisi* duzeltir; bir veri "
    "kumesine, bir GPU'ya ve veri her degistiginde yeni bir egitime mal olur."
),
"ai_concepts.topic9.tip": (
    "Yaygin hata, bilgi ogretmek icin ince ayar yapmaktir. Bilgiler degisir, agirliklar degismez. "
    "Nasil yanitlanacagi icin ince ayar yapin, neyle yanitlanacagi icin getirin."
),

"ai_concepts.topic10.title": "Difuzyon Modelleri — Goruntu Uretimi Nasil Calisir",
"ai_concepts.topic10.body": (
    "Bir difuzyon modeli tek bir kucuk isi iyi yapmak uzere egitilir: **biraz gurultulu bir "
    "goruntuyu alip biraz daha az gurultulu yapmak**. Egitim, gercek goruntulere adim adim "
    "gurultu ekler ve aga bir adimi geri almayi ogretir.\n\n"
    "Uretim ise saf gurultuden baslar ve ayni adimi yirmi ila elli kez calistirir. Icinde hicbir "
    "yerde \"bir kedi ciz\" islemi yoktur — metin istemi yalnizca her gurultu giderme adiminin "
    "hangi yone gidecegini yonlendirir. Stable Diffusion, Midjourney ve DALL-E hep bu fikirdir."
),
"ai_concepts.topic10.tip": (
    "Az adim daha hizli ve daha bulaniktir; cogu ornekleyicide 30-50 civarinda getiri azalmaya "
    "baslar. Tohum (seed) baslangic gurultusunu sabitler; ayni tohum ve ayni istemin ayni resmi "
    "uretmesinin sebebi budur."
),

"ai_concepts.topic11.title": "Pekistirmeli Ogrenme ve RLHF",
"ai_concepts.topic11.body": (
    "Pekistirmeli ogrenmede etiketli yanitlar yoktur. Bir **etmen** bir **ortamda** eylemde "
    "bulunur, bir **odul** alir ve ileride daha cok odul kazanacak sekilde kendini ayarlar. Oyun "
    "motorlari, robot denetleyiciler ve alim satim etmenleri boyle egitilir.\n\n"
    "**RLHF**, kullandiginiz asistanlari bicimlendiren surumdur. Insanlar model yanitlarini "
    "siralar, bir odul modeli bu siralamalari tahmin etmeyi ogrenir ve dil modeli sonra ona gore "
    "iyi puan alacak bicimde ayarlanir — \"yardimsever\"in bir makinenin eniyileyebilecegi bir "
    "sayiya donusmesi boyle olur."
),
"ai_concepts.topic11.tip": (
    "Odul, sartnamenin kendisidir. Bir etmen iyi puan alan en ucuz seyi bulur ve bu nadiren "
    "kastettiginiz seydir — bir temizlik robotunu topladigi kir icin odullendirin, kovayi "
    "devirip yeniden supursun."
),

"async_concurrency.topic3.title": "Yordamlari Birlikte Calistirma — gather ve TaskGroup",
"async_concurrency.topic3.body": (
    "Ust uste uc kez `await` yazmak uc isi **sirayla** calistirir. Bu en yaygin async hatasidir: "
    "tum duzenek yerindedir ve hicbir faydasi yoktur, cunku hicbir sey ortusmez.\n\n"
    "`asyncio.gather()` hepsini baslatir ve tumunu bekler. `asyncio.TaskGroup` (3.11+) ayni isi "
    "onemli bir farkla yapar: biri hata firlatirsa digerleri iptal edilir ve hata size ulasir; "
    "kardesleri devam ederken yutulmaz."
),
"async_concurrency.topic3.tip": (
    "3.11 ve sonrasinda TaskGroup tercih edin. gather(..., return_exceptions=True) hatalari SONUC "
    "olarak verir; bu tam olarak bir kez ise yarar, diger her seferde sessiz bir hatadir."
),

"async_concurrency.topic4.title": "Is Parcaciklari, Surecler ya da Async — Secim",
"async_concurrency.topic4.body": (
    "Uc arac, tek soru: **program neyi bekliyor?**\n\n"
    "• **Ag ya da disk bekleniyorsa** → async. Binlerce bekleme, tek is parcacigi, kilit yok.\n"
    "• **Islemci bekleniyorsa** → surecler. GIL ayni anda yalnizca bir is parcaciginin Python "
    "bayt kodu calistirmasina izin verir, bu yuzden is parcaciklari burada bir sey kazandirmaz.\n"
    "• **Eszamansiz surumu olmayan engelleyici bir kutuphane varsa** → is parcaciklari. Bir is "
    "parcacigi, olay dongusunu donduracak bir C cagrisinin icinde oturabilir."
),
"async_concurrency.topic4.tip": (
    "Secmeden once olcun. Profil sureyi `recv` icinde gosteriyorsa async istiyorsunuz; kendi "
    "dongulerinizde gosteriyorsa multiprocessing istiyorsunuz ve hicbir async yardim etmez."
),

"async_concurrency.topic5.title": "Engelleyici Cagrilar — asyncio.to_thread",
"async_concurrency.topic5.body": (
    "Bir yordamin icindeki tek bir `time.sleep(5)` ya da `requests.get()`, suresi boyunca **tum "
    "olay dongusunu** durdurur. Yalnizca bir sokete bakan gorevler dahil her sey donar. "
    "Insanlarin async'in \"calismadigi\" sonucuna varmasina yol acan hata budur.\n\n"
    "`asyncio.to_thread()` engelleyici cagriyi bir isci is parcacigina devreder ve onu bekler; "
    "boylece dongu donmeye devam eder."
),
"async_concurrency.topic5.tip": (
    "Gelistirme sirasinda `PYTHONASYNCIODEBUG=1` ile calistirin: asyncio o zaman donguyu fazla "
    "tutan her geri cagriyi gunluge yazar ve soyledigi satir, varligindan haberdar olmadiginiz "
    "engelleyici cagridir."
),

"async_concurrency.topic6.title": "Zaman Asimi ve Iptal",
"async_concurrency.topic6.body": (
    "Zaman asimi olmayan bir ag cagrisi, olmayi bekleyen bir kilitlenmedir — cogu istemcide "
    "varsayilan sonsuza kadar beklemektir. `asyncio.timeout()` (3.11+) herhangi bir blogu sarar "
    "ve sure dolunca icindekini iptal eder.\n\n"
    "asyncio'da iptal bir oldurme degil **bir hatadir**: gorev bir sonraki await'inde "
    "`CancelledError` alir ve temizlik yapabilir. Bu da demektir ki her seyi yutan bir "
    "`try/except Exception`, iptali de yutar ve olmeyi reddeden bir gorev birakir."
),
"async_concurrency.topic6.tip": (
    "CancelledError'i yok saymak icin asla yakalamayin. Bir dosyayi ya da baglantiyi kapatmak icin "
    "yakalayin, sonra yeniden firlatin — CancelledError 3.8'den beri tam da bu yuzden "
    "BaseException'dan tureyir ki genel bir `except Exception` onu kacirsin."
),

"async_concurrency.topic7.title": "Eszamansiz Baglam Yoneticileri ve Yineleyiciler",
"async_concurrency.topic7.body": (
    "`with` ve `for` icin eszamansiz ikizler vardir ve var olma sebepleri sudur: hazirlik ve "
    "temizlik de bekleyebilir. `async with`, `__aenter__`/`__aexit__` metotlarini yordam olarak "
    "calistirir — bir HTTP istemcisinin baglanti havuzunu engellemeden boyle kapatir. "
    "`async for`, once tum listeyi kurmak yerine ogeleri geldikce ceker; buyuk bir yaniti akitmayi "
    "mumkun kilan sey budur."
),
"async_concurrency.topic7.tip": (
    "Eszamansiz bir uretec, hem `async def` hem `yield` iceren bir fonksiyondan baska bir sey "
    "degildir. Sonuclar damla damla geldiginde buna basvurun — sayfalanmis API'ler, sunucu "
    "gonderimli olaylar, izlenen bir gunluk dosyasi."
),

"async_concurrency.topic8.title": "Yapilandirilmis Eszamanlilik — anyio ve Trio",
"async_concurrency.topic8.body": (
    "Yapilandirilmis eszamanlilik tek bir kuraldir: **bir gorev, onu baslatan bloktan daha uzun "
    "yasayamaz.** Fonksiyon dondukten sonra calisan oksuz gorevler yok, kimsenin beklemedigi bir "
    "gorevin icinde kaybolan hatalar yok.\n\n"
    "Fikri Trio kurdu; asyncio bunu 3.11'de TaskGroup olarak odunc aldi. **anyio** ikisinin de "
    "uzerinde durur, boylece anyio'ya gore yazilmis bir kutuphane her iki arka ucta da calisir — "
    "FastAPI ve HTTPX'in taraf tutmak yerine onu kullanmasinin sebebi budur."
),
"async_concurrency.topic8.tip": (
    "Bir KUTUPHANE yaziyorsaniz anyio'yu hedefleyin: olay dongusunu siz degil kullanicilariniz "
    "secer. Bir uygulama icinse asyncio'nun kendi TaskGroup'u bir bagimlilik eksigi demektir."
),

"web_scraping.topic3.title": "Nazik Kaziyin — robots.txt, Hiz Siniri, Kimlik",
"web_scraping.topic3.body": (
    "Ilk istekten once: `/robots.txt` dosyasini okuyun, kosullari okuyun ve bir API olup "
    "olmadigina bakin. Kazimaya deger sitelerin cogunda vardir; hem daha hizli, hem kararli, hem "
    "de izinlidir.\n\n"
    "Sonra bir konuk gibi davranin. User-Agent icinde kendinizi ve size ulasmanin bir yolunu "
    "belirtin, istekler arasinda bekleyin ve 429 ya da 503 gorunce geri cekilin. Kucuk bir siteyi "
    "dovusturen bir kaziyici, ne amacla yazilmis olursa olsun bir hizmet engellemedir."
),
"web_scraping.topic3.tip": (
    "Gelistirme sirasinda getirdiginiz her seyi onbellekleyin. Secicileri dogru yapana kadar "
    "cozumleyiciyi elli kez calistiracaksiniz ve sitenin ayni sayfayi elli kez sunmasi icin bir "
    "sebep yok."
),

"web_scraping.topic4.title": "Sayfanin Arkasindaki JSON'u Bulun",
"web_scraping.topic4.body": (
    "Tek bir secici yazmadan once tarayicinin Network sekmesini acin ve **Fetch/XHR** olarak "
    "suzun. Modern sayfalar verilerini JSON olarak ceker ve JavaScript ile cizer — ve o JSON uc "
    "noktasi genellikle dogrudan cagrilabilir.\n\n"
    "Cagrilabildiginde sorunun tamami degisir: HTML cozumleme yok, tarayici otomasyonu yok, temiz "
    "turlu alanlar ve birisi bir CSS sinifini yeniden adlandirdiginda bozulmayan bir yanit. Her "
    "zaman once buna bakin."
),
"web_scraping.topic4.tip": (
    "Network sekmesinde istege sag tiklayip Copy as cURL secin, sonra Python'a cevirin. Bu, uc "
    "noktanin gercekten istedigi basliklari ve cerezleri tasir; tahmin etmek yerine."
),

"web_scraping.topic5.title": "selectolax ve lxml — BeautifulSoup Darbogaz Oldugunda",
"web_scraping.topic5.body": (
    "BeautifulSoup en dost canlisi HTML cozumleyicisidir ve en yavasidir. Tek sayfada bunun onemi "
    "yoktur; elli bin sayfada calisma suresinin tamamidir.\n\n"
    "`lxml`, tam XPath destegi olan bir C kutuphanesidir. `selectolax` bir tarayicinin kendi "
    "cozumleyicisini sarar ve duz CSS secimi icin daha da hizlidir. Ikisi de ayni daginik gercek "
    "dunya HTML'ini okur — fark arayuzde, selectolax'ta ise arayuzun daha az olmasinda."
),
"web_scraping.topic5.tip": (
    "Degistirmeden once profilleyin. Sure aga gidiyorsa daha hizli bir cozumleyici hicbir sey "
    "degistirmez ve rahat bir arayuzu sakar bir arayuzle takas etmis olursunuz."
),

"web_scraping.topic6.title": "Oturumlar, Cerezler ve Sayfalama",
"web_scraping.topic6.body": (
    "Her istek icin yeni bir baglanti yavastir ve cogu zaman oturumu kapatilmistir. `Session`, TCP "
    "baglantisini canli tutar ve cerezleri tasir; boylece bir oturum acma bir sonraki cagriya "
    "aktarilir — \"tarayicida calisiyor ama betigimde calismiyor\" cumlesinin cogu zaman anlami "
    "budur.\n\n"
    "Sayfalama uc bicimde gelir: sayfa numarasi, konum (offset) ya da yanittaki bir imlec. Veri "
    "altinizda degisirken yalnizca imlec guvenlidir; digerleri tarama sirasinda bir ekleme "
    "oldugunda satir atlayabilir ya da tekrarlayabilir."
),
"web_scraping.topic6.tip": (
    "Tahmini bir sayfa sayisinda degil, veride durun: sayfa satir dondurmeyene kadar donun. Elle "
    "yazilmis bir `range(1, 50)`, 51. sayfa ciktigi gun bozulur ve sessizce."
),

"web_scraping.topic7.title": "Kazinan Veri Nereye Inmeli",
"web_scraping.topic7.body": (
    "Ilerledikce bir CSV'ye satir eklemek, calisma %90'da olurse her seyi kaybeder ve devam etme "
    "imkani birakmaz. Iki daha iyi aliskanlik:\n\n"
    "• Tarama sirasinda **SQLite** — her satiri geldigi anda, kaynak URL benzersiz anahtar olacak "
    "bicimde yazin. Yeniden calistirma o zaman elinde olani yeniden getirmek yerine atlar.\n"
    "• Bitmis veri kumesi icin **Parquet** — turlu sutunlar, boyutun kucuk bir kesri ve "
    "dakikalarca degil saniyeler icinde yuklenme."
),
"web_scraping.topic7.tip": (
    "Getirilmesi pahali olan her seyin ham HTML'ini saklayin. Seciciler ilk denemede yaklasik "
    "yarim ihtimalle yanlistir ve yerel bir dosyayi yeniden cozumlemek hicbir seye mal olmazken "
    "yeniden taramak bir ogleden sonraya mal olur."
),

"web_scraping.topic8.title": "Engellendiniz — Ne Ise Yarar, Ne Zaman Durmali",
"web_scraping.topic8.body": (
    "Engellerin cogu akilli savunmalar degildir; eksik bir baslik, hicbir insanin ureteemeyecegi "
    "bir istek hizi ya da hicbir cerezi saklamayan bir oturumdur. Bu ucunu duzeltin, 403'lerin "
    "cogu kaybolur.\n\n"
    "Ama bir CAPTCHA, bir giris duvari ya da bir kullanim kosulu maddesi bir engel degil bir "
    "yanittir. Bunlari asmak soruyu teknikten hukukiye tasir ve dogru sonraki adim bir API "
    "anahtari ya da izin istemektir — ki bu cogu zaman verilir ve her zaman alternatifinden "
    "ucuzdur."
),
"web_scraping.topic8.tip": (
    "403 aldiginizda bir sey degistirmeden once yanit govdesini okuyun. Cogu zaman sebebini "
    "soyler — hiz siniri, eksik baslik, bolge — ve ihtiyaciniz olmayan vekil sunucular uzerine "
    "bir gunluk tahmini bosa cikarir."
),

"data_engineering.topic4.title": "Degismez Yuklemeler — Iki Kez Calismak Guvenli Olmali",
"data_engineering.topic4.body": (
    "Hatlar yarida kalir. Ag kopar, pod tahliye edilir, biri bir bosluk doldurmak icin dunku isi "
    "yeniden calistirir. Korlemesine ekleme yapan bir yukleme, bunlarin her birini bir toplam "
    "yanlis cikana kadar kimsenin fark etmedigi yinelenmis satirlara cevirir.\n\n"
    "**Degismezlik (idempotency)**, iki kez calistirmanin bir kez calistirmakla ayni sonucu "
    "birakmasi demektir. Alisilmis bicimler: yazdiginiz bolumu sil ve yeniden yukle, ya da dogal "
    "bir anahtar uzerinden upsert. Ikisi de dusunmeden yeniden calistirmaniza izin verir."
),
"data_engineering.topic4.tip": (
    "Her satira yuklendigi zamani ve onu yukleyen calistirmayi verin. Alti ay sonra bir sayi "
    "yanlis gorundugunde, o sutun dakikalar icinde bir yanit ile bir kazi projesi arasindaki "
    "farktir."
),

"data_engineering.topic5.title": "Kapida Dogrulayin — Pandera ve Great Expectations",
"data_engineering.topic5.body": (
    "Bozuk veri kendini duyurmaz. Bir sutun sessizce metne doner, bir fiyat eksi gelir, bir "
    "birlestirme satirlarin ucte birini usulca dusurur — ve hat basarili raporlar, cunku hicbir "
    "sey hata firlatmaz.\n\n"
    "Girsite bir sema denetimi bunu dogru anda gurultulu bir basarisizliga cevirir. **Pandera** "
    "sozlesmeyi kodun yaninda Python'da yazar; **Great Expectations** ise profil cikarma ve Python "
    "okumayanlar icin rapor sunan daha agir bir takimdir."
),
"data_engineering.topic5.tip": (
    "Yalnizca turleri degil, **isiniz** hakkinda dogru olan seyleri denetleyin: gelecekte bir "
    "tarih, eksi bir miktar, dune gore satir sayisinda %40 dusus. Bir tur denetiminin asla "
    "yakalayamayacagi hatalari bunlar yakalar."
),

"data_engineering.topic6.title": "Bolumleme — Dosyalar Nasil Dizilir",
"data_engineering.topic6.body": (
    "Tek bir devasa Parquet dosyasi, her sorgunun tamamini okumasi demektir. Insanlarin suzdugu "
    "sutuna gore — neredeyse her zaman bir tarih — bolun, motor dizinlerin tamamini acmadan "
    "atlasin.\n\n"
    "Diger uctaki tuzak cok sayida minik dosyadir: binlerce 2 KB'lik parca, listeleme ve acmada "
    "atlamadan kazandirdigindan fazlasina mal olur. Parcalari birkac yuz megabayt civarinda "
    "tutmayi hedefleyin."
),
"data_engineering.topic6.tip": (
    "Yazmasi kolay olana gore degil, WHERE tumcesinin soyledigine gore bolumleyin. Her sorgu "
    "tarihe gore suzerken musteri kimligine gore bolumlemek, kucuk dosya maliyetinin tamamini "
    "verir ve atlamanin hicbirini vermez."
),

"data_engineering.topic7.title": "SQLAlchemy — Veritabaniyla Konusmak",
"data_engineering.topic7.body": (
    "`pandas.read_sql`, bir baglanti havuzuna, bir islem bloguna ya da ayni kodu hem SQLite hem "
    "PostgreSQL uzerinde calistirmaya ihtiyac duyana kadar yeterlidir. SQLAlchemy, veritabanina "
    "dokunan neredeyse her Python aracinin altindaki katmandir.\n\n"
    "Iki yarisi vardir: SQL kuran ve baglantilari yoneten **Core** ile satirlari nesnelere "
    "esleyen **ORM**. Veri isleri genellikle Core ister — tek tek musteri duzenlemiyor, satir "
    "kumeleri tasiyorsunuzdur."
),
"data_engineering.topic7.tip": (
    "SQL'i asla f-string ile kurmayin. Bagli parametreler yalnizca enjeksiyonun onlenme bicimi "
    "degildir; veritabaninin her cagride yeni bir ifade cozumlemek yerine sorgu planini yeniden "
    "kullanmasini da saglar."
),

"data_engineering.topic8.title": "Duzenleyiciler — Airflow, Prefect, Dagster",
"data_engineering.topic8.body": (
    "cron bir betigi bir saatte calistirir. Bir duzenleyici ise B adiminin A adimina ihtiyaci "
    "oldugunu bilir, basarisiz olani yeniden dener, hangi calistirmanin neden bozuldugunu gosterir "
    "ve hala suren bir isin uzerine yarinin yuklemesini baslatmaz.\n\n"
    "• **Airflow** — yerlesik olan; her yerde, isletmesi en agir\n"
    "• **Prefect** — dekoratorlu sade Python fonksiyonlari; baslamasi en hafif\n"
    "• **Dagster** — calistirilan gorevler yerine uretilen veri VARLIKLARI etrafinda kurulu; "
    "cozumleme islerine iyi oturur"
),
"data_engineering.topic8.tip": (
    "Sade bir betik gercekten canınızı yakana kadar birine basvurmayin. Iki adim ve bir cron "
    "satirinin, bakilacak bir zamanlayiciya, bir veritabanina ve bir web sunucusuna ihtiyaci yok."
),

"data_engineering.topic9.title": "Toplu mu Akis mi — ve Ne Degisir",
"data_engineering.topic9.body": (
    "Toplu isleme, sinirli bir kumeyi zamanlanmis isler: dunku siparisler, 02:00'de. Akis isleme "
    "ise olaylari geldikce isler ve hic bitmez.\n\n"
    "Akis, hizlandirilmis toplu isleme degildir — toplu islemede olmayan sorunlar getirir. Olaylar "
    "sirasiz ve gec gelir, bu yuzden \"10:00 penceresi\" asla gercekten kapanmaz; durum olaylar "
    "arasinda bir yerde yasamak zorundadir; ve tam olarak bir kez teslim, varsayilan degil bir "
    "tasarim kararidir. Cogu takim daha kisa bir toplu islem araligi ister ama Kafka istedigini "
    "sanir."
),
"data_engineering.topic9.tip": (
    "Verinin her yasta ne degerde oldugunu sorun. Bes dakikalik bir yanit, bir saniyelik kadar "
    "iyiyse, bes dakikada bir toplu calistirin ve aksamlarinizi koruyun."
),

"rust.topic7.title": "GIL'i Birakmak — Rust'tan Gercek Paralellik",
"rust.topic7.body": (
    "Bir Rust eklentisi hizlidir ama varsayilan olarak calisirken GIL'i elinde tutar; yani onu "
    "cagiran dort Python is parcacigi yine sirayla calisir. `Python::allow_threads`, hicbir Python "
    "nesnesine dokunmayan bir hesaplama suresince GIL'i geri verir — ve ancak o zaman bu dort is "
    "parcacigi gercekten ayni anda calisir.\n\n"
    "Polars gibi kutuphanelerin siradan Python kodundan cekirdeklere yayilmasinin gercek sebebi "
    "budur: agir dongu Rust'tadir ve o calisirken yorumlayici serbesttir."
),
"rust.topic7.tip": (
    "Kural kesindir: birakilan blogun icinde hicbir Python nesnesine dokunulamaz. Ihtiyaciniz olani "
    "once duz Rust turlerine kopyalayin — PyO3'un odunc denetleyicisi bunu zorunlu kilar; bu yuzden "
    "yalnizca hizli degil, guvenlidir."
),

"rust.topic8.title": "Rust Ne Zaman Cevap Degildir",
"rust.topic8.body": (
    "Rust'a yeniden yazmak elinizdeki en pahali eniyilemedir ve cogu zaman ucuncu en iyisidir. Ona "
    "uzanmadan once:\n\n"
    "• **Profilleyin.** Yavas kisim nadiren hissettiginiz yerdedir. `py-spy top -- python x.py` "
    "saniyeler icinde yanit verir ve kod degisikligi istemez.\n"
    "• **Vektorlestirin.** Bir NumPy ya da Polars ifadesi zaten C ya da Rust'tir. Bir Python "
    "dongusunu dizi islemine cevirmek cogu zaman ayni 50 kati bir saatlik isle kazandirir.\n"
    "• **Onbellekleyin.** Dogru fonksiyon uzerindeki `functools.lru_cache`, herhangi bir yeniden "
    "yazimdan daha cok basarim projesini bitirmistir.\n\n"
    "Rust, sicak dongu gercekten skalerse, gercekten sizinse ve gercekten darbogazsa hakkini verir."
),
"rust.topic8.tip": (
    "Bir Rust eklentisi ayrica size bir derleme araç zinciri, uc platform icin wheel ve bir CI "
    "matrisi getirir. Bunu olcumden sonra degil, once hesaba katin."
),

"package_reference.title": "Paket Rehberi",
"package_reference.desc": "VenvStudio'nun sundugu her paket, ne ise yaradigi ve belgelerinin nerede oldugu",


}
