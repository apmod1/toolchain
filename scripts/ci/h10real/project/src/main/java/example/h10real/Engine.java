package example.h10real;

/** Production file: its frames are not test-file frames, so they are counted as omitted. */
public final class Engine {
    private Engine() {}

    public static int run(int depth, String msg) {
        if (depth == 0) throw new IllegalStateException(msg);
        return run(depth - 1, msg) + 1;
    }

    public static void callBack(Runnable r) {
        r.run();
    }
}
