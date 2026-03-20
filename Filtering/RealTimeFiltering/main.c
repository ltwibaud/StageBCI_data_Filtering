#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <direct.h>
#define MKDIR(dir) _mkdir(dir)
#else
#include <sys/stat.h>
#define MKDIR(dir) mkdir(dir, 0777)
#endif

#include "filter_func.h"
#include "filter_coeffs.h"

#define MAX_CHANNELS 8
#define BLOCK_SIZE MAX_VALUES
#define OVERLAP PADLEN
#define STEP (BLOCK_SIZE - OVERLAP)

int main()
{
    double buffer[MAX_CHANNELS][BLOCK_SIZE];
    double sample[MAX_CHANNELS];
    int idx = 0;
    int block_count = 0;

    // créer dossier output
    MKDIR("output");

    printf("Streaming started...\n");

    while (1)
    {
        // lire un sample par canal
        for (int ch = 0; ch < MAX_CHANNELS; ch++)
        {
            if (scanf("%lf", &sample[ch]) != 1)
            {
                printf("End of stream\n");
                return 0;
            }
        }

        // ajouter le sample au buffer
        for (int ch = 0; ch < MAX_CHANNELS; ch++)
            buffer[ch][idx] = sample[ch];
        idx++;

        // si le bloc est plein
        if (idx == BLOCK_SIZE)
        {
            char raw_filename[256];
            char filt_filename[256];

            // nommer fichiers avec numéro de bloc
            snprintf(raw_filename, sizeof(raw_filename), "output/raw_output_%d.txt", block_count);
            snprintf(filt_filename, sizeof(filt_filename), "output/filtered_output_%d.txt", block_count);

            // --- écrire le bloc brut ---
            FILE *raw_file = fopen(raw_filename, "w");
            if (!raw_file)
            {
                perror("Erreur ouverture fichier raw");
                return 1;
            }

            for (int i = 0; i < BLOCK_SIZE; i++)
            {
                for (int ch = 0; ch < MAX_CHANNELS; ch++)
                    fprintf(raw_file, "%.6f ", buffer[ch][i]);
                fprintf(raw_file, "\n");
            }
            fclose(raw_file);

            // --- filtrer le bloc ---
            for (int ch = 0; ch < MAX_CHANNELS; ch++)
                apply_filtfilt(buffer[ch], BLOCK_SIZE);

            // --- écrire le bloc filtré ---
            FILE *filt_file = fopen(filt_filename, "w");
            if (!filt_file)
            {
                perror("Erreur ouverture fichier filtered");
                return 1;
            }

            for (int i = 0; i < BLOCK_SIZE; i++)
            {
                for (int ch = 0; ch < MAX_CHANNELS; ch++)
                    fprintf(filt_file, "%.6f ", buffer[ch][i]);
                fprintf(filt_file, "\n");
            }
            fclose(filt_file);

            printf("Bloc %d traité : raw + filtered écrits\n", block_count);
            block_count++;

            // --- décaler le buffer pour garder l'overlap ---
            for (int ch = 0; ch < MAX_CHANNELS; ch++)
                memmove(buffer[ch], &buffer[ch][STEP], OVERLAP * sizeof(double));
            idx = OVERLAP;
        }
    }

    return 0;
}