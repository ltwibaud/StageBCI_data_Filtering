import numpy as np
import pandas as pd
import scipy.signal as signal
import matplotlib.pyplot as plt
from pathlib import Path


def lire_fichier(chemin: str):
    """
    Retourne (df, metadata) où metadata est un dict avec les infos du header #.
    Si le fichier est un .txt classique, metadata est un dict vide.
    """
    ext = Path(chemin).suffix.lower()
    metadata = {}

    if ext == ".csv":
        with open(chemin, "r") as f:
            lignes = f.readlines()

        for ligne in lignes:
            if ligne.startswith("#"):
                contenu = ligne.lstrip("#").strip()
                if ":" in contenu:
                    cle, valeur = contenu.split(":", 1)
                    metadata[cle.strip()] = valeur.strip()
            else:
                break

        n_skip = sum(1 for l in lignes if l.startswith("#"))
        n_eeg     = int(metadata.get("eegchannels",     8))
        n_trigger = int(metadata.get("triggerchannels", 0))
        n_total   = n_eeg + n_trigger

        noms_colonnes = [f"eeg_{i+1}" for i in range(n_eeg)] + \
                        [f"trigger_{i+1}" for i in range(n_trigger)]

        df = pd.read_csv(chemin, skiprows=n_skip, header=None,
                         names=noms_colonnes[:n_total])

    elif ext == ".txt":
        with open(chemin, "r") as f:
            premiere_ligne = f.readline().strip()
        a_entete = any(c.isalpha() for c in premiere_ligne)
        df = pd.read_csv(chemin, sep=r"\s+",
                         header=0 if a_entete else None,
                         engine="python")
        if not a_entete:
            df.columns = [f"canal_{i+1}" for i in range(df.shape[1])]
    else:
        raise ValueError(f"Format '{ext}' non supporté. Utiliser .csv ou .txt")

    df = df.apply(pd.to_numeric, errors="coerce")
    cols_avant = set(df.columns)
    df = df.dropna(axis=1, how="all").dropna()
    ignorées = cols_avant - set(df.columns)
    if ignorées:
        print(f"[WARN] Colonnes ignorées (non numériques) : {ignorées}")

    return df, metadata


def plot_comparaison(df_brut: pd.DataFrame, df_filtre: pd.DataFrame,
                        fs: float, nom_filtre: str, frequences: list):
        """
        Affiche un plot de comparaison signal brut vs filtré pour chaque canal.
        - Colonne gauche  : domaine temporel (axes Y indépendants pour brut et filtré)
        - Colonne droite  : spectre de puissance PSD
        """
        n_canaux = df_brut.shape[1]
        colonnes = df_brut.columns.tolist()
        t = np.arange(len(df_brut)) / fs

        # 3 colonnes : brut | filtré | PSD
        fig, axes = plt.subplots(
            n_canaux, 3,
            figsize=(18, 3 * n_canaux)
        )

        if n_canaux == 1:
            axes = np.array([axes])

        fig.suptitle(
            f"Comparaison signal brut vs filtré — {nom_filtre} {frequences} Hz  (fs={fs} Hz)",
            fontsize=13, fontweight="bold"
        )

        for i, col in enumerate(colonnes):
            ax_brut   = axes[i, 0]   # signal brut
            ax_filtre = axes[i, 1]   # signal filtré
            ax_psd    = axes[i, 2]   # PSD

            # Centrage uniquement pour l'affichage (retire le DC offset)
            # Le DataFrame retourné n'est PAS modifié
            brut_raw = df_brut[col].values
            filtre   = df_filtre[col].values

            # Estimation de la dérive par moyenne glissante (1 seconde de fenêtre)
            # → retire la tendance lente sans toucher aux oscillations utiles
            window        = max(1, int(fs))
            derive_lisse  = (pd.Series(brut_raw)
                            .rolling(window=window, center=True, min_periods=1)
                            .mean()
                            .values)
            brut  = brut_raw - derive_lisse   # brut sans dérive, oscillations conservées
            filtre = filtre - np.mean(filtre) # centrer le filtré pour comparaison

            # ── Signal brut ───────────────────────────────────────────────
            ax_brut.plot(t, brut, color="steelblue", linewidth=0.7)
            ax_brut.set_ylabel(col, fontsize=9)
            ax_brut.grid(True, alpha=0.3)
            ax_brut.yaxis.set_major_formatter(
                plt.FuncFormatter(lambda x, _: f"{x/1000:.1f}k" if abs(x) > 1000 else f"{x:.1f}")
            )
            if i == 0:
                ax_brut.set_title("Signal brut", fontsize=10, color="steelblue")
            if i == n_canaux - 1:
                ax_brut.set_xlabel("Temps (s)", fontsize=9)

            # ── Signal filtré ─────────────────────────────────────────────
            ax_filtre.plot(t, filtre, color="tomato", linewidth=0.7)
            ax_filtre.grid(True, alpha=0.3)
            if i == 0:
                ax_filtre.set_title("Signal filtré", fontsize=10, color="tomato")
            if i == n_canaux - 1:
                ax_filtre.set_xlabel("Temps (s)", fontsize=9)

            # ── PSD ───────────────────────────────────────────────────────
            nperseg = min(256, len(brut))
            f_b, psd_b = signal.welch(brut,   fs=fs, nperseg=nperseg)
            f_f, psd_f = signal.welch(filtre, fs=fs, nperseg=nperseg)

            ax_psd.semilogy(f_b, psd_b, color="steelblue", alpha=0.6, linewidth=0.8, label="Brut")
            ax_psd.semilogy(f_f, psd_f, color="tomato",    alpha=0.9, linewidth=1.0, label="Filtré")
            ax_psd.grid(True, alpha=0.3)
            ax_psd.legend(fontsize=8, loc="upper right")
            ax_psd.set_ylabel("PSD", fontsize=9)
            for fc in frequences:
                ax_psd.axvline(fc, color="black", linestyle="--", linewidth=0.8, alpha=0.6)
            if i == 0:
                ax_psd.set_title("Spectre PSD", fontsize=10)
            if i == n_canaux - 1:
                ax_psd.set_xlabel("Fréquence (Hz)", fontsize=9)

        plt.tight_layout()
        plt.show()


