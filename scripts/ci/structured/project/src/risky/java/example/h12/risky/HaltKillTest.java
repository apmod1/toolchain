package example.h12.risky;

import org.junit.Test;

public class HaltKillTest {
    @Test
    public void callsRuntimeHalt() {
        Runtime.getRuntime().halt(4);
    }
}
