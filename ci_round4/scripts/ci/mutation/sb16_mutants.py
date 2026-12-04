# Mutants of ConcurrencyTestKit.tearDownKeyState / JOIN_MILLIS. Each: (id, description, [(old, new), ...])
GATES = "                gates.forEach { it.open() }\n"
OTHERS = "                openOthers()\n"
INT = "                workers.forEach { it.interruptIfAlive() }\n"
JOIN = "                workers.forEach { it.thread.join(JOIN_MILLIS) }\n"
DEL = "                StrongBoxKeyStoreManager(context).deleteKeysExcept(emptySet(), emptySet())\n"
THROW = 'throw AssertionError("worker(s) still alive after the teardown join: " + alive.joinToString { it.thread.name })'
FIN = "        } finally {\n            RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()\n        }\n"
M = [
 ("m01", "gates are never opened", [(GATES, "")]),
 ("m02", "only the first gate is opened", [("gates.forEach { it.open() }", "gates.take(1).forEach { it.open() }")]),
 ("m03", "openOthers() is never called", [(OTHERS, "")]),
 ("m04", "gates and openOthers run only after the join (too late, gates stay closed while joining)",
   [(GATES + OTHERS, ""), (JOIN, JOIN + GATES + OTHERS)]),
 ("m05", "workers are never interrupted", [(INT, "")]),
 ("m06", "only the first worker is interrupted", [("workers.forEach { it.interruptIfAlive() }", "workers.take(1).forEach { it.interruptIfAlive() }")]),
 ("m07", "interrupt uses thread.interrupt() unconditionally (candidate equivalent)", [("it.interruptIfAlive()", "it.thread.interrupt()")]),
 ("m08", "interrupt and join merged into one loop (each worker interrupted then joined before the next is interrupted)",
   [(INT + JOIN, "                workers.forEach { it.interruptIfAlive(); it.thread.join(JOIN_MILLIS) }\n")]),
 ("m09", "workers are never joined", [(JOIN, "")]),
 ("m10", "JOIN_MILLIS bound shortened to 1 ms", [("const val JOIN_MILLIS = 1_000L", "const val JOIN_MILLIS = 1L")]),
 ("m11", "join uses Worker.join (which re-interrupts) instead of Thread.join (candidate near-equivalent)",
   [("it.thread.join(JOIN_MILLIS)", "it.join(JOIN_MILLIS)")]),
 ("m12", "a single worker still alive is tolerated (threshold > 1)", [("alive.isNotEmpty()", "alive.size > 1")]),
 ("m13", "alive test uses !finished instead of isAlive", [("workers.filter { it.thread.isAlive }", "workers.filter { !it.finished }")]),
 ("m14", "failure message no longer names the worker", [(THROW, 'throw AssertionError("worker(s) still alive after the teardown join")')]),
 ("m15", "alive worker is only recorded as the failure, the delete still runs", [(THROW, THROW.replace("throw ", "failure = ", 1))]),
 ("m16", "wrapping key delete is dropped", [(DEL, "")]),
 ("m17", "delete runs before the workers are interrupted and joined",
   [(DEL, ""), (INT, DEL + INT)]),
 ("m18", "delete runs before the alive check",
   [(DEL, ""), ("                val alive = workers.filter", DEL + "                val alive = workers.filter")]),
 ("m19", "reinstall moved out of finally, after the try (candidate equivalent: inner catch takes every Throwable)",
   [("        try {\n            try {", "        if (true) {\n            try {"),
    (FIN, "        }\n        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()\n")]),
 ("m20", "reinstall moved out of finally AND inner catch narrowed to Exception (reinstall skipped when an Error is thrown)",
   [("        try {\n            try {", "        if (true) {\n            try {"),
    (FIN, "        }\n        RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()\n"),
    ("} catch (t: Throwable) {", "} catch (t: Exception) {")]),
 ("m21", "inner catch narrowed to Exception, finally kept (candidate equivalent)", [("} catch (t: Throwable) {", "} catch (t: Exception) {")]),
 ("m22", "earlier failure is never rethrown", [("        failure?.let { throw it }\n", "")]),
 ("m23", "failure is rethrown inside finally BEFORE the reinstall",
   [("        } finally {\n            Robolectric", "        } finally {\n            failure?.let { throw it }\n            Robolectric")]),
 ("m24", "reinstall is skipped when a failure was recorded",
   [("            RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()\n", "            if (failure == null) RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()\n")]),
]

# ---- additions (areas: delete-step failure, reinstall moved earlier, delete arguments)
INSTALL = "RobolectricSecurityTestSupport.installTestAndroidKeyStoreProvider()"
INST_LINE = "            " + INSTALL + "\n"
DELCALL = "StrongBoxKeyStoreManager(context).deleteKeysExcept(emptySet(), emptySet())"
M += [
 ("m25", "a failure of the delete call itself is swallowed (try/catch around only that call)",
   [(DEL, "                try {\n                    " + DELCALL + "\n                } catch (t: Throwable) {\n                }\n")]),
 ("m26", "delete failure caught separately and recorded into failure (candidate equivalent)",
   [(DEL, "                try {\n                    " + DELCALL + "\n                } catch (t: Throwable) {\n                    failure = t\n                }\n")]),
 ("m27", "delete moved out of the guarded block to after the finally (runs after the reinstall, runs even when a worker is alive, its failure is thrown directly)",
   [(DEL, ""), ("        failure?.let { throw it }\n", "        " + DELCALL + "\n        failure?.let { throw it }\n")]),
 ("m28", "reinstall moved to the very start (finally left empty)",
   [(INST_LINE, ""), ("        var failure: Throwable? = null\n", "        " + INSTALL + "\n        var failure: Throwable? = null\n")]),
 ("m29", "reinstall moved to just before the join (finally left empty)",
   [(INST_LINE, ""), (JOIN, "                " + INSTALL + "\n" + JOIN)]),
 ("m30", "reinstall moved to just before the delete (finally left empty; skipped when an earlier step throws)",
   [(INST_LINE, ""), (DEL, "                " + INSTALL + "\n" + DEL)]),
 ("m31", "extra reinstall before the delete, finally reinstall kept",
   [(DEL, "                " + INSTALL + "\n" + DEL)]),
 ("m32", "delete called with a non-empty first set", [("context).deleteKeysExcept(emptySet(), emptySet())", 'context).deleteKeysExcept(setOf("x"), emptySet())')]),
 ("m33", "delete called with a non-empty second set", [("context).deleteKeysExcept(emptySet(), emptySet())", 'context).deleteKeysExcept(emptySet(), setOf("x"))')]),
 ("m34", "delete called with the same non-empty set in both positions", [("context).deleteKeysExcept(emptySet(), emptySet())", 'context).deleteKeysExcept(setOf("x"), setOf("x"))')]),
]
