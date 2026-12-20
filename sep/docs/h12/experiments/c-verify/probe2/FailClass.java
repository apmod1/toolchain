package demo;
import org.junit.Test;
import static org.junit.Assert.assertEquals;
public class FailClass { @Test public void failsFirst() { assertEquals(1, 2); } }
