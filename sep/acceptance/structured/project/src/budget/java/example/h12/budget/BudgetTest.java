package example.h12.budget;

import org.junit.Test;

/** Five failures of 20 causes each (about 18600 frames, under the per-failure budget of 20000): together far over the per-task budget of 60000. */
public class BudgetTest {
    @Test
    public void budget1() {
        throw Chains.chain(20, "budget1");
    }

    @Test
    public void budget2() {
        throw Chains.chain(20, "budget2");
    }

    @Test
    public void budget3() {
        throw Chains.chain(20, "budget3");
    }

    @Test
    public void budget4() {
        throw Chains.chain(20, "budget4");
    }

    @Test
    public void budget5() {
        throw Chains.chain(20, "budget5");
    }
}
