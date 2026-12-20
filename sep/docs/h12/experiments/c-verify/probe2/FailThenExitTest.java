package demo;
import org.junit.Test;
import org.junit.FixMethodOrder;
import org.junit.runners.MethodSorters;
import static org.junit.Assert.assertEquals;
@FixMethodOrder(MethodSorters.NAME_ASCENDING)
public class FailThenExitTest {
    @Test public void a_fail1() { assertEquals(1, 2); }
    @Test public void b_fail2() { assertEquals(3, 4); }
    @Test public void c_exit() { System.exit(5); }
}
