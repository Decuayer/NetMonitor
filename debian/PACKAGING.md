# netmonitor Debian paketlemesi

Ubuntu 24.04 (noble) için PPA'ya yüklenebilir bir kaynak paketi. Bu belge,
`debian/` altındaki her dosyanın ne yaptığını ve **neden öyle yazıldığını**
açıklar. Dosya `debian/` içinde, çünkü `3.0 (quilt)` formatında `debian/`
dışındaki her şey upstream tarball'ından gelmek zorunda (aşağıya bakın).

## Genel resim

```
upstream (git tag v0.1.0)  ──git archive──>  netmonitor_0.1.0.orig.tar.gz
debian/                    ──dpkg-source──>  netmonitor_0.1.0-1~ppa1.debian.tar.xz
                                              netmonitor_0.1.0-1~ppa1.dsc
dpkg-buildpackage ──> netmonitor_0.1.0-1~ppa1_all.deb
```

**Sürüm `0.1.0-1~ppa1`:**
- `0.1.0` upstream sürümü (`src/netmonitor/__init__.py` ile aynı).
- `-1` Debian revizyonu.
- `~ppa1`: tilde, sürümü "daha küçük" yapar. Yani `0.1.0-1~ppa1 < 0.1.0-1`.
  İleride paket resmi arşive `0.1.0-1` olarak girerse, PPA kullanıcıları
  otomatik olarak resmi sürüme geçer.

**Mimari `all`:** Paket saf Python; derlenmiş kod yok. Tek bir `.deb`
amd64, arm64 vb. her yerde çalışır.

## Dosyalar

