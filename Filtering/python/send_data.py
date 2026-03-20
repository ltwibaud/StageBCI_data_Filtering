    # import serial
    # import time

    # PORT = "COM3"
    # BAUDRATE = 115200

    # def send_samples(filename, n_samples):
    #     try:
    #         ser = serial.Serial(PORT, BAUDRATE, timeout=5)
    #         ser.setDTR(False)
    #         time.sleep(0.1)
    #         ser.setDTR(True)
    #         time.sleep(2)
    #         ser.reset_input_buffer()
    #     except Exception as e:
    #         print(f"Erreur ouverture port {PORT}: {e}")
    #         return

    #     try:
    #         print("Attente STM32...")
    #         while True:
    #             line = ser.readline().decode("utf-8", errors="replace").strip()
    #             if line:
    #                 print(f"Init : {line}")
    #             if "ready" in line.lower():
    #                 break
    #         print("STM32 prêt, début envoi.")

    #         with open(filename, "r") as f:
    #             for i in range(n_samples):
    #                 data_line = f.readline()
    #                 if not data_line:
    #                     break

    #                 ser.write(b'S')
    #                 ser.write(data_line.encode("utf-8"))
    #                 print(f"Envoi : {data_line.strip()}")

    #                 # Attendre K (confirmation) ou BUFFER_FULL
    #                 while True:
    #                     resp = ser.readline().decode("utf-8", errors="replace").strip()
    #                     if resp == "K":
    #                         break
    #                     if resp.startswith("BUFFER_FULL"):
    #                         while True:
    #                             r = ser.readline().decode("utf-8", errors="replace").strip()
    #                             if r:
    #                                 print(f"Reçu : {r}")
    #                             if r.startswith("BUFFER_SENT"):
    #                                 break
    #                         break

    #         # Attendre fin du dernier buffer
    #         print("Attente fin transmission...")
    #         while True:
    #             r = ser.readline().decode("utf-8", errors="replace").strip()
    #             if r:
    #                 print(f"Reçu (fin) : {r}")
    #             if r.startswith("BUFFER_SENT") or not r:
    #                 break

    #     finally:
    #         time.sleep(0.5)
    #         ser.close()
    #         print("Transmission terminée.")

    # send_samples("input/data.txt", 700)




'''Code Pour envoyer un sample de données à la STM32 via le port série.'''
# import serial
# import time

# PORT = "COM3"
# BAUDRATE = 115200

# def echo_samples(filename, n_samples):
#     try:
#         ser = serial.Serial(PORT, BAUDRATE, timeout=5)
#         ser.dtr = False
#         time.sleep(2)
#         ser.reset_input_buffer()
#     except Exception as e:
#         print(f"Erreur ouverture port {PORT}: {e}")
#         return

#     try:
#         print("STM32 prêt, début envoi.")

#         with open(filename, "r") as f:
#             for i in range(n_samples):
#                 data_line = f.readline()
#                 if not data_line:
#                     break

#                 ser.write(b'S')
#                 ser.write(data_line.encode("utf-8"))
#                 print(f"Envoi {i+1} : {data_line.strip()}")

#                 resp = ser.readline().decode("utf-8", errors="replace").strip()
#                 print(f"Reçu {i+1} : {resp}")

#     finally:
#         time.sleep(0.5)
#         ser.close()
#         print("Transmission terminée.")

# send_samples("input/data.txt", 700)
import serial
import time
import os

PORT = "COM3"
BAUDRATE = 115200
folder = "S02"       # [S01-S10]
trial_number = "2"   # [1-23]

# ============================================================
#  OPTIONS GLOBALES
# ============================================================
ENABLE_TIMING_FILTER    = False
ENABLE_TIMING_TOTAL     = False
ENABLE_TIMING_RECEPTION = False
ENABLE_SAVE_BUFFER      = True
FULL_LOG                = False

# Préfixes des lignes de debug/timing à ignorer lors de la réception des données
DEBUG_PREFIXES = ("FILTER_TIME:", "TOTAL_TIME:", "LED", "TIME:", "DBG", "INFO")
# ============================================================

