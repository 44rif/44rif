#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
SORU 2 - Ileri Kontrol Muhendisligi (20 puan)
Ayrık zamanli kapali dovme sistemi:

    x[k+1] = a * x[k] - K * x[k-1]

Nominal: a = 1.2. Gercek sistemde a sabit ama a \in [1.1, 1.3] arasi degisebilir.
K reel sayidir.

BU DOSYA:
 1. Nominal sistemin asimptotik kararlı oldugu tum K degerleri (analitik).
 2. Nominal kutup büyüklüklerinin maksimumunun en aza indirildigi K.
 3. Tum belirsizlik icin kararliligi garantileyen K araligi.
 4. En kotu durumdaki kutup büyüklüğünü minimize eden robust K.
 5. Analitik cozumun Python ile sayisal dogrulamasi.
 6. Aktuator doyumunun eklenmesi durumunda analizin gecerliliginin kaybolabilecegi
    koşullarin aciklamasi.

Tum muhakeme kendi analize dayanir; Python standart kutuphanesi kullanilir.
Mevcut proje dosyaları degistirilmemistir.
================================================================================
"""

import math
import random
import cmath


# ---------------------------------------------------------------------------
# Sistem modeli
# x[k+1] = a x[k] - K x[k-1]
# Durum vektoru z[k] = [x[k], x[k-1]]^T =>
# z[k+1] = [[a, -K],[1, 0]] z[k]
# Karakteristik polinom: p(lambda) = lambda^2 - a lambda + K
# ---------------------------------------------------------------------------
def poles(a, K):
    """Karakteristik kökler: lambda^2 - a lambda + K = 0."""
    delta = a * a - 4.0 * K
    if delta >= 0.0:
        r = math.sqrt(delta)
        return ((a + r) / 2.0, (a - r) / 2.0)
    re = a / 2.0
    im = math.sqrt(-delta) / 2.0
    return (complex(re, im), complex(re, -im))


def jury_stable(a, K):
    """
    Jury kararliligi kriterleri (ikinci derece, p(l)=l^2 + a1 l + a2,
    burada a1 = -a, a2 = K):
      (i)  1 + a1 + a2 > 0  =>  K > a - 1
      (ii) 1 - a1 + a2 > 0  =>  K > -a - 1
      (iii)|a2| < 1         =>  -1 < K < 1
    Kökler birim çemberin içindedir (asimptotik kararlik) ise ve sadece ise
    bu üç kural aynı anda sağlanır (esitlik durumlari kenar çemberde,
    yani marginal, asimptotik OLDUR).
    """
    return (K > a - 1) and (K > -a - 1) and (-1 < K < 1)


def max_pole_abs(a, K):
    p1, p2 = poles(a, K)
    return max(abs(p1), abs(p2))


# ---------------------------------------------------------------------------
# 1) Nominal (a = 1.2): asimptotik kararlilik icin K araligi
# ---------------------------------------------------------------------------
def solve_q1():
    a = 1.2
    print("SORU 2.1 - Nominal sistem (a = 1.2), asimptotik kararlilik")
    print("-----------------------------------------------------------------------")
    print("Durum matrisi   : [[ a, -K], [1, 0]]")
    print("Karakteristik   : lambda^2 - a lambda + K = 0")
    print("Jury kriterleri :")
    print("   1 - a + K > 0  => K >  a - 1  = %g" % (a - 1.0))
    print("   1 + a + K > 0  => K > -a - 1  = %g" % (-a - 1.0))
    print("   |K| < 1        => -1 < K < 1")
    print("-----------------------------------------------------------------------")
    print(f"Karitik a = 1.2 icin: K > 0.2, K > -2.2, -1 < K < 1")
    print(f"Sonuc: Nominal asimptotik kararlilik icin  K \u00b1 (0.2, 1) (acik aralik).")
    print(f"       Kenar noktalari marginaldir: K=0.2'de lambda=1, K=1'de |lambda|=1.")


# ---------------------------------------------------------------------------
# 2) Nominal: max |lambda| en kucuk K
# ---------------------------------------------------------------------------
def solve_q2():
    a = 1.2
    print("\nSORU 2.2 - Nominal sistemde max |kutup| minimize etme")
    print("-----------------------------------------------------------------------")
    print("Ayirma discrimant: Delta = a^2 - 4K = 1.44 - 4K.")
    print("   K <= 0.36 : gercek kökler, dominant kök (1.2 + sqrt(1.44-4K))/2,")
    print("                K'arttikca azalir; K=0.36'te deger = 0.6.")
    print("   K >= 0.36 : karmaşık kök çifti, |lambda| = sqrt(K), K'arttikca")
    print("                buyuler; K=0.36'de deger = 0.6.")
    print("-----------------------------------------------------------------------")
    K_star = a * a / 4.0  # 0.36
    lam = a / 2.0         # 0.6 (tekrarlanan kök)
    print(f"Sonuc: K* = a^2/4 = 0.36, tekrarlanan kutup lambda = 0.6,")
    print(f"       min max |kutup| = 0.6.")


# ---------------------------------------------------------------------------
# 3) Robust kararlilik: tum a \in [1.1, 1.3] icin
# ---------------------------------------------------------------------------
def solve_q3():
    print("\nSORU 2.3 - Tum belirsizlik icin kararlilik (a \u00b1 [1.1, 1.3])")
    print("-----------------------------------------------------------------------")
    print("Tum a icin gerekli: K > a - 1  =>  K > max(a) - 1 = 0.3")
    print("                    K > -a - 1 => K > -2.4 (gereksiz)")
    print("                    |K| < 1    => -1 < K < 1")
    print("-----------------------------------------------------------------------")
    print(f"Sonuc: Robust kararlilik icin K \u00b1 (0.3, 1).")
    print(f"       Kenar K=0.3'de a=1.3 icin lambda=1 (marginal, REDDEDILIR).")



# ---------------------------------------------------------------------------
# 4) Robust minimax: en kotu durumdaki |lambda| en kucuk K
# ---------------------------------------------------------------------------
def solve_q4():
    a_hi = 1.3
    K_star = a_hi * a_hi / 4.0  # 0.4225
    worst = math.sqrt(K_star)   # 0.65
    print("\nSORU 2.4 - Robust minimax (en kotu |lambda| minimum)")
    print("-----------------------------------------------------------------------")
    print("Iki durum icin a \u00b1 [1.1, 1.3]:")
    print("   (i)  K >= 1.3^2/4 = 0.4225 : tum a icin Delta <= 0, karmaşık kökler,")
    print("        |lambda| = sqrt(K) => en kotu = sqrt(K), minimum K=0.4225'de = 0.65.")
    print("   (ii) K < 0.4225           : a = 1.3'de Delta > 0, gercek kökler,")
    print("        dominant (1.3 + sqrt(1.69-4K))/2 > 0.65 => en kotu > 0.65.")
    print("   K > 0.4225 ise |lambda| = sqrt(K) > 0.65 tum a icin.")
    print("-----------------------------------------------------------------------")
    print(f"Sonuc: Robust K* = 0.4225, en kotu durumdaki max |kutup| = 0.65.")
    print(f"       (Butun a \u00b1 [1.1,1.3] icin karmaşık kökler, |lambda| = 0.65 sabittir.)")
    print(f"       Kararlilik kosi saglanir: 0.4225 \u00b1 (0.3, 1).")



# ---------------------------------------------------------------------------
# 5) Sayisal dogrulama
# ---------------------------------------------------------------------------
def solve_q5():
    print("\nSORU 2.5 - Sayisal dogrulama")
    print("-----------------------------------------------------------------------")

    # 5a) Jury kriterleri ile koksal kök hesabi arasindaki eslik, dense grid.
    mismatches = 0
    checked = 0
    for i in range(2001):
        a = 1.0 + 0.4 * i / 2000.0
        for j in range(2001):
            K = -1.1 + 2.2 * j / 2000.0
            j_stable = jury_stable(a, K)
            p1, p2 = poles(a, K)
            num_stable = (abs(p1) < 1.0) and (abs(p2) < 1.0)
            checked += 1
            if j_stable != num_stable:
                mismatches += 1
    print(f"Grid karsilastirmasi (2001x2001 = {checked} nokta):")
    print(f"  Jury kriterleri ile koksal hesap uyumsuzluk sayisi: {mismatches}")
    assert mismatches == 0, "Jury/eslik hatasi!"

    # 5b) Nominal aralik (0.2, 1): icte kararli, kenarlarda marginal.
    for K in (0.200001, 0.5, 0.999999):
        assert jury_stable(1.2, K), K
        p1, p2 = poles(1.2, K)
        assert max(abs(p1), abs(p2)) < 1.0
    for K in (0.199999, 1.000001):
        assert not jury_stable(1.2, K), K
    # Kenar noktaları kesin aritmetikle (1.2 - 1.0 float hassasi icin):
    from fractions import Fraction
    for Kf in ("0.2", "1.0"):
        assert not jury_stable(Fraction(6, 5), Fraction(Kf)), Kf
    p1, p2 = poles(1.2, 0.2)
    assert abs(p1 - 1.0) < 1e-12 or abs(p2 - 1.0) < 1e-12
    p1, p2 = poles(1.2, 0.36)
    assert abs(p1 - 0.6) < 1e-12 and abs(p2 - 0.6) < 1e-12
    print("Nominal aralik (0.2, 1) ve kenar noktalari dogrulandi.")
    # 5c) Robust aralik (0.3, 1): ayrinca ornekleme ile.
    for K in (0.300001, 0.4225, 0.7, 0.999999):
        assert all(jury_stable(a, K) for a in (1.1, 1.2, 1.3)), K
        assert all(max_pole_abs(a, K) < 1.0 for a in (1.1, 1.2, 1.3))
    for K in (0.299999, 1.000001):
        bad = [a for a in (1.1, 1.3) if not jury_stable(a, K)]
        assert bad, K  # kenarlarda en az bir a icin kararsiz
    # Robust kenar noktaları kesin aritmetikle:
    for Kf in ("0.3", "1.0"):
        K = Fraction(Kf)
        bad = [a for a in (Fraction(11, 10), Fraction(13, 10)) if not jury_stable(a, K)]
        assert bad, Kf  # K=0.3'de a=1.3 icin lambda=1; K=1'de |lambda|=1
    print("Robust aralik (0.3, 1) dogrulandi.")

    # 5d) Rastgele (a, K) ciftleri ile capraz kontrol (a \u00b1 [1.1, 1.3]).
    rng = random.Random(7)
    for _ in range(50000):
        a = 1.1 + 0.2 * rng.random()
        K = -1.05 + 2.1 * rng.random()
        j = jury_stable(a, K)
        p1, p2 = poles(a, K)
        n = (abs(p1) < 1.0) and (abs(p2) < 1.0)
        assert j == n, (a, K, j, n, p1, p2)
    print("50000 rastgele (a, K) juri/eslik capraz kontrolu gecti.")

    # 5e) Robust minimax taramasi: K'ye gore en kotu a.
    best_K, best_val = None, None
    n_a = 2001
    for ii in range(1201):
        K = 0.30 + 0.70 * ii / 1200.0
        worst = 0.0
        for jj in range(n_a):
            a = 1.1 + 0.2 * jj / (n_a - 1)
            worst = max(worst, max_pole_abs(a, K))
        if best_val is None or worst < best_val - 1e-9:
            best_val, best_K = worst, K
    print(f"Sayisal taramayla robust optimum: K = {best_K:.4f}, min worst |lambda| = {best_val:.6f}")
    assert abs(best_K - 0.4225) < 0.01, best_K
    assert abs(best_val - 0.65) < 0.01, best_val
    print("Robust minimax sonucu (K=0.4225, worst=0.65) sayisal olarak dogrulandi.")





# ---------------------------------------------------------------------------
# 6) Aktuator doyumu
# ---------------------------------------------------------------------------
def solve_q6():
    print("\nSORU 2.6 - Aktuator doyumu ve analizin gecerliligi")
    print("-----------------------------------------------------------------------")
    print("Yukaridaki tum sonuc LINEER sistem icin gecerlidir; girdi sinirsizdir.")
    print("Aktuator doyumu (saturation) eklendiginde sistem NONLINEAR hal alir:")
    print("   u_sat = sat(u) = umax, u > umax; u, |u| <= umax; -umax, u < -umax.")
    print("Sonuclarin gecerliligini kaybedebilecegi durumlar:")
    print(" 1. Bolgesel kararlilik: Lineer kararlilik Origini coken bir")
    print("     atraksiyon havzasinda garanti verir, GLOBAL kararlilik degil.")
    print("     Buyuk baslangic degeri veya buyuk bokim doyuma girerse, etkin gan")
    print("     duser ve sistem kararsiz davranabilir veya sivrilla olusabilir.")
    print(" 2. Gecerlilik kosulu: K araliklari, surekli olarak 'aktuator asla")
    print("     doyamaz' (tum yoruntu icin |u[k]| < umax) varsayildiginda gecerlidir.")
    print("     Bunun icin invariant-kume / Lyapunov elipsi analizi gerekir ve elips")
    print("     doyumsuz bölge icinde kalmali.")
    print(" 3. Duyarlik: Doyum faz marjinini kirar, asiri gecü ve uzun gecis suresi")
    print("     dogurur; girdi sinirlaninca durum hali toplanmaya devam edip buyuk")
    print("     asiri gecu / carpisma hareketi olabilir.")
    print(" 4. Yeniden baslatma: Buyuk durum vektoru ile baslansa lineer analiz")
    print("     gecersiz.")
    print("-----------------------------------------------------------------------")
    print("Sonuc: Doyumsuz icin elde edilen K araliklari, |u| < umax korundugu")
    print("sinyaller icin (bolgesel) gecerlidir; kuresel garanti yoktur.")


def main():
    print("SORU 2 - Ayrık zamanli kapali dovme: x[k+1] = a x[k] - K x[k-1]")
    print("=" * 71)
    solve_q1()
    solve_q2()
    solve_q3()
    solve_q4()
    solve_q5()
    solve_q6()
    print("\n" + "=" * 71)
    print("Tum analitik sonuclar sayisal olarak dogrulandi.")


if __name__ == "__main__":
    main()