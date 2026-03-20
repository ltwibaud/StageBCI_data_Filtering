def csv_to_eeg_txt(input_file, output_file):
    eeg_channels = None

    # Lire le nombre de canaux EEG depuis le header
    with open(input_file, "r") as f:
        for line in f:
            line = line.strip()
            if line.lower().startswith("#eegchannels"):
                eeg_channels = int(line.split(":")[1].strip())
                break

    if eeg_channels is None:
        raise ValueError("Impossible de trouver #eegchannels dans le header")

    print(f"[INFO] EEG channels détectés : {eeg_channels}")

    # Extraire uniquement les colonnes EEG
    with open(input_file, "r") as f_in, open(output_file, "w") as f_out:
        for line in f_in:
            line = line.strip()

            # Ignorer les lignes vides et le header
            if not line or line.startswith("#"):
                continue

            values = line.split(",")
            eeg_values = values[:eeg_channels]
            f_out.write(" ".join(eeg_values) + "\n")

    print(f"[OK] Fichier sauvegardé : {output_file}")

import pandas as pd
def clean_csv(input_file, output_file):
    """Nettoie un fichier CSV en supprimant les lignes vides et les lignes de header, puis sauvegarde le résultat dans un nouveau fichier."""
    df = pd.read_csv(input_file, comment='#', on_bad_lines='skip').dropna(how="all")
    df.to_csv(output_file, index=False)

file_name="test_data_cb_STM32"
csv_to_eeg_txt(f"output/{file_name}.csv", f"output/{file_name}.txt")