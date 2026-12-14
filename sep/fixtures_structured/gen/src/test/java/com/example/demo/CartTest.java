package com.example.demo;

import java.util.ArrayList;
import java.util.List;
import org.junit.Test;

/** Invented failing tests. The frames are invented too (setStackTrace), so the fixture does not depend on Gradle or JUnit internals. */
public class CartTest {
    static final String T = "com.example.demo.CartTest";
    static StackTraceElement fr(String c, String m, String f, int l) { return new StackTraceElement(c, m, f, l); }
    static final StackTraceElement RUNNER = fr("org.example.runner.Runner", "run", "Runner.java", 1);
    static <X extends Throwable> X st(X t, StackTraceElement... frames) { t.setStackTrace(frames); return t; }
    static StackTraceElement[] topFrames() { return new StackTraceElement[] { fr(T, "addsItem", "CartTest.kt", 12), fr("com.example.demo.Cart", "add", "Cart.kt", 30), RUNNER }; }
    static IllegalStateException inner(String msg) { return st(new IllegalStateException(msg), fr("com.example.demo.Cart", "check", "Cart.kt", 8), RUNNER); }
    static AssertionError top(String msg, Throwable cause) { AssertionError a = new AssertionError(msg, cause); a.setStackTrace(topFrames()); return a; }
    static StackTraceElement[] many(int n) { List<StackTraceElement> l = new ArrayList<>(); for (int i = 1; i <= n; i++) l.add(fr(T, "f" + i, "CartTest.kt", i)); return l.toArray(new StackTraceElement[0]); }

    @Test public void plain() { throw top("expected 2 but was 3", inner("bad state")); }
    @Test public void forgedLF() { throw top("expected 2 but was 3", inner("bad state\nCaused by: com.fake.Forged: boom\n\tat com.example.demo.CartTest.fake(CartTest.kt:99)")); }
    @Test public void forgedCR() { throw top("expected 2 but was 3", inner("bad state\rCaused by: com.fake.Forged: boom\r\tat com.example.demo.CartTest.fake(CartTest.kt:99)")); }
    @Test public void forgedCRLF() { throw top("expected 2 but was 3", inner("bad state\r\nCaused by: com.fake.Forged: boom\r\n\tat com.example.demo.CartTest.fake(CartTest.kt:99)")); }
    @Test public void multiline() { throw top("first\r\nsecond\rthird\nfourth", null); }
    @Test public void longMsg() { RuntimeException e = new RuntimeException("x".repeat(8100)); e.setStackTrace(topFrames()); throw e; }
    @Test public void manyFrames() { RuntimeException e = new RuntimeException("deep"); e.setStackTrace(many(320)); throw e; }
    @Test public void overCap() { RuntimeException e = new RuntimeException("over the cap"); e.setStackTrace(many(1100)); throw e; }   // longer than the JVM itself allows: the listener must mark it partial
    @Test public void deepFrames() { RuntimeException e = new RuntimeException("deeper"); e.setStackTrace(many(1024)); throw e; }
    @Test public void chain() {
        IllegalArgumentException c3 = st(new IllegalArgumentException("level three"), fr("com.example.demo.Cart", "c3", "Cart.kt", 3), RUNNER);
        IllegalStateException c2 = st(new IllegalStateException("level two", c3), fr("com.example.demo.Cart", "c2", "Cart.kt", 2), RUNNER);
        AssertionError t = top("chain", c2);
        t.addSuppressed(st(new RuntimeException("closing failed"), fr(T, "close", "CartTest.kt", 40), RUNNER));
        throw t;
    }
    @Test public void noMessage() { throw st(new IllegalStateException(), fr(T, "noMessage", "CartTest.kt", 50), RUNNER); }
    @Test public void emptyMessage() { throw st(new IllegalStateException(""), fr(T, "emptyMessage", "CartTest.kt", 51), RUNNER); }
    @Test public void customToString() {
        throw st(new RuntimeException("raw message") { @Override public String toString() { return "CUSTOM-TOSTRING"; } }, fr(T, "customToString", "CartTest.kt", 52), RUNNER);
    }
    @Test public void boom() {
        throw st(new RuntimeException("x") { @Override public String getMessage() { throw new IllegalStateException("getter boom"); } }, fr(T, "boom", "CartTest.kt", 53), RUNNER);
    }
}
