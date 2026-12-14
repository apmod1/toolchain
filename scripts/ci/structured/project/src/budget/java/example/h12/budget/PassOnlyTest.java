package example.h12.budget;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

/** A task in which every test passes: its ck-failures.json must have no no_records_for_failed_task key. */
public class PassOnlyTest {
    @Test
    public void passes() {
        assertEquals(2, 1 + 1);
    }
}
