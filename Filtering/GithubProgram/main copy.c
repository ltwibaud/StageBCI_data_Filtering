// main.c
#include <stdio.h>
#include <stdlib.h>
#include "filter_func.h"
#include "filter_coeffs.h"

#define MAX_CHANNELS 8  // nombre de colonnes dans ton fichier
#define MAX_SAMPLES MAX_VALUES  // doit correspondre à filter_func.c

int main(int argc, char* argv[]) {
    if (argc != 3) {
        printf("Usage: %s input.txt output.txt\n", argv[0]);
        return 1;
    }

    const char* input_file = argv[1];
    const char* output_file = argv[2];

    FILE* fin = fopen(input_file, "r");
    if (!fin) {
        perror("Erreur ouverture fichier entrée");
        return 1;
    }

    // Lecture du fichier dans un tableau [canal][échantillon]
    double data[MAX_CHANNELS][MAX_SAMPLES];
    int n_samples = 0;
    while (!feof(fin) && n_samples < MAX_SAMPLES) {
        int scanned = 0;
        for (int ch = 0; ch < MAX_CHANNELS; ch++) {
            if (fscanf(fin, "%lf", &data[ch][n_samples]) != 1) {
                break;
            }
            scanned++;
        }
        if (scanned == MAX_CHANNELS) {
            n_samples++;
        } else {
            break;
        }
    }
    fclose(fin);
    printf("Lecture terminée : %d échantillons lus\n", n_samples);

    // Appliquer le filtre sur chaque canal
    for (int ch = 0; ch < MAX_CHANNELS; ch++) {
        apply_filtfilt(data[ch], n_samples);
    }

    // Écrire le résultat dans le fichier de sortie
    FILE* fout = fopen(output_file, "w");
    if (!fout) {
        perror("Erreur ouverture fichier sortie");
        return 1;
    }

    for (int i = 0; i < n_samples; i++) {
        for (int ch = 0; ch < MAX_CHANNELS; ch++) {
            fprintf(fout, "%.6f", data[ch][i]);
            if (ch < MAX_CHANNELS - 1) fprintf(fout, " ");
        }
        fprintf(fout, "\n");
    }
    fclose(fout);

    printf("Filtrage terminé. Fichier de sortie : %s\n", output_file);
    return 0;
}