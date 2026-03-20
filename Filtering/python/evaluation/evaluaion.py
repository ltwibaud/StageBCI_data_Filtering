import numpy as np
import pandas as pd
import scipy.signal as signal
import matplotlib.pyplot as plt


# ==============================================================================
# FONCTIONS UTILITAIRES
# ==============================================================================

def _psd(x: np.ndarray, fs: float, nperseg: int = 512):
    """Calcule la PSD d'un signal via Welch."""
    nperseg = min(nperseg, len(x))
    return signal.welch(x - np.mean(x), fs=fs, nperseg=nperseg)


def _puissance_bande(freqs, psd, f_min, f_max):
    """Intègre la puissance dans une bande fréquentielle."""
    mask = (freqs >= f_min) & (freqs <= f_max)
    if not mask.any():
        return 0.0
    return np.trapezoid(psd[mask], freqs[mask])


# ==============================================================================
# MÉTRIQUES INDIVIDUELLES
# ==============================================================================

def calculer_ARR_HF(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                    fs: float, f_haute: float) -> pd.Series:
    """
    ARR Haute Fréquence — Artifact Rejection Rate au-dessus de f_haute.
    Mesure le % de puissance HF supprimée par le filtre.

    Seuil recommandé : ARR_HF > 90%

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré
        fs       : fréquence d'échantillonnage
        f_haute  : fréquence de coupure haute de la bande utile

    Retourne :
        Series avec ARR_HF (%) par canal
    """
    resultats = {}
    for col in df_brut.columns:
        freqs, psd_b = _psd(df_brut[col].values,   fs)
        freqs, psd_f = _psd(df_filtre[col].values, fs)
        P_avant = _puissance_bande(freqs, psd_b, f_haute, fs / 2)
        P_apres = _puissance_bande(freqs, psd_f, f_haute, fs / 2)
        resultats[col] = round((1 - P_apres / P_avant) * 100, 2) if P_avant > 0 else 0.0
    return pd.Series(resultats, name="ARR_HF (%)")


def calculer_ARR_BF(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                    fs: float, f_basse: float) -> pd.Series:
    """
    ARR Basse Fréquence — Artifact Rejection Rate en dessous de f_basse.
    Mesure le % de puissance BF (dérive DC) supprimée par le filtre.

    Seuil recommandé : ARR_BF > 90%

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré
        fs       : fréquence d'échantillonnage
        f_basse  : fréquence de coupure basse de la bande utile

    Retourne :
        Series avec ARR_BF (%) par canal
    """
    resultats = {}
    for col in df_brut.columns:
        freqs, psd_b = _psd(df_brut[col].values,   fs)
        freqs, psd_f = _psd(df_filtre[col].values, fs)
        P_avant = _puissance_bande(freqs, psd_b, 0, f_basse)
        P_apres = _puissance_bande(freqs, psd_f, 0, f_basse)
        resultats[col] = round((1 - P_apres / P_avant) * 100, 2) if P_avant > 0 else 0.0
    return pd.Series(resultats, name="ARR_BF (%)")


def calculer_SNR(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                 fs: float, bande: list) -> pd.DataFrame:
    """
    SNR dans la bande utile — avant et après filtrage.
    SNR = puissance dans la bande / puissance hors bande (en dB).

    Seuil recommandé : SNR_gain > 0 dB (filtrage bénéfique)

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré
        fs       : fréquence d'échantillonnage
        bande    : [f_basse, f_haute] bande utile en Hz

    Retourne :
        DataFrame avec SNR_brut, SNR_filt, SNR_gain (dB) par canal
    """
    f_basse, f_haute = bande
    resultats = []
    for col in df_brut.columns:
        freqs, psd_b = _psd(df_brut[col].values,   fs)
        freqs, psd_f = _psd(df_filtre[col].values, fs)

        P_band_b = _puissance_bande(freqs, psd_b, f_basse, f_haute)
        P_hors_b = (_puissance_bande(freqs, psd_b, 0, f_basse) +
                    _puissance_bande(freqs, psd_b, f_haute, fs / 2))

        P_band_f = _puissance_bande(freqs, psd_f, f_basse, f_haute)
        P_hors_f = (_puissance_bande(freqs, psd_f, 0, f_basse) +
                    _puissance_bande(freqs, psd_f, f_haute, fs / 2))

        snr_b = round(10 * np.log10(P_band_b / P_hors_b), 2) if P_hors_b > 0 else 0.0
        snr_f = round(10 * np.log10(P_band_f / P_hors_f), 2) if P_hors_f > 0 else 0.0

        resultats.append({
            "canal"        : col,
            "SNR_brut (dB)": snr_b,
            "SNR_filt (dB)": snr_f,
            "SNR_gain (dB)": round(snr_f - snr_b, 2),
        })
    return pd.DataFrame(resultats).set_index("canal")


