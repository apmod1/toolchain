package example.h12;

import static org.junit.Assert.assertArrayEquals;

import org.junit.Test;

public class ArrayAssertTest {
    @Test
    public void intArraysDiffer() {
        assertArrayEquals(new int[] {1, 2, 3}, new int[] {1, 2, 4});
    }

    @Test
    public void lengthsDiffer() {
        assertArrayEquals(new String[] {"a", "b"}, new String[] {"a"});
    }
}
