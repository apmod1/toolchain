package example.h12.risky;

import org.junit.Test;

public class CauseCycleTest {
    @Test
    public void twoExceptionsAreEachOthersCause() throws Exception {
        Exception a = new Exception("cycle a");
        Exception b = new Exception("cycle b");
        a.initCause(b);
        b.initCause(a);
        throw a;
    }
}