def calculer_NCC(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                 max_lag: int = None) -> pd.Series:
    """
    NCC — Normalized Cross-Correlation avec recherche du meilleur décalage.

    Au lieu de comparer les signaux sample-à-sample (sensible au déphasage
    introduit par un filtre causal), on calcule la cross-corrélation complète
    et on prend le maximum absolu sur une fenêtre de ±max_lag échantillons.

    Cela rend la métrique insensible aux déphasages constants (groupe delay
    d'un filtre IIR causal) tout en restant stricte sur la forme du signal.

    Seuil recommandé : NCC > 0.85 (forme bien préservée)

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré
        max_lag  : décalage maximal autorisé en échantillons (défaut : 10 % de
                   la longueur du signal). Limiter évite de matcher des portions
                   non comparables en cas de dérive lente.

    Retourne :
        Series avec NCC par canal (valeur entre -1 et 1)
    """
    resultats = {}
    n = len(df_brut)

    if max_lag is None:
        max_lag = max(1, n // 10)  

    for col in df_brut.columns:
        b = df_brut[col].values.astype(float)
        f = df_filtre[col].values.astype(float)

        b_c = b - np.mean(b)
        f_c = f - np.mean(f)

        norme = np.linalg.norm(b_c) * np.linalg.norm(f_c)
        if norme == 0:
            resultats[col] = 0.0
            continue

        # Cross-corrélation normalisée complète (longueur 2n-1)
        xcorr = np.correlate(b_c, f_c, mode="full") / norme

        # Indice du lag=0 dans le tableau full
        centre = n - 1

        # Fenêtre ±max_lag autour du centre
        debut  = max(0, centre - max_lag)
        fin    = min(len(xcorr), centre + max_lag + 1)

        resultats[col] = round(float(np.max(xcorr[debut:fin])), 4)

    return pd.Series(resultats, name="NCC")


def calculer_puissance_bande(df_filtre: pd.DataFrame,
                              fs: float, bande: list) -> pd.Series:
    """
    Puissance relative dans la bande utile après filtrage.
    Mesure quel % de l'énergie totale du signal filtré est dans la bande [f_basse, f_haute].

    Seuil recommandé : Pband > 80%

    Paramètres :
        df_filtre: signal filtré
        fs       : fréquence d'échantillonnage
        bande    : [f_basse, f_haute] bande utile en Hz

    Retourne :
        Series avec Pband (%) par canal
    """
    f_basse, f_haute = bande
    resultats = {}
    for col in df_filtre.columns:
        freqs, psd = _psd(df_filtre[col].values, fs)
        P_band  = _puissance_bande(freqs, psd, f_basse, f_haute)
        P_total = _puissance_bande(freqs, psd, freqs[1], fs / 2)
        resultats[col] = round(P_band / P_total * 100, 2) if P_total > 0 else 0.0
    return pd.Series(resultats, name="Pband (%)")


def calculer_RMSE(df_brut: pd.DataFrame, df_filtre: pd.DataFrame) -> pd.Series:
    """
    RMSE — Root Mean Square Error entre signal brut centré et signal filtré centré.
    Mesure l'erreur de reconstruction (différence résiduelle entre les deux).

    Plus le RMSE est faible, plus le signal filtré est proche du brut centré.
    Attention : un RMSE élevé n'est pas forcément mauvais si le bruit est fort.

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré

    Retourne :
        Series avec RMSE par canal
    """
    resultats = {}
    for col in df_brut.columns:
        b = df_brut[col].values.astype(float)
        f = df_filtre[col].values.astype(float)
        b_c = b - np.mean(b)
        f_c = f - np.mean(f)
        resultats[col] = round(np.sqrt(np.mean((b_c - f_c) ** 2)), 4)
    return pd.Series(resultats, name="RMSE")


# ==============================================================================
# FONCTION GLOBALE — appelle toutes les métriques
# ==============================================================================

def evaluer_filtre(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                   fs: float, bande: list, plot: bool = True) -> pd.DataFrame:
    """
    Calcule toutes les métriques d'évaluation du filtrage.

    Paramètres :
        df_brut  : signal brut
        df_filtre: signal filtré
        fs       : fréquence d'échantillonnage
        bande    : [f_basse, f_haute] bande utile en Hz
        plot     : afficher le résumé graphique

    Retourne :
        DataFrame avec toutes les métriques par canal
    """
    f_basse, f_haute = bande

    arr_hf  = calculer_ARR_HF(df_brut, df_filtre, fs, f_haute)
    arr_bf  = calculer_ARR_BF(df_brut, df_filtre, fs, f_basse)
    snr     = calculer_SNR(df_brut, df_filtre, fs, bande)
    ncc     = calculer_NCC(df_brut, df_filtre)
    pband   = calculer_puissance_bande(df_filtre, fs, bande)
    rmse    = calculer_RMSE(df_brut, df_filtre)

    df_res = pd.concat([arr_hf, arr_bf, snr, ncc, pband, rmse], axis=1)

    print("\n" + "=" * 70)
    print(f"  ÉVALUATION — Bande [{f_basse}–{f_haute}] Hz | fs={fs} Hz")
    print("=" * 70)
    print(df_res.to_string())
    print("\nSeuils recommandés :")
    print("  ARR_HF > 90%  | ARR_BF > 90%  | SNR_gain > 0 dB")
    print("  NCC > 0.85    | Pband > 80%   | RMSE : plus petit = mieux")
    print("=" * 70)

    if plot:
        _plot_metriques(df_res, df_brut, df_filtre, fs, bande)

    return df_res


def _plot_metriques(df_res, df_brut, df_filtre, fs, bande):
    """Affiche un résumé visuel des métriques par canal."""
    canaux  = df_res.index.tolist()
    n       = len(canaux)
    f_basse, f_haute = bande

    fig, axes = plt.subplots(n, 2, figsize=(14, 3.5 * n))
    if n == 1:
        axes = np.array([axes])
    fig.suptitle(f"Évaluation filtrage — bande [{f_basse}–{f_haute}] Hz",
                 fontsize=13, fontweight="bold")

    seuils = {"ARR_HF (%)": 90, "ARR_BF (%)": 90, "SNR_gain (dB)": 0,
              "NCC": 0.85, "Pband (%)": 80}

    for i, col in enumerate(canaux):
        # PSD
        freqs, psd_b = _psd(df_brut[col].values,   fs)
        freqs, psd_f = _psd(df_filtre[col].values, fs)
        axes[i, 0].semilogy(freqs, psd_b, color="steelblue", alpha=0.6, lw=0.9, label="Brut")
        axes[i, 0].semilogy(freqs, psd_f, color="tomato",    alpha=0.9, lw=1.0, label="Filtré")
        axes[i, 0].axvspan(f_basse, f_haute, alpha=0.1, color="green")
        axes[i, 0].axvline(f_basse, color="green", ls="--", lw=0.8)
        axes[i, 0].axvline(f_haute, color="green", ls="--", lw=0.8)
        axes[i, 0].set_ylabel(col, fontsize=9)
        axes[i, 0].legend(fontsize=8)
        axes[i, 0].grid(True, alpha=0.3)
        if i == 0:
            axes[i, 0].set_title("PSD — Brut vs Filtré", fontsize=10)
        if i == n - 1:
            axes[i, 0].set_xlabel("Fréquence (Hz)", fontsize=9)

        # Barres métriques
        noms  = list(seuils.keys())
        vals  = [df_res.loc[col, k] for k in noms]
        cols  = ["seagreen" if v >= s else "tomato"
                 for v, s in zip(vals, seuils.values())]
        bars  = axes[i, 1].barh(noms, vals, color=cols, alpha=0.8)
        for bar, val in zip(bars, vals):
            axes[i, 1].text(bar.get_width() + 0.3,
                            bar.get_y() + bar.get_height() / 2,
                            f"{val:.2f}", va="center", fontsize=8)
        axes[i, 1].axvline(0, color="black", lw=0.8)
        axes[i, 1].grid(True, alpha=0.3, axis="x")
        if i == 0:
            axes[i, 1].set_title("Métriques (vert=OK, rouge=à vérifier)", fontsize=10)

    plt.tight_layout()
    plt.show()


