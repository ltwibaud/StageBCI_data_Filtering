import numpy as np
import matplotlib.pyplot as plt
import pandas as pd





def plot_eeg_signal(file):
    """
    Affiche les signaux EEG d'un fichier donné.
    
    Parameters:
        file (str): chemin du fichier contenant les données EEG
    """
    if not os.path.isfile(file):
        print(f"Fichier introuvable : {file}")
        return
    if  file.endswith('.txt'):
        data = np.loadtxt(file)
    if file.endswith('.csv'):
        data = pd.read_csv(file, header=None).values
    n_samples, n_channels = data.shape

    if n_channels != 8:
        raise ValueError("Le signal n'a pas 8 canaux !")

    for ch in range(n_channels):
        plt.figure(figsize=(10,4))
        plt.plot(data[:, ch], label=f"Canal {ch+1}")
        plt.title(f"Signal EEG - Canal {ch+1}")
        plt.xlabel("Échantillon")
        plt.ylabel("Amplitude")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()

    plt.show()

def plot_eeg_signals(file_1, file_2):
    """
    Affiche les signaux EEG bruts et filtrés pour 8 canaux.
    
    Parameters:
        file_1 (str): fichier du signal brut
        file_2 (str): fichier du signal filtré
    """
    # Charger les fichiers
    raw_data = np.loadtxt(file_1)
    filtered_data = np.loadtxt(file_2)

    if raw_data.shape != filtered_data.shape:
        raise ValueError("Les fichiers n'ont pas la même taille !")

    n_samples, n_channels = raw_data.shape

    if n_channels != 8:
        raise ValueError("Le signal n'a pas 8 canaux !")

    for ch in range(n_channels):
        plt.figure(figsize=(10,4))
        plt.plot(raw_data[:, ch], label="Brut", color="blue", alpha=0.7)
        plt.plot(filtered_data[:, ch], label="Filtré", color="red", alpha=0.7)
        plt.title(f"Canal {ch+1}")
        plt.xlabel("Échantillon")
        plt.ylabel("Amplitude")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()

    plt.show()

import numpy as np
import matplotlib.pyplot as plt
import os

def analyze_sample(folder: str, num: int):
    """
    Analyse un sample/bloc donné : signal brut, filtré et dérive.

    Args:
        folder (str): dossier contenant raw_ et filtered_ files
        num (int): numéro du sample/bloc
    """
    file_raw = os.path.join(folder, f"raw_output_{num}.txt")
    file_filtered = os.path.join(folder, f"filtered_output_{num}.txt")

    if not os.path.isfile(file_raw):
        print(f"Fichier raw introuvable : {file_raw}")
        return
    if not os.path.isfile(file_filtered):
        print(f"Fichier filtré introuvable : {file_filtered}")
        return

    raw_data = np.loadtxt(file_raw)
    filtered_data = np.loadtxt(file_filtered)

    if raw_data.ndim == 1:
        raw_data = raw_data[:, np.newaxis]
        filtered_data = filtered_data[:, np.newaxis]

    n_channels = raw_data.shape[1]

    # Fonction de normalisation [-1,1]
    def normalize(x):
        if np.max(x) - np.min(x) == 0:
            return np.zeros_like(x)
        return 2 * (x - np.min(x)) / (np.max(x) - np.min(x)) - 1

    for ch in range(n_channels):
        raw = raw_data[:, ch]
        filtered = filtered_data[:, ch]
        drift = raw - filtered

        # Normalisation pour affichage graphique
        raw_norm = normalize(raw)
        filtered_norm = normalize(filtered)
        drift_norm = normalize(drift)

        # --- PRINT INFO NUMÉRIQUE ---
        print(f"\n--- Canal {ch+1} - Sample {num} ---")
        print(f"Raw signal : min={raw.min():.6f}, max={raw.max():.6f}, mean={raw.mean():.6f}")
        print(f"Filtered signal : min={filtered.min():.6f}, max={filtered.max():.6f}, mean={filtered.mean():.6f}")
        print(f"Drift (raw - filtered) : min={drift.min():.6f}, max={drift.max():.6f}, mean={drift.mean():.6f}")

        # --- PLOT ---
        plt.figure(figsize=(10,4))
        plt.plot(raw_norm, label="Signal brut normalisé", color="blue", alpha=0.7)
        plt.plot(filtered_norm, label="Signal filtré", color="red", alpha=0.7)
        plt.plot(drift_norm, label="Dérive normalisée", color="green", alpha=0.7)
        plt.ylim(-1,1)
        plt.title(f"Canal {ch+1} - Comparaison signal (num={num})")
        plt.xlabel("Échantillon")
        plt.ylabel("Amplitude normalisée")
        plt.legend()
        plt.grid(True)
        plt.tight_layout()

    plt.show()

folder="S02"
trial_number="2"
data_path=r"C:\Users\33669\OneDrive\Bureau\StageBCI\TinyBCI\data\test\eeg_data.csv"

# plot_eeg_signals("python/output/filtered_output_0.txt","RealTimeFiltering/output/filtered_output_0.txt")
# plot_eeg_signal(f"input/{folder}/trial_{trial_number}.txt")
# plot_eeg_signal(f"output/filtered_output_from_{folder}_{trial_number}.txt")
# plot_eeg_signal(data_path)
# plot_eeg_signals(f"output/filtered_output_from_{folder}_{trial_number}_filtfilt.txt",f"output/filtered_C_output_0_{folder}_{trial_number}.txt")
plot_eeg_signals("output/eeg_filtered_only.txt","output/filtered_output_from_datda_dataset_filtfilt.txt")

