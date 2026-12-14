package example.h12;

import org.junit.Test;

/** More than 300 frames per exception (the listener caps a node at 300). */
public class DeepStackTest {
    private static void recurse(int levels) {
        if (levels <= 0) throw new IllegalStateException("bottom of the test recursion");
        recurse(levels - 1);
    }

    @Test
    public void deepInProductionCode() {
        Engine.deepFail(400);
    }

    @Test
    public void deepInTestCode() {
        recurse(350);
    }

    @Test
    public void deepCause() {
        try {
            Engine.deepFail(320);
        } catch (IllegalStateException e) {
            throw new RuntimeException("wrapper over a deep cause", e);
        }
    }
}
