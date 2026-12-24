package example.h12;

/** Production-side code for the synthetic cases (its file name must NOT be treated as a test file by the renderer). */
public final class Engine {
    private Engine() { }

    public static int add(int a, int b) {
        return a + b;
    }

    public static void deepFail(int levels) {
        if (levels <= 0) throw new IllegalStateException("bottom of the production recursion");
        deepFail(levels - 1);
    }
}