os.makedirs("output", exist_ok=True)


# ============================================================
#  SAVE BUFFER (AVEC RECONSTRUCTION CSV)
# ============================================================
def save_buffer(lines, block_count, triggers, start_index):
    filename = f"output/filtered_C_output_{block_count}_{folder}_{trial_number}.txt"

    with open(filename, "w") as f:
        for i, line in enumerate(lines):
            # Cas TXT → comportement normal
            if triggers is None:
                f.write(line + "\n")
                continue

            # Cas CSV → EEG filtré + triggers originaux
            eeg_filtered = line.split(",")
            trig = triggers[start_index + i]
            combined = eeg_filtered + trig
            f.write(",".join(combined) + "\n")

    print(f"Buffer {block_count} sauvegardé : {filename}")


# ============================================================
#  TIMING
# ============================================================
def time_reception(t_start_reception):
    if not ENABLE_TIMING_RECEPTION:
        return
    elapsed_us = (time.time() - t_start_reception) * 1_000_000
    elapsed_ms = elapsed_us / 1000.0
    print(f"  [TIMING] Temps réception Python : {elapsed_us:.0f} µs ({elapsed_ms:.3f} ms)")


# ============================================================
#  LECTURE FICHIER (TXT / CSV)
# ============================================================
def read_data(filename):
    if filename.endswith(".txt"):
        with open(filename, "r") as f:
            data = [line.strip() for line in f if line.strip()]
        return data, None, None, None

    elif filename.endswith(".csv"):
        data = []
        triggers = []
        header = []
        eeg_channels = None

        with open(filename, "r") as f:
            for line in f:
                line = line.strip()
                if line.startswith("#"):
                    header.append(line)
                    if "eegchannels" in line.lower():
                        eeg_channels = int(line.split(":")[1].strip())
                        print(f"[INFO] EEG channels détectés : {eeg_channels}")
                    continue

                values = line.split(",")
                if eeg_channels is not None:
                    eeg  = values[:eeg_channels]
                    trig = values[eeg_channels:]
                else:
                    eeg  = values
                    trig = []

                data.append(" ".join(eeg))
                triggers.append(trig)

        return data, triggers, eeg_channels, header

    else:
        raise ValueError("Format non supporté (.txt ou .csv uniquement)")


# ============================================================
#  RECONSTRUCTION CSV FINAL
# ============================================================
def save_final_csv(header, eeg_data, triggers, eeg_channels):
    filename = f"output/final_{folder}_{trial_number}.csv"

    with open(filename, "w") as f:
        for h in header:
            f.write(h + "\n")
        for i in range(len(eeg_data)):
            eeg      = eeg_data[i].split()
            trig     = triggers[i]
            combined = eeg + trig
            f.write(",".join(combined) + "\n")

    print(f"\n✅ CSV final reconstruit : {filename}")


# ============================================================
#  HELPERS — traitement des lignes reçues du STM32
# ============================================================
def is_debug_line(line: str) -> bool:
    """Retourne True si la ligne est un message de debug/timing à ignorer."""
    return any(line.startswith(p) for p in DEBUG_PREFIXES)


def handle_timing_line(line: str, filter_times: list, total_times: list):
    """Parse et enregistre les lignes de timing si les options sont activées."""
    if line.startswith("FILTER_TIME:") and ENABLE_TIMING_FILTER:
        val_us = int(line.split(":")[1].replace("us", "").strip())
        filter_times.append(val_us)
        print(f"  [TIMING] Temps filtrage : {val_us} µs ({val_us/1000:.3f} ms)")

    elif line.startswith("TOTAL_TIME:") and ENABLE_TIMING_TOTAL:
        val_us = int(line.split(":")[1].replace("us", "").strip())
        total_times.append(val_us)
        print(f"  [TIMING] Temps total C : {val_us} µs ({val_us/1000:.3f} ms)")


def wait_for_token(ser, token: str):
    """Lit les lignes série jusqu'à recevoir le token attendu."""
    while True:
        line = ser.readline().decode("utf-8", errors="replace").strip()
        if line == token:
            return


