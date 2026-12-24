package example.h12.budget;

/**
 * Builds a chain of exceptions, each with about 930 frames of its own (below the JVM's 1024 cap, so no node is cut by the JVM). Two different
 * recursive methods alternate, so neighbours share no frames and Java prints every frame of every cause. The listener's budgets are
 * counted in frames (per node at most 1024, per failure 20000, per task 60000: named constants in ck-structured-failures.init.gradle).
 */
final class Chains {
    static final int LEVELS = 900;

    private Chains() { }

    private static void diveA(int levels, Throwable cause, String label) {
        if (levels <= 0) throw new IllegalStateException(label, cause);
        diveA(levels - 1, cause, label);
    }

    private static void diveB(int levels, Throwable cause, String label) {
        if (levels <= 0) throw new IllegalStateException(label, cause);
        diveB(levels - 1, cause, label);
    }

    private static Throwable capture(boolean useA, Throwable cause, String label) {
        try {
            if (useA) diveA(LEVELS, cause, label); else diveB(LEVELS, cause, label);
        } catch (IllegalStateException e) {
            return e;
        }
        return null;
    }

    /** The top exception of a chain of {@code causes} exceptions. */
    static IllegalStateException chain(int causes, String tag) {
        Throwable t = null;
        for (int i = 0; i < causes; i++) t = capture(i % 2 == 0, t, tag + " level " + i);
        return (IllegalStateException) t;
    }
}