def filtfilt(nom_fichier: str, nom_filtre: str, frequences: list,
             fs: float = 250.0, plot: bool = True) -> pd.DataFrame:
    """
    Applique un filtre Butterworth filtfilt uniquement sur les canaux EEG.
    """
    df_brut, metadata = lire_fichier(nom_fichier)  # ← récupérer metadata

    if "samplingrate" in metadata:
        fs = float(metadata["samplingrate"])
        print(f"[INFO] fs lu depuis le fichier : {fs} Hz")

    if df_brut.empty:
        raise ValueError("Le fichier est vide ou ne contient aucune donnée numérique.")

    if max(frequences) >= fs / 2:
        raise ValueError(f"Fréquence {max(frequences)} Hz >= Nyquist ({fs/2} Hz)")

    # ── Séparation EEG / triggers via métadonnées ─────────────────────────
    n_eeg        = int(metadata.get("eegchannels", len(df_brut.columns)))
    cols_eeg     = list(df_brut.columns[:n_eeg])
    cols_trigger = list(df_brut.columns[n_eeg:])
    print(f"[INFO] {len(cols_eeg)} canaux EEG filtrés, "
          f"{len(cols_trigger)} canaux trigger ignorés.")

    print(f"[INFO] Fichier  : {nom_fichier} | {df_brut.shape[1]} colonnes | {df_brut.shape[0]} lignes")
    print(f"[INFO] Filtre   : {nom_filtre} | Fréquences : {frequences} Hz | fs : {fs} Hz")

    nyquist = fs / 2
    wn = frequences[0] / nyquist if len(frequences) == 1 else [f / nyquist for f in frequences]
    b, a = signal.butter(4, wn, btype=nom_filtre)

    df_filtre = df_brut.copy()   # triggers déjà copiés tels quels

    for col in cols_eeg:         # ← uniquement les canaux EEG
        df_filtre[col] = signal.filtfilt(b, a, df_brut[col].values)

    print(f"[OK] Filtrage terminé sur {len(cols_eeg)} canaux EEG.")

    if plot:
        plot_comparaison(df_brut[cols_eeg], df_filtre[cols_eeg],
                         fs, nom_filtre, frequences)

    # ── Centrage/dérive uniquement sur les canaux EEG ─────────────────────
    df_brut_propre   = df_brut.copy()
    df_filtre_propre = df_filtre.copy()

    for col in cols_eeg:
        brut_raw     = df_brut[col].values
        window       = max(1, int(fs))
        derive_lisse = (pd.Series(brut_raw)
                        .rolling(window=window, center=True, min_periods=1)
                        .mean().values)
        df_brut_propre[col]   = brut_raw - derive_lisse
        df_filtre_propre[col] = df_filtre[col].values - np.mean(df_filtre[col].values)

    # triggers inchangés dans les deux DataFrames
    return df_brut_propre[cols_eeg], df_filtre_propre[cols_eeg]
    # return df_brut, df_filtre
        