# ============================================================
#  RÉCEPTION D'UN BLOC BUFFER_FULL
# ============================================================
def receive_buffer_block(ser, filter_times, total_times, recep_times) -> list:
    """
    Lit toutes les lignes du STM32 jusqu'à BUFFER_SENT.
    - Enregistre les timings si activés
    - Ignore les lignes de debug
    - Retourne uniquement les lignes de données EEG
    """
    buffer_lines      = []
    t_start_reception = time.time()

    while True:
        r = ser.readline().decode("utf-8", errors="replace").strip()

        if r == "BUFFER_SENT":
            recep_us = (time.time() - t_start_reception) * 1_000_000
            recep_times.append(recep_us)
            time_reception(t_start_reception)
            break

        elif is_debug_line(r):
            handle_timing_line(r, filter_times, total_times)
            if FULL_LOG:
                print(f"  [DEBUG] {r}")

        elif r:
            buffer_lines.append(r)
            if FULL_LOG:
                print(f"  [DATA] {r}")

    return buffer_lines


# ============================================================
#  ENVOI SERIAL
# ============================================================
def send_samples(filename, n_samples):

    # ── Ouverture du port série ───────────────────────────────────────────
    try:
        ser = serial.Serial(PORT, BAUDRATE, timeout=5)
        ser.dtr = False
        time.sleep(2)
        ser.reset_input_buffer()
    except Exception as e:
        print(f"Erreur ouverture port {PORT}: {e}")
        return

    # ── Initialisation des variables ──────────────────────────────────────
    block_count      = 0
    global_index     = 0
    filter_times     = []
    total_times      = []
    recep_times      = []
    all_filtered_eeg = []
    triggers         = None
    header           = None
    eeg_channels     = None

    try:
        start_time = time.time()
        print(f"STM32 prêt, début envoi. Fichier : {filename}")

        data, triggers, eeg_channels, header = read_data(filename)

        for i in range(min(n_samples, len(data))):
            data_line = data[i]
            if not data_line:
                continue

            # ── Envoi d'un sample ─────────────────────────────────────────
            ser.write(b'S')
            ser.write((data_line + "\n").encode("utf-8"))

            if FULL_LOG:
                print(f"  [SEND] Sample {i+1} : {data_line}")

            # ── Attente de la réponse du STM32 ────────────────────────────
            while True:
                resp = ser.readline().decode("utf-8", errors="replace").strip()

                if resp == "K":
                    break

                elif resp == "BUFFER_FULL":
                    print(f"\n--- BUFFER_FULL (bloc {block_count + 1}) ---")

                    buffer_lines = receive_buffer_block(
                        ser, filter_times, total_times, recep_times
                    )

                    all_filtered_eeg.extend(buffer_lines)

                    if ENABLE_SAVE_BUFFER and triggers is None:
                        save_buffer(buffer_lines, block_count, triggers, global_index)

                    block_count  += 1
                    global_index += len(buffer_lines)

                    wait_for_token(ser, "K")
                    break

    finally:
        total_python_time = time.time() - start_time

        print(f"\n{'='*55}")
        print(f"  Blocs traités        : {block_count}")
        print(f"  Temps total Python   : {total_python_time:.2f} s")

        if triggers is not None:
            save_final_csv(header, all_filtered_eeg, triggers, eeg_channels)

        if filter_times:
            avg = sum(filter_times) / len(filter_times)
            print(f"  Filtrage moyen       : {avg:.0f} µs ({avg/1000:.3f} ms)")

        if total_times:
            avg = sum(total_times) / len(total_times)
            print(f"  Total C moyen        : {avg:.0f} µs ({avg/1000:.3f} ms)")

        if recep_times:
            avg = sum(recep_times) / len(recep_times)
            print(f"  Réception moyenne    : {avg:.0f} µs ({avg/1000:.3f} ms)")

        print(f"{'='*55}")

        time.sleep(0.5)
        ser.close()
        print("Transmission terminée.")


# ============================================================
#  RUN
# ============================================================
send_samples("input/test_data_cb.csv", 128000)




# send_samples("input/data.txt", 2000)