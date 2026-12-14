package example.h12.budget;

import org.junit.Test;

/** Per-failure budget of the listener (20000 frames). */
public class ChainTest {
    /** 25 causes of about 930 frames: about 23000 frames, over the per-failure budget: the record is partial (text path). */
    @Test
    public void chain25() {
        throw Chains.chain(25, "chain25");
    }

    /** 3 causes of the same shape: about 2800 frames, well inside every budget (structured path). */
    @Test
    public void chain3() {
        throw Chains.chain(3, "chain3");
    }
}
