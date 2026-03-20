from scipyFilter.handMadeFilter import appliquer_filtre
from evaluation.evaluaion import evaluer_filtre
from scipy.signal import butter, filtfilt
from scipyFilter.scipyFilter import filtfilt
from pathlib import Path
import numpy as np

folder="data" # [S01-S10]
trial_number="dataset" # [1-23]
filter_name = "bandpass" # "low", "high", "bandpass", "bandstop"
freqeunces = [1.5, 20] # [f] ou [f_basse, f_haute] en Hz
fitrer_type = "IIR" # "IIR" ou "FIR"
data_git=f"input/{folder}/trial_{trial_number}.txt"
data_from_michele_dataset=f"input/test_data_cb.csv"

data_path=r"C:\Users\33669\OneDrive\Bureau\StageBCI\TinyBCI\data\exp_22\test_data_cb.csv"


def save_filtered_data(df_filtre, name, source_path: str = None):
    """
    Sauvegarde les données filtrées.
    - Colonnes EEG : viennent de df_filtre (filtrées)
    - Colonnes trigger : relues depuis source_path (colonnes après n_eeg)
    - Si .csv → sauvegarde en .csv avec header #
    - Sinon → sauvegarde en .txt
    """
    import pandas as pd
    source_path = source_path or ""
    ext = Path(source_path).suffix.lower()

    if ext == ".csv":
        # ── Lire les métadonnées ──────────────────────────────────────────
        header_lines = []
        metadata     = {}
        with open(source_path, "r") as f:
            for ligne in f:
                if ligne.startswith("#"):
                    header_lines.append(ligne.rstrip("\n"))
                    contenu = ligne.lstrip("#").strip()
                    if ":" in contenu:
                        cle, valeur = contenu.split(":", 1)
                        metadata[cle.strip()] = valeur.strip()
                else:
                    break

        # ── Relire uniquement les colonnes trigger depuis le fichier source ─
        n_eeg     = int(metadata.get("eegchannels",     len(df_filtre.columns)))
        n_trigger = int(metadata.get("triggerchannels", 0))
        n_skip    = len(header_lines)

        if n_trigger > 0:
            cols_trigger = [f"trigger_{i+1}" for i in range(n_trigger)]
            df_triggers  = pd.read_csv(
                source_path,
                skiprows=n_skip,
                header=None,
                usecols=list(range(n_eeg, n_eeg + n_trigger)),  # ← colonnes après les EEG
                names=cols_trigger
            ).reset_index(drop=True)
            n_rows = len(df_filtre)
            df_triggers = df_triggers.iloc[:n_rows].reset_index(drop=True)
        else:
            df_triggers = pd.DataFrame()

        # ── Concaténer EEG filtré + triggers originaux ────────────────────
        df_final = pd.concat(
            [df_filtre.reset_index(drop=True), df_triggers],
            axis=1
        )

        filename = f"output/filtered_output_from_{name}.csv"
        with open(filename, "w") as f:
            for h in header_lines:
                f.write(h + "\n")
            for _, row in df_final.iterrows():
                line = ",".join(f"{value:.6f}" for value in row)
                f.write(line + "\n")

    else:
        filename = f"output/filtered_output_from_{name}.txt"
        with open(filename, "w") as f:
            for _, row in df_filtre.iterrows():
                line = " ".join(f"{value:.6f}" for value in row)
                f.write(line + "\n")

    print(f"Sauvegardé : {filename}")
if __name__ == "__main__":
   df_brut, df_filtre = appliquer_filtre(data_from_michele_dataset, filter_name, freqeunces, fs=250, plot=True, type_filtre=fitrer_type)
   save_filtered_data(df_filtre, f"{folder}_{trial_number}", data_from_michele_dataset)
   df_brut_filtfilt, df_filtre_filtfilt = filtfilt(data_from_michele_dataset, filter_name, freqeunces, fs=250, plot=False)
   save_filtered_data(df_filtre_filtfilt, f"{folder}_{trial_number}_filtfilt", data_from_michele_dataset)


   evaluer_filtre(df_brut, df_filtre,250, [1,20])
   evaluer_filtre(df_brut_filtfilt, df_filtre_filtfilt,250, [1,20])