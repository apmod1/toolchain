package example.h10real;

import org.junit.Test;

/** accept_h10.py renders this once with and once without this file in the workspace: the names must then be withheld. */
public class ZqHiddenNamesTest {
    @Test
    public void zqHiddenMethod() {
        Engine.run(3, "hidden-names case");
    }
}
