# O3 test-JVM launcher. "make" builds build/ck-testjvm with the same flags as the installed binary.
# Installing is a separate, root, owner-run step (README.md).
CC      = gcc
CFLAGS  = -O2 -Wall -Wextra
LDFLAGS = -static
BIN     = build/ck-testjvm

all: $(BIN)

$(BIN): src/ck_testjvm.c include/ck_grants.h
	@mkdir -p build
	$(CC) $(CFLAGS) -Iinclude $(LDFLAGS) -o $@ src/ck_testjvm.c

clean:
	rm -rf build

.PHONY: all clean