### `debian/control`: kaynak ve ikili paket tanımı
- **`Build-Depends`**
  - `debhelper-compat (= 13)`: debhelper davranış seviyesini seçer.
    Ayrı bir `debian/compat` dosyası yerine modern yöntem.
  - `dh-sequence-python3`: `dh_python3`'ü sıraya ekler. Eski yöntem
    `--with python3` idi; bu, aynı işi bir build-dependency olarak yapar.
  - `dh-sequence-installsysusers`: compat 13'te `dh_installsysusers`
    **varsayılan sırada değildir** (compat 14'te olacak). Bu satır olmadan
    `netmonitor.sysusers` sessizce yok sayılıyordu; derleme çıktısını
    inceleyerek yakaladık.
  - `pybuild-plugin-pyproject`: pybuild'in `pyproject.toml` (PEP 517)
    ile derlemesini sağlar. Projede `setup.py` yok.
  - `python3-psutil <!nocheck>`, `python3-pytest <!nocheck>`: yalnızca
    derleme sırasındaki testler için. `<!nocheck>` profili, testler
    kapatıldığında (`DEB_BUILD_PROFILES=nocheck`) bunları gereksiz kılar.
  - scapy derleme bağımlılığı **değil**: hiçbir test scapy import etmiyor.
- **`Depends: ${python3:Depends}`**: `dh_python3`, `pyproject.toml`'daki
  `scapy` ve `psutil` bağımlılıklarını arşivdeki `python3-scapy` ve
  `python3-psutil` paketlerine kendisi eşler. Elle yazmak tekrar olurdu;
  oluşan `.deb`'de bunların çıktığını doğruladık. `[dashboard]` extra'sı
  bu eşlemeye girmez.
- **`Recommends: tcpdump`**: scapy, Linux'ta `tcp or udp` BPF filtresini
  tcpdump ile derler. tcpdump yoksa kod filtresiz yakalamaya düşer: çalışır
  ama daha çok CPU harcar. "Normalde olmalı ama şart değil" tam olarak
  Recommends'in anlamı.
- **`Suggests: lsof`**: süreç eşlemede yalnızca yedek yöntem. Servis
  root olmadığı için zaten az işe yarar.
- **`Rules-Requires-Root: no`**: derleme fakeroot gerektirmez; dosya
  sahiplikleri hep root:root.
- **`Section: net`**, **`Standards-Version: 4.6.2`**: noble'daki lintian'ın
  bildiği politika sürümü.
- `Testsuite: autopkgtest` alanı **yok**: dpkg-source bunu
  `debian/tests/control`'dan kendisi ekler. Elle yazınca lintian
  `unnecessary-testsuite-autopkgtest-field` uyarısı veriyordu.

### `debian/rules`: derleme
```make
%:
	dh $@ --buildsystem=pybuild
```
Her şeyi dh ve pybuild yapar: wheel'i derler, testleri pytest ile çalıştırır,
`debian/netmonitor/` içine kurar. İki özelleştirme var:

1. **`execute_after_dh_auto_install`: dashboard'u siler.** Kurulumdan sonra
   `netmonitor/dashboard/` kaldırılır. Glob (`python3*`) şart: bu anda
   dosyalar `python3.12/dist-packages` altında. `dh_python3` onları
   `python3/dist-packages`'a daha sonra taşıyor. İlk denemede yol yanlıştı
   ve dashboard pakete girmişti; `dpkg-deb -c` ile yakaladık.
   `override_` yerine `execute_after_` kullandık: komutu değiştirmiyoruz,
   arkasına bir adım ekliyoruz (debhelper ≥ 12.8).
2. **`override_dh_installsystemd`: `--no-enable`.** Paket kurulunca bir
   trafik dinleyicisinin kendiliğinden başlaması gizlilik açısından yanlış
   olur; yönetici `systemctl enable --now` ile açmalı.
   - `--no-start` **bilinçli olarak eklenmedi.** O seçenek prerm'deki
     "kaldırırken durdur" ve "yükseltmede yeniden başlat" adımlarını da
     siliyor. İlk denemede prerm'in servisi durdurmadığını gördük.
   - Yalnızca `--no-enable` yeterli, çünkü `deb-systemd-invoke` disable
     edilmiş bir unit'i başlatmaz. Kurulumda "netmonitor.service is a
     disabled or a static unit, not starting it" mesajı çıkar.

### `debian/changelog`
Sürüm, hedef dağıtım (`noble`) ve maintainer burada; `dpkg` sürümü buradan
okur. PPA'ya yüklemede dağıtım alanı Launchpad'in hangi seriye derleyeceğini
belirler. Yeni sürümler `dch -i` ile eklenir.

### `debian/copyright`: DEP-5
Makine tarafından okunabilir format. Lisansın adı DEP-5/SPDX'te
**`Expat`**, çünkü "MIT" adı belirsiz (birden çok MIT varyantı var); Debian
bu metin için Expat adını kullanır. Lisans metni repo kökündeki `LICENSE`
ile birebir aynı (diff ile kontrol edildi). `debian/*` için ayrı bir
paragraf var; paketlemenin lisansı upstream'den farklı olabilir.

### `debian/source/format`: `3.0 (quilt)`
Kaynak paket iki parçadan oluşur: değiştirilmemiş upstream tarball'ı
(`.orig.tar.gz`) ve `debian/` dizini (`.debian.tar.xz`). Upstream koda
yapılan değişiklikler `debian/patches/` altında quilt yamaları olarak durur.
Bu sürümde yama yok: gerekli kod değişiklikleri (capability kontrolü,
dashboard'un yokluğunu tolere etme) upstream'e commit edildi ve tag'lendi.
Yapılabiliyorsa doğru yol budur.

`native` format kullanılmadı: o, "upstream ile paket aynı şey" demektir ve
Debian revizyonu (`-1`) taşıyamaz.

### `debian/watch`: yeni upstream sürümlerini bulma
`uscan`, GitHub API'den `vX.Y.Z` tag'lerini listeler, en yenisini indirir ve
`netmonitor-X.Y.Z.tar.gz` olarak adlandırır. HTML tags sayfası yerine API
kullanılıyor, çünkü sayfa JavaScript ile çiziliyor. **Doğrulanmadı:**
`v0.1.0` tag'i henüz GitHub'a push edilmedi.

### `debian/tests/control`: autopkgtest
Kurulu paketi test eder; derleme ağacını değil. Üç test:

| Test | Ne kontrol ediyor | Kısıt |
|---|---|---|
| `netmonitor --version && netmonitor info` | CLI kuruluyor ve açılıyor | `superficial`: yalnızca duman testi |
| `unittests` | Upstream pytest testleri, **kurulu** pakete karşı | `allow-stderr` |
| `service` | Servis `netmonitor` kullanıcısıyla çalışıyor, CapEff tam olarak `0x3000` (NET_ADMIN + NET_RAW), DB oluşuyor | `needs-root`, `isolation-container`: gerçek systemd gerekiyor |

`unittests` testleri geçici bir dizine kopyalar. Kaynak ağacında çalışsaydı
Python `./src`'yi değil kurulu paketi import ettiğinden emin olamazdık.
Dashboard pakette olmadığı için dashboard testleri `importorskip` ile
atlanır.

### `debian/netmonitor.service`: root olmadan yakalama
- **`User=netmonitor`**: sabit bir sistem kullanıcısı. `DynamicUser=`
  yerine bunu seçtik, çünkü:
  - DynamicUser'da veri `/var/lib/private/` altında, root dışında
    erişilemez durur.
  - Sabit kullanıcı ve grup sayesinde yönetici, kullanıcıları
    `netmonitor` grubuna ekleyip veritabanını okutabilir (ör. ayrı kurulan
    dashboard ile).
- **`AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN`**: root yerine yalnızca
  iki yetki.
  - `CAP_NET_RAW` AF_PACKET soketi açar; yakalamanın kendisi budur.
  - `CAP_NET_ADMIN` arayüzü promiscuous moda alır.
  - "Ambient" olmaları gerekiyor: `/usr/bin/python3` dosya capability'si
    taşımadığı için normal (permitted) yetkiler `exec` sırasında düşer.
    Ambient yetkiler exec'ten sonra kalır.
- **`CapabilityBoundingSet=`** aynı iki yetki. Süreç hiçbir yolla daha
  fazlasını kazanamaz. **`NoNewPrivileges=yes`** setuid ikililer üzerinden
  yükselmeyi engeller.
- **Kod tarafı:** `monitor.py` önceden "root değilsen çık" diyordu. Artık
  `/proc/self/status` içindeki `CapEff` maskesinde CAP_NET_RAW bitine
  (13) bakıyor (`platform_support.has_capture_privileges()`).
- **`StateDirectory=netmonitor`**, **`StateDirectoryMode=0750`**,
  **`UMask=0027`**: systemd `/var/lib/netmonitor`'u kullanıcı adına
  oluşturur. Dizin 0750, DB 0640; yalnızca `netmonitor` grubu okuyabilir.
  Yakalanan trafik hassas veridir.
- **`Environment=NETMONITOR_DB=...`**: kod, root olmayan bir kullanıcı
  için veritabanını XDG yoluna yazar. Servis kullanıcısının home'u
  `/var/lib/netmonitor` olduğu için bu yol
  `/var/lib/netmonitor/.local/share/...` olurdu. Ortam değişkeni bunu
  sabitler.
- **`PYTHONUNBUFFERED=1`**: çıktılar journal'a gecikmeden düşer.
- **Sıkılaştırma:** `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`,
  `PrivateDevices`, `RestrictAddressFamilies` (AF_PACKET dahil),
  `SystemCallFilter=@system-service`…
  - **`ProtectProc=` bilinçli olarak yok**: süreç eşleme diğer süreçlerin
    `/proc` girdilerini görmek zorunda.
  - `MemoryDenyWriteExecute=` eklenmedi: Python/ctypes ile uyumsuzluk
    riski var.
- **Arayüz seçimi:** `/etc/default` dosyası yerine
  `systemctl edit netmonitor` drop-in'i. Bu systemd'nin doğal yöntemi ve
  pakete ek bir conffile getirmiyor.

**Bilinen sınırlama:** Bir paketi sürece eşlemek için `/proc/<pid>/fd`
okunmalı. Kernel bunu başka kullanıcıların süreçleri için yalnızca
`CAP_SYS_PTRACE` ile izin verir. Bu yüzden servis varsayılan olarak çoğu
trafiği "Unknown" diye kaydeder; testte de öyle oldu. CAP_SYS_PTRACE
verilmedi, çünkü diğer süreçlerin belleğini okumaya da izin veren çok
geniş bir yetki. İsteyen yönetici için README.Debian'da bir drop-in var.
**Bu drop-in'in gerçekten işe yaradığı test edilmedi.**

### `debian/netmonitor.sysusers`
```
u netmonitor - "Network traffic monitor" /var/lib/netmonitor
```
systemd-sysusers formatı. `dh_installsysusers` dosyayı
`/usr/lib/sysusers.d/netmonitor.conf` olarak kurar ve postinst'e
`systemd-sysusers` çağrısını ekler. Bildirimsel olduğu için elle yazılmış
`adduser` postinst kodundan daha basit ve hataya daha az açık. UID/GID
dinamik olarak atanır (`-`), shell varsayılan olarak `nologin`.

### `debian/netmonitor.postrm`
Purge'de `/var/lib/netmonitor`'u siler; remove'da dokunmaz. Policy'ye göre
`remove` kullanıcı verisini korur, `purge` her şeyi temizler. Sistem
kullanıcısı silinmez: Debian'da yaygın uygulama budur, çünkü o UID'e ait
dosyalar başka yerlerde kalmış olabilir ve UID'in yeniden kullanılması
güvenlik sorunu doğurur. `#DEBHELPER#` satırı, debhelper'ın ürettiği
parçaların (systemd purge temizliği) eklendiği yer.

### `debian/netmonitor.1` + `debian/netmonitor.manpages`
Policy her `/usr/bin` programı için man sayfası ister (yoksa lintian
`no-manual-page` der). `.manpages` dosyası `dh_installman`'e neyi
kuracağını söyler. Lintian'ın pedantik `maintainer-manual-page` notu,
"bu sayfayı upstream'e gönder" önerisi; zararsız.

### `debian/netmonitor.docs`
`README.md` dosyasını `/usr/share/doc/netmonitor/` altına kurar.

### `debian/README.Debian`
Kullanıcıya Debian'a özgü bilgiler: servis nasıl açılır, veriye kim erişir,
CAP_SYS_PTRACE ödünleşimi ve **dashboard'un neden pakette olmadığı**.
Özetle:
- Streamlit arşivde yok. Bir paket yalnızca apt'nin kurabileceği
  paketlere bağımlı olabilir, yani dashboard bu paketle asla çalışamazdı.
- Streamlit'i ve onun büyük bağımlılık ağacını (JS frontend dahil)
  paketlemek, isteğe bağlı bir görüntüleyici için orantısız iş.
- Import edilemeyen kodu kurmak yalnızca hata üretirdi.

Dashboard ayrı bir venv'e kurulur ve yalnızca servisin yazdığı veritabanını
okur. `netmonitor dashboard` bu durumda kullanıcıyı README.Debian'a
yönlendirir.

## Değerlendirilip seçilmeyen alternatifler

| Alternatif | Neden seçilmedi |
|---|---|
| Paket adı `python3-netmonitor` | Bu bir uygulama, kütüphane değil. Debian Python politikası `python3-*` adını import edilmesi amaçlanan modüller için kullanır. |
| Modülü `/usr/share/netmonitor`'a özel kurmak | Python politikasının uygulamalar için tercih ettiği yol. Ama ek bir başlatıcı betik gerektirir; ilk sürüm için kamuya açık `dist-packages` yeterli ve yaygın. İyileştirme adayı. |
| `DynamicUser=yes` | Veri `/var/lib/private`'ta, yalnızca root okuyabilir; dashboard'la paylaşım zorlaşır. |
| Dashboard'u ikinci bir ikili pakette, `Depends: streamlit` ile | Arşivde olmayan paketlere bağımlılık kurulamaz hale getirir; Launchpad bu paketi derler ama kimse kuramaz. |
| Servisi kurulumda otomatik başlatmak | Trafik dinleyicisi açık bir yönetici kararıyla başlamalı. |

## Derleme ve doğrulama

```bash
# upstream tarball (tag'den, tekrarlanabilir)
git archive --format=tar.gz --prefix=netmonitor-0.1.0/ \
    -o ../netmonitor_0.1.0.orig.tar.gz v0.1.0

dpkg-buildpackage -us -uc        # ikili + kaynak, imzasız
lintian -I --pedantic ../netmonitor_0.1.0-1~ppa1_*.changes

# PPA'ya yükleme: imzalı kaynak paketi (Launchpad ikiliyi kendi derler)
debuild -S -sa                   # -sa: ilk yüklemede orig tarball'ı dahil et
dput ppa:<kullanıcı>/<ppa> ../netmonitor_0.1.0-1~ppa1_source.changes
```

Aynı upstream sürümü için Launchpad'e hep **aynı** orig tarball
yüklenmelidir. Bir kez yüklendikten sonra checksum değişirse yükleme
reddedilir.

Bu makinede (Ubuntu 24.04, arm64) yapılan kontroller:
- `dpkg-buildpackage`: başarılı. Derleme sırasında 59 test geçti.
  `build-essential` kurulu olmadığı için `-d` ile çalıştırıldı; arch:all
  bir paket derleyici kullanmaz.
- `lintian --pedantic`: yalnızca `P: maintainer-manual-page`.
- `.deb` içeriği: dashboard yok; sysusers, service ve man sayfası var.
  Depends: `python3-psutil, python3-scapy, systemd | ...`.
- Kurulum: kullanıcı oluştu, servis disabled ve başlamadı,
  `netmonitor dashboard` yönlendirme mesajı verdi.
- `debian/tests/service` (elle): geçti. Servis uid 988 ile çalıştı,
  CapEff `0x3000`, birkaç saniyede 574 paket yakalandı. Dizin/dosya izinleri
  0750/0640.
- `debian/tests/unittests` (elle, kurulu pakete karşı): 56 geçti,
  3 atlandı (dashboard).
- Servis çalışırken `apt purge`: prerm durdurdu; `/var/lib/netmonitor`
  ve unit silindi.
- **Yapılmadı:** autopkgtest aracıyla izole testbed (lxd/qemu), `uscan`,
  imzalı kaynak yükleme, CAP_SYS_PTRACE drop-in denemesi.
