package example.h12.risky;

import org.junit.Test;

public class ExitKillTest {
    @Test
    public void callsSystemExit() {
        System.exit(3);
    }
}
