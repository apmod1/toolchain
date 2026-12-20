package demo;
import org.junit.Test;
public class KillTest { @Test public void killsSelf() throws Exception { new ProcessBuilder("kill","-9",Long.toString(ProcessHandle.current().pid())).inheritIO().start().waitFor(); Thread.sleep(30000); } }
