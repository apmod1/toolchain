package example.h12;

import static org.junit.Assert.assertTrue;

import java.util.Arrays;
import java.util.Collection;

import org.junit.Test;
import org.junit.runner.RunWith;
import org.junit.runners.Parameterized;
import org.junit.runners.Parameterized.Parameters;

@RunWith(Parameterized.class)
public class ParameterizedFailTest {
    @Parameters
    public static Collection<Object[]> data() {
        return Arrays.asList(new Object[][] {{1}, {2}, {3}});
    }

    private final int value;

    public ParameterizedFailTest(int value) {
        this.value = value;
    }

    @Test
    public void checkValue() {
        assertTrue("value " + value + " rejected", value == 1);
    }
}
