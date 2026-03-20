# Compiler
CC = gcc

# Flags de compilation
CFLAGS = -Wall -Wextra -O2

# fichiers sources
SRC = $(wildcard *.c)

# fichiers objets
OBJ = $(SRC:.c=.o)

# nom de l'exécutable
TARGET = program

# règle principale
all: $(TARGET)

$(TARGET): $(OBJ)
	$(CC) $(CFLAGS) -o $(TARGET) $(OBJ)

# compilation des .c en .o
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@

# nettoyage
clean:
	rm -f $(OBJ) $(TARGET)